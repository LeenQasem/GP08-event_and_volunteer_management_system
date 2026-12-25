"""FR-16 manual attendance recording on the request's non-autocommit connection."""

from contextlib import closing, suppress

if __package__:
    from .event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
    from .models import ApplicationStatus, Attendance, AttendanceStatus
    from .rbac import AuthorizationError, UserRole, require_role
else:
    from event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
    from models import ApplicationStatus, Attendance, AttendanceStatus
    from rbac import AuthorizationError, UserRole, require_role


_COLUMNS = ("attendance_id", "event_id", "volunteer_user_id", "attendance_status", "hours")


class AttendanceService:
    def __init__(self, connection):
        self._connection = connection

    def record_attendance(self, actor, event_id, volunteer_id, status):
        try:
            organizer = require_role(actor, UserRole.EVENT_ORGANIZER)
            if organizer.user_id is None:
                raise AuthorizationError("authentication is required")
            if status not in (AttendanceStatus.PRESENT, AttendanceStatus.ABSENT):
                raise InvalidEventData("attendance_status must be Present or Absent")
            try:
                attendance = Attendance(None, event_id, volunteer_id, status)
            except ValueError as error:
                raise InvalidEventData(str(error)) from error

            with closing(self._connection.cursor()) as cursor:
                # Use the same event-first lock order as application decisions.
                cursor.execute("SELECT organizer_user_id FROM events WHERE event_id = ? FOR UPDATE",
                               (event_id,))
                event = cursor.fetchone()
                if event is None:
                    raise EventNotFound("event not found")
                owner = event["organizer_user_id"] if isinstance(event, dict) else event[0]
                if owner != organizer.user_id:
                    raise AuthorizationError("event belongs to another organizer")

                pair = (event_id, volunteer_id)
                cursor.execute("SELECT status FROM event_applications "
                               "WHERE event_id = ? AND volunteer_user_id = ? FOR UPDATE", pair)
                row = cursor.fetchone()
                approval = row["status"] if isinstance(row, dict) else row[0] if row else None
                if approval != ApplicationStatus.APPROVED:
                    raise EventConflict("volunteer is not approved for this event")

                # Leave hours to the database default on insert and untouched on update.
                value = attendance.status.value
                cursor.execute("""INSERT INTO attendance (event_id, volunteer_user_id, attendance_status)
                    VALUES (?, ?, ?) ON DUPLICATE KEY UPDATE attendance_status = ?""", (*pair, value, value))
                # An identical PUT can affect zero rows. Verify the saved record instead.
                cursor.execute("""SELECT attendance_id, event_id, volunteer_user_id, attendance_status, hours
                    FROM attendance WHERE event_id = ? AND volunteer_user_id = ? FOR UPDATE""", pair)
                row = cursor.fetchone()
                if row is None:
                    raise EventDatabaseError("attendance record missing")
                saved = Attendance.from_record(row if isinstance(row, dict) else dict(zip(_COLUMNS, row)))
                if (saved.event_id, saved.volunteer_user_id, saved.status) != (*pair, attendance.status):
                    raise EventDatabaseError("unexpected attendance record")
                result = saved.to_dict()
            self._connection.commit()
            return result
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            if isinstance(error, (AuthorizationError, InvalidEventData, EventNotFound, EventConflict)):
                raise
            raise EventDatabaseError("attendance could not be recorded") from error
