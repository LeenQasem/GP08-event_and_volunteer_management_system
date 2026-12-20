"""FR-10 volunteer submissions on the request's non-autocommit connection."""

from contextlib import suppress

if __package__:
    from .event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
    from .models import EventApplication, EventStatus
    from .rbac import AuthorizationError, UserRole, require_role
else:
    from event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
    from models import EventApplication, EventStatus
    from rbac import AuthorizationError, UserRole, require_role


_LOCK_EVENT = "SELECT status, required_capacity FROM events WHERE event_id = ? FOR UPDATE"
_RESERVATIONS = """SELECT COUNT(*) AS consumed_capacity,
    COUNT(CASE WHEN volunteer_user_id = ? THEN 1 END) AS already_applied
    FROM event_applications WHERE event_id = ? AND status = 'Pending' FOR UPDATE"""
_INSERT = "INSERT INTO event_applications (volunteer_user_id, event_id) VALUES (?, ?)"
_CREATED = """SELECT application_id, volunteer_user_id, event_id, status, submitted_at
    FROM event_applications WHERE application_id = ?"""
_COLUMNS = ("application_id", "volunteer_user_id", "event_id", "status", "submitted_at")
_DUPLICATE = "you have already applied for this event"


class ApplicationService:
    def __init__(self, connection):
        self._connection = connection

    def apply_for_event(self, actor, event_id):
        cursor = None
        try:
            volunteer = require_role(actor, UserRole.VOLUNTEER)
            if volunteer.user_id is None:
                raise AuthorizationError("authentication is required")
            if type(event_id) is not int or not 0 < event_id < 2**64:
                raise InvalidEventData("invalid event_id")

            cursor = self._connection.cursor()
            # Organizer edits and cancellations acquire this same lock first.
            cursor.execute(_LOCK_EVENT, (event_id,))
            event = cursor.fetchone()
            if event is None:
                raise EventNotFound("event not found")
            if isinstance(event, dict):
                status, capacity = event["status"], event["required_capacity"]
            else:
                status, capacity = event
            if status != EventStatus.OPEN:
                raise EventConflict("event is not open for applications")

            # A locking read sees current reservations even if token lookup
            # established a snapshot before we waited for the event lock.
            application = EventApplication.submit(volunteer.user_id, event_id)
            params = (application.volunteer_user_id, application.event_id)
            cursor.execute(_RESERVATIONS, params)
            counts = cursor.fetchone()
            if isinstance(counts, dict):
                reserved, duplicate = counts["consumed_capacity"], counts["already_applied"]
            else:
                reserved, duplicate = counts
            if duplicate:
                raise EventConflict(_DUPLICATE)
            if reserved >= capacity:
                raise EventConflict("event is full")

            try:
                cursor.execute(_INSERT, params)
            except Exception as error:
                if getattr(error, "errno", None) == 1062 or error.args[:1] == (1062,):
                    raise EventConflict(_DUPLICATE) from error
                raise

            # Read MySQL's defaults and validate the saved row before committing.
            application_id = cursor.lastrowid
            if cursor.rowcount != 1 or not application_id:
                raise EventDatabaseError("application insert failed")
            cursor.execute(_CREATED, (application_id,))
            row = cursor.fetchone()
            saved = EventApplication.from_record(row if isinstance(row, dict) else dict(zip(_COLUMNS, row)))
            if (saved.application_id, saved.volunteer_user_id, saved.event_id) != (application_id, *params):
                raise EventDatabaseError("unexpected application record")
            result = saved.to_dict()
            self._connection.commit()
            return result
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            if isinstance(error, (AuthorizationError, InvalidEventData, EventNotFound, EventConflict)):
                raise
            raise EventDatabaseError("application could not be submitted") from error
        finally:
            if cursor is not None:
                with suppress(Exception):
                    cursor.close()
