"""Public event discovery and details (FR-07 through FR-09)."""

from contextlib import closing, suppress
from datetime import date

if __package__:
    from .event_service import EventDatabaseError, EventNotFound, InvalidEventData
    from .models import Event
else:
    from event_service import EventDatabaseError, EventNotFound, InvalidEventData
    from models import Event


_COLUMNS = ("event_id", "title", "description", "event_date", "location",
            "required_capacity", "status", "organizer_user_id", "occupied_count")
_SELECT = """SELECT e.event_id, e.title, e.description, e.event_date, e.location,
       e.required_capacity, e.status, e.organizer_user_id,
       (SELECT COUNT(*) FROM event_applications AS a
        WHERE a.event_id = e.event_id AND a.status IN ('Pending', 'Approved')) AS occupied_count
FROM events AS e"""
_DETAILS = _SELECT + " WHERE e.event_id = ?"
_AVAILABLE = f"""SELECT * FROM (
    {_SELECT}
    WHERE e.status = 'Open'
      AND (? IS NULL OR e.event_date = ?)
      AND (? IS NULL OR LOCATE(?, e.location) > 0)
      AND (LOCATE(?, e.title) > 0 OR LOCATE(?, e.description) > 0)
) AS candidates
WHERE occupied_count < required_capacity
ORDER BY event_date, event_id"""


def _text(value, name, limit):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise InvalidEventData(f"{name} must contain 1 to {limit} characters")
    return value.strip()


def _public_event(row):
    record = row if isinstance(row, dict) else dict(zip(_COLUMNS, row))
    event = Event.from_record(record)
    result = event.to_dict()
    del result["organizer_user_id"]
    remaining = max(0, event.required_capacity - record["occupied_count"])
    result["available_capacity"] = remaining if event.is_open_for_applications() else 0
    return result


class EventExplorationService:
    def __init__(self, connection):
        self._connection = connection

    def _read(self, sql, params):
        try:
            with closing(self._connection.cursor()) as cursor:
                cursor.execute(sql, params)
                return [_public_event(row) for row in cursor.fetchall()]
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            raise EventDatabaseError("events could not be retrieved") from error

    def _available(self, keyword, event_date, location):
        if event_date is not None:
            try:
                parsed = date.fromisoformat(event_date)
            except (TypeError, ValueError):
                parsed = None
            if parsed is None or parsed.year < 1000 or parsed.isoformat() != event_date:
                raise InvalidEventData("date must use YYYY-MM-DD")
        if location is not None:
            location = _text(location, "location", 255)
        return self._read(_AVAILABLE, (event_date, event_date, location, location, keyword, keyword))

    def browse_events(self, event_date=None, location=None):
        return self._available("", event_date, location)

    def search_events(self, query, event_date=None, location=None):
        return self._available(_text(query, "q", 65535), event_date, location)

    def view_event_details(self, event_id):
        if type(event_id) is not int or not 0 < event_id < 2**64:
            raise InvalidEventData("invalid event_id")
        events = self._read(_DETAILS, (event_id,))
        if not events:
            raise EventNotFound("event not found")
        return events[0]
