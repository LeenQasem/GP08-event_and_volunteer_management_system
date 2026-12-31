"""Organizer writes for FR-05 and FR-06 on the request's MySQL connection."""

from contextlib import contextmanager, suppress
from datetime import date

if __package__:
    from .models import Event
    from .rbac import AuthorizationError, UserRole, require_role
else:
    from models import Event
    from rbac import AuthorizationError, UserRole, require_role


class InvalidEventData(ValueError):
    """Invalid client input."""


class EventNotFound(Exception):
    """No event matches the selected ID."""


class EventConflict(Exception):
    """The current event state prevents the requested change."""


class EventDatabaseError(RuntimeError):
    """Safe persistence error for the API."""


_FIELDS = ("title", "description", "event_date", "location", "required_capacity")
_COLUMNS = ("event_id", *_FIELDS, "status", "organizer_user_id")
_LOCK = """SELECT event_id, title, description, event_date, location, required_capacity,
                  status, organizer_user_id FROM events WHERE event_id = ? FOR UPDATE"""
_INSERT = """INSERT INTO events
    (title, description, event_date, location, required_capacity, organizer_user_id)
    VALUES (?, ?, ?, ?, ?, ?)"""
_UPDATE = """UPDATE events SET title = ?, description = ?, event_date = ?,
    location = ?, required_capacity = ?
    WHERE event_id = ? AND organizer_user_id = ? AND status = 'Open'"""
_CANCEL = """UPDATE events SET status = 'Cancelled'
    WHERE event_id = ? AND organizer_user_id = ? AND status = 'Open'"""
_OCCUPIED = """SELECT COUNT(*) AS occupied_count FROM event_applications
    WHERE event_id = ? AND status IN ('Pending', 'Approved') FOR UPDATE"""
_ORGANIZER_EVENTS = """SELECT e.event_id, e.title, e.description, e.event_date, e.location,
    e.required_capacity, e.status, e.organizer_user_id,
    (SELECT COUNT(*) FROM event_applications AS a
     WHERE a.event_id = e.event_id AND a.status IN ('Pending', 'Approved')) AS pending_count
    FROM events AS e
    WHERE e.organizer_user_id = ?
    ORDER BY e.event_date, e.event_id"""


def _details(payload, existing=None):
    if not isinstance(payload, dict) or not payload or payload.keys() - set(_FIELDS):
        raise InvalidEventData("provide only editable event fields")
    values = {key: getattr(existing, key, None) for key in _FIELDS}
    values.update(payload)
    value = values["event_date"]
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            parsed = None
        if parsed is None or parsed.isoformat() != value:
            raise InvalidEventData("event_date must use YYYY-MM-DD")
        values["event_date"] = parsed
    return values


def _params(event):
    return tuple(getattr(event, key) for key in _FIELDS)


def require_event_owner(cursor, owner_id, event_id):
    """Check event ownership before a read-only organizer listing."""
    if type(event_id) is not int or not 0 < event_id < 2**64:
        raise InvalidEventData("invalid event_id")
    cursor.execute("SELECT organizer_user_id FROM events WHERE event_id = ?", (event_id,))
    event = cursor.fetchone()
    if event is None:
        raise EventNotFound("event not found")
    owner = event["organizer_user_id"] if isinstance(event, dict) else event[0]
    if owner != owner_id:
        raise AuthorizationError("event belongs to another organizer")


class EventService:
    def __init__(self, connection):
        self._connection = connection

    @contextmanager
    def _transaction(self, actor):
        cursor = None
        try:
            organizer = require_role(actor, UserRole.EVENT_ORGANIZER)
            if organizer.user_id is None:
                raise AuthorizationError("authentication is required")
            cursor = self._connection.cursor()
            yield cursor
            self._connection.commit()
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            if isinstance(error, (AuthorizationError, InvalidEventData, EventNotFound, EventConflict)):
                raise
            raise EventDatabaseError("event operation could not be completed") from error
        finally:
            if cursor is not None:
                with suppress(Exception):
                    cursor.close()

    def create_event(self, actor, payload):
        with self._transaction(actor) as cursor:
            try:
                event = Event(event_id=None, organizer_user_id=actor.user_id, **_details(payload))
            except ValueError as error:
                raise InvalidEventData(str(error)) from error
            cursor.execute(_INSERT, (*_params(event), actor.user_id))
            if type(cursor.lastrowid) is not int or cursor.lastrowid <= 0:
                raise EventDatabaseError("missing event ID")
            event.event_id = cursor.lastrowid
            return event.to_dict()

    def list_organizer_events(self, actor):
        with self._transaction(actor) as cursor:
            cursor.execute(_ORGANIZER_EVENTS, (actor.user_id,))
            columns = (*_COLUMNS, "pending_count")
            events = []
            for row in cursor.fetchall():
                record = row if isinstance(row, dict) else dict(zip(columns, row))
                event = Event.from_record(record)
                result = event.to_dict()
                result["pending_count"] = record["pending_count"]
                result["available_capacity"] = (
                    max(0, event.required_capacity - record["pending_count"])
                    if event.is_open_for_applications() else 0
                )
                events.append(result)
            return events

    @staticmethod
    def _owned_event(cursor, actor, event_id):
        if type(event_id) is not int or not 0 < event_id < 2**64:
            raise InvalidEventData("invalid event_id")
        cursor.execute(_LOCK, (event_id,))
        row = cursor.fetchone()
        if row is None:
            raise EventNotFound("event not found")
        event = Event.from_record(row if isinstance(row, dict) else dict(zip(_COLUMNS, row)))
        if event.organizer_user_id != actor.user_id:
            raise AuthorizationError("only the event owner can modify this event")
        return event

    def edit_event(self, actor, event_id, payload):
        with self._transaction(actor) as cursor:
            event = self._owned_event(cursor, actor, event_id)
            if not event.is_open_for_applications():
                raise EventConflict("cancelled events cannot be edited")
            previous_capacity = event.required_capacity
            try:
                event.update_details(**_details(payload, event))
            except ValueError as error:
                raise InvalidEventData(str(error)) from error
            if event.required_capacity < previous_capacity:
                # Locking reads see submissions committed after the token lookup.
                cursor.execute(_OCCUPIED, (event_id,))
                row = cursor.fetchone()
                reserved = row["occupied_count"] if isinstance(row, dict) else row[0]
                if event.required_capacity < reserved:
                    raise EventConflict("capacity cannot be below the number of occupied places")
            cursor.execute(_UPDATE, (*_params(event), event_id, actor.user_id))
            return event.to_dict()

    def cancel_event(self, actor, event_id):
        with self._transaction(actor) as cursor:
            event = self._owned_event(cursor, actor, event_id)
            if event.is_open_for_applications():
                cursor.execute(_CANCEL, (event_id, actor.user_id))
                event.cancel()
            return event.to_dict()
