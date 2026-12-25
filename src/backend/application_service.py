"""FR-10 through FR-13 application operations on the request's non-autocommit connection."""

from contextlib import closing, suppress

if __package__:
    from .event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
    from .models import ApplicationStatus, EventApplication, EventStatus
    from .rbac import AuthorizationError, UserRole, require_role
else:
    from event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
    from models import ApplicationStatus, EventApplication, EventStatus
    from rbac import AuthorizationError, UserRole, require_role


_EVENT_APPLICATIONS = """SELECT a.application_id, a.volunteer_user_id, a.event_id, a.status,
    a.submitted_at, u.full_name
    FROM event_applications AS a
    JOIN events AS e ON e.event_id = a.event_id
    JOIN users AS u ON u.user_id = a.volunteer_user_id
    WHERE e.event_id = ? AND e.organizer_user_id = ?
    ORDER BY a.submitted_at, a.application_id"""
_APPLICATION_STATUSES = """SELECT a.application_id, a.event_id, e.title, e.event_date,
    a.status, a.submitted_at
    FROM event_applications AS a
    JOIN events AS e ON e.event_id = a.event_id
    WHERE a.volunteer_user_id = ?
    ORDER BY a.submitted_at DESC, a.application_id DESC"""
_STATUS_COLUMNS = ("application_id", "event_id", "title", "event_date", "status", "submitted_at")
_LOCK_EVENT = "SELECT status, required_capacity FROM events WHERE event_id = ? FOR UPDATE"
_RESERVATIONS = """SELECT COUNT(CASE WHEN status IN ('Pending', 'Approved') THEN 1 END) AS consumed_capacity,
    COUNT(CASE WHEN volunteer_user_id = ? THEN 1 END) AS already_applied
    FROM event_applications WHERE event_id = ? FOR UPDATE"""
_INSERT = "INSERT INTO event_applications (volunteer_user_id, event_id) VALUES (?, ?)"
_APPLICATION = """SELECT application_id, volunteer_user_id, event_id, status, submitted_at
    FROM event_applications WHERE application_id = ?"""
_COLUMNS = ("application_id", "volunteer_user_id", "event_id", "status", "submitted_at")
_DUPLICATE = "you have already applied for this event"


class ApplicationService:
    def __init__(self, connection):
        self._connection = connection

    def view_event_applications(self, actor, event_id):
        organizer = require_role(actor, UserRole.EVENT_ORGANIZER)
        if organizer.user_id is None:
            raise AuthorizationError("authentication is required")
        if type(event_id) is not int or not 0 < event_id < 2**64:
            raise InvalidEventData("invalid event_id")

        try:
            with closing(self._connection.cursor()) as cursor:
                cursor.execute("SELECT organizer_user_id FROM events WHERE event_id = ?", (event_id,))
                event = cursor.fetchone()
                if event is None:
                    raise EventNotFound("event not found")
                owner = event["organizer_user_id"] if isinstance(event, dict) else event[0]
                if owner != organizer.user_id:
                    raise AuthorizationError("event belongs to another organizer")

                cursor.execute(_EVENT_APPLICATIONS, (event_id, organizer.user_id))
                applications = []
                for row in cursor.fetchall():
                    if not isinstance(row, dict):
                        row = dict(zip(_COLUMNS + ("full_name",), row))
                    application = EventApplication.from_record(row)
                    applications.append({**application.to_dict(), "full_name": row["full_name"]})
                return applications
        except (AuthorizationError, EventNotFound):
            raise
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            raise EventDatabaseError("applications could not be retrieved") from error

    def decide_application(self, actor, application_id, decision):
        try:
            organizer = require_role(actor, UserRole.EVENT_ORGANIZER)
            if organizer.user_id is None:
                raise AuthorizationError("authentication is required")
            if type(application_id) is not int or not 0 < application_id < 2**64:
                raise InvalidEventData("invalid application_id")
            if decision not in (ApplicationStatus.APPROVED, ApplicationStatus.REJECTED):
                raise InvalidEventData("decision must be Approved or Rejected")

            with closing(self._connection.cursor()) as cursor:
                # Discover the parent without locking the child. All writers lock the event first.
                cursor.execute("SELECT event_id FROM event_applications WHERE application_id = ?",
                               (application_id,))
                parent = cursor.fetchone()
                if parent is None:
                    raise EventNotFound("application not found")
                event_id = parent["event_id"] if isinstance(parent, dict) else parent[0]
                cursor.execute("SELECT organizer_user_id, required_capacity FROM events "
                               "WHERE event_id = ? FOR UPDATE", (event_id,))
                event = cursor.fetchone()
                if event is None:
                    raise EventNotFound("event not found")
                if isinstance(event, dict):
                    event = event["organizer_user_id"], event["required_capacity"]
                owner, capacity = event
                if owner != organizer.user_id:
                    raise AuthorizationError("event belongs to another organizer")

                cursor.execute(_APPLICATION + " AND event_id = ? FOR UPDATE", (application_id, event_id))
                row = cursor.fetchone()
                if row is None:
                    raise EventNotFound("application not found")
                application = EventApplication.from_record(row if isinstance(row, dict) else dict(zip(_COLUMNS, row)))
                if application.status != ApplicationStatus.PENDING:
                    raise EventConflict("only Pending applications can be decided")
                decided = application.decide(decision)
                if decided.status == ApplicationStatus.APPROVED:
                    cursor.execute("SELECT COUNT(*) AS approved_count FROM event_applications "
                                   "WHERE event_id = ? AND status = 'Approved' FOR UPDATE", (event_id,))
                    count = cursor.fetchone()
                    if (count["approved_count"] if isinstance(count, dict) else count[0]) >= capacity:
                        raise EventConflict("approval would exceed event capacity")

                cursor.execute("""UPDATE event_applications AS a
                    JOIN events AS e ON e.event_id = a.event_id
                    SET a.status = ?
                    WHERE a.application_id = ? AND a.event_id = ? AND a.status = 'Pending'
                      AND e.organizer_user_id = ?""",
                               (decided.status.value, application_id, event_id, organizer.user_id))
                if cursor.rowcount != 1:
                    raise EventConflict("application decision unavailable")
                result = decided.to_dict()
            self._connection.commit()
            return result
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            if isinstance(error, (AuthorizationError, InvalidEventData, EventNotFound, EventConflict)):
                raise
            raise EventDatabaseError("application decision could not be saved") from error

    def view_application_statuses(self, actor):
        volunteer = require_role(actor, UserRole.VOLUNTEER)
        if volunteer.user_id is None:
            raise AuthorizationError("authentication is required")

        try:
            with closing(self._connection.cursor()) as cursor:
                cursor.execute(_APPLICATION_STATUSES, (volunteer.user_id,))
                applications = []
                for row in cursor.fetchall():
                    if not isinstance(row, dict):
                        row = dict(zip(_STATUS_COLUMNS, row))
                    application = EventApplication.from_record(dict(row, volunteer_user_id=volunteer.user_id))
                    applications.append({
                        "application_id": application.application_id,
                        "event_id": application.event_id,
                        "title": row["title"],
                        "event_date": row["event_date"],
                        "status": application.get_status().value,
                        "submitted_at": application.submitted_at,
                    })
                return applications
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            raise EventDatabaseError("application statuses could not be retrieved") from error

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
            cursor.execute(_APPLICATION, (application_id,))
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
