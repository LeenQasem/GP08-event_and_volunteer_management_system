"""On-demand FR-19 and FR-21 reports over existing database tables."""

from contextlib import closing, suppress
from datetime import date
from decimal import Decimal

if __package__:
    from .event_service import EventDatabaseError, EventNotFound, InvalidEventData
    from .models import EventStatisticsReport, PlatformStatisticsReport, ReportType
    from .rbac import AuthorizationError, UserRole, require_role
else:
    from event_service import EventDatabaseError, EventNotFound, InvalidEventData
    from models import EventStatisticsReport, PlatformStatisticsReport, ReportType
    from rbac import AuthorizationError, UserRole, require_role


_EVENT_OWNER = "SELECT organizer_user_id FROM events WHERE event_id = ?"
_EVENT_QUERY = """SELECT e.event_id,
    COALESCE(a.total_applications, 0) AS total_applications,
    COALESCE(a.pending_count, 0) AS pending_count,
    COALESCE(a.approved_count, 0) AS approved_count,
    COALESCE(a.rejected_count, 0) AS rejected_count,
    COALESCE(t.attended_count, 0) AS attended_count,
    COALESCE(t.absent_count, 0) AS absent_count,
    COALESCE(t.total_volunteer_hours, 0.00) AS total_volunteer_hours
    FROM events e
    LEFT JOIN (SELECT event_id, COUNT(*) AS total_applications,
        SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
        SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END) AS approved_count,
        SUM(CASE WHEN status = 'Rejected' THEN 1 ELSE 0 END) AS rejected_count
        FROM event_applications GROUP BY event_id) a ON a.event_id = e.event_id
    LEFT JOIN (SELECT event_id,
        SUM(CASE WHEN attendance_status = 'Present' THEN 1 ELSE 0 END) AS attended_count,
        SUM(CASE WHEN attendance_status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
        COALESCE(SUM(hours), 0.00) AS total_volunteer_hours
        FROM attendance GROUP BY event_id) t ON t.event_id = e.event_id
    WHERE e.event_id = ? AND e.organizer_user_id = ?"""
_PLATFORM_QUERY = """WITH date_bounds AS (SELECT ? AS start_date, ? AS end_date)
    SELECT (SELECT COUNT(*) FROM users) AS total_users,
      (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Volunteer') AS total_volunteers,
      (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Event Organizer') AS total_organizers,
      (SELECT COUNT(*) FROM users u JOIN roles r ON r.role_id = u.role_id WHERE r.role_name = 'Administrator') AS total_administrators,
      (SELECT COUNT(*) FROM events e WHERE (b.start_date IS NULL OR e.event_date >= b.start_date)
        AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS total_events,
      (SELECT COUNT(*) FROM events e WHERE e.status = 'Open'
        AND (b.start_date IS NULL OR e.event_date >= b.start_date)
        AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS open_events,
      (SELECT COUNT(*) FROM events e WHERE e.status = 'Cancelled'
        AND (b.start_date IS NULL OR e.event_date >= b.start_date)
        AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS cancelled_events,
      (SELECT COUNT(*) FROM event_applications a JOIN events e ON e.event_id = a.event_id
        WHERE (b.start_date IS NULL OR e.event_date >= b.start_date)
        AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS total_applications,
      (SELECT COUNT(*) FROM event_applications a JOIN events e ON e.event_id = a.event_id
        WHERE a.status = 'Approved' AND (b.start_date IS NULL OR e.event_date >= b.start_date)
        AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS approved_applications,
      (SELECT COALESCE(SUM(a.hours), 0.00) FROM attendance a JOIN events e ON e.event_id = a.event_id
        WHERE (b.start_date IS NULL OR e.event_date >= b.start_date)
        AND (b.end_date IS NULL OR e.event_date <= b.end_date)) AS total_volunteer_hours
    FROM date_bounds b"""
_EVENT_FIELDS = ("event_id", "total_applications", "pending_count", "approved_count",
                 "rejected_count", "attended_count", "absent_count", "total_volunteer_hours")
_PLATFORM_FIELDS = ("total_users", "total_volunteers", "total_organizers", "total_administrators",
                    "total_events", "open_events", "cancelled_events", "total_applications",
                    "approved_applications", "total_volunteer_hours")


def _record(row, fields):
    if row is None:
        return None
    return row if isinstance(row, dict) else dict(zip(fields, row))


def _parse_date(value, name):
    if value is None:
        return None
    if not isinstance(value, str):
        raise InvalidEventData(f"{name} must use YYYY-MM-DD")
    try:
        result = date.fromisoformat(value)
    except ValueError:
        result = None
    if result is None or result.isoformat() != value:
        raise InvalidEventData(f"{name} must use YYYY-MM-DD")
    return result


class AnalyticsService:
    def __init__(self, connection):
        self._connection = connection

    def get_event_participation_statistics(self, actor, event_id):
        organizer = require_role(actor, UserRole.EVENT_ORGANIZER)
        if organizer.user_id is None:
            raise AuthorizationError("authentication is required")
        if type(event_id) is not int or not 0 < event_id < 2**64:
            raise InvalidEventData("invalid event_id")
        try:
            with closing(self._connection.cursor()) as cursor:
                cursor.execute(_EVENT_OWNER, (event_id,))
                owner_row = cursor.fetchone()
                if owner_row is None:
                    raise EventNotFound("event not found")
                owner = owner_row["organizer_user_id"] if isinstance(owner_row, dict) else owner_row[0]
                if owner != organizer.user_id:
                    raise AuthorizationError("event belongs to another organizer")
                cursor.execute(_EVENT_QUERY, (event_id, organizer.user_id))
                row = _record(cursor.fetchone(), _EVENT_FIELDS)
                if row is None:
                    raise EventNotFound("event not found")
                return EventStatisticsReport(
                    report_type=ReportType.EVENT_PARTICIPATION, event_id=event_id,
                    **{name: int(row.get(name) or 0) for name in _EVENT_FIELDS[1:-1]},
                    total_volunteer_hours=Decimal(row.get("total_volunteer_hours") or 0).quantize(Decimal("0.01")))
        except (AuthorizationError, EventNotFound, InvalidEventData):
            raise
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            raise EventDatabaseError("event statistics could not be retrieved") from error

    def get_platform_statistics(self, actor, start_date=None, end_date=None):
        administrator = require_role(actor, UserRole.ADMINISTRATOR)
        if administrator.user_id is None:
            raise AuthorizationError("authentication is required")
        start, end = _parse_date(start_date, "start_date"), _parse_date(end_date, "end_date")
        if start is not None and end is not None and start > end:
            raise InvalidEventData("start_date must not be after end_date")
        try:
            with closing(self._connection.cursor()) as cursor:
                cursor.execute(_PLATFORM_QUERY, (start, end))
                row = _record(cursor.fetchone(), _PLATFORM_FIELDS)
                if row is None:
                    raise EventDatabaseError("platform statistics were not returned")
                return PlatformStatisticsReport(
                    report_type=ReportType.PLATFORM_SUMMARY,
                    date_range_start=start, date_range_end=end,
                    **{name: int(row.get(name) or 0) for name in _PLATFORM_FIELDS[:-1]},
                    total_volunteer_hours=Decimal(row.get("total_volunteer_hours") or 0).quantize(Decimal("0.01")))
        except (AuthorizationError, InvalidEventData, EventDatabaseError):
            raise
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            raise EventDatabaseError("platform statistics could not be retrieved") from error


__all__ = ["AnalyticsService"]
