"""FR-14 assignment and FR-15 task retrieval on the request's non-autocommit connection."""

from contextlib import closing, suppress
from dataclasses import replace

if __package__:
    from .event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData, require_event_owner
    from .models import ApplicationStatus, Task
    from .rbac import AuthorizationError, UserRole, require_role
else:
    from event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData, require_event_owner
    from models import ApplicationStatus, Task
    from rbac import AuthorizationError, UserRole, require_role


class TaskService:
    def __init__(self, connection):
        self._connection = connection

    def assign_task(self, actor, event_id, volunteer_user_id, task_name, task_description):
        try:
            organizer = require_role(actor, UserRole.EVENT_ORGANIZER)
            if organizer.user_id is None:
                raise AuthorizationError("authentication is required")
            try:
                task = Task(None, event_id, volunteer_user_id, task_name, task_description)
            except ValueError as error:
                raise InvalidEventData(str(error)) from error

            with closing(self._connection.cursor()) as cursor:
                # Match FR-12's lock order and read current approval after any pending decision.
                cursor.execute("SELECT organizer_user_id FROM events WHERE event_id = ? FOR UPDATE",
                               (event_id,))
                event = cursor.fetchone()
                if event is None:
                    raise EventNotFound("event not found")
                owner = event["organizer_user_id"] if isinstance(event, dict) else event[0]
                if owner != organizer.user_id:
                    raise AuthorizationError("event belongs to another organizer")

                cursor.execute("SELECT status FROM event_applications "
                               "WHERE event_id = ? AND volunteer_user_id = ? FOR UPDATE",
                               (event_id, volunteer_user_id))
                row = cursor.fetchone()
                if row is None or (row["status"] if isinstance(row, dict) else row[0]) != ApplicationStatus.APPROVED:
                    raise EventConflict("volunteer is not approved for this event")

                cursor.execute("""INSERT INTO task_assignments
                    (event_id, volunteer_user_id, task_name, task_description)
                    VALUES (?, ?, ?, ?)""", (event_id, volunteer_user_id, task.name, task.description))
                if cursor.rowcount != 1 or not cursor.lastrowid:
                    raise EventDatabaseError("task insert failed")
                result = replace(task, task_id=cursor.lastrowid).to_dict()
            self._connection.commit()
            return result
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            if isinstance(error, (AuthorizationError, InvalidEventData, EventNotFound, EventConflict)):
                raise
            raise EventDatabaseError("task could not be assigned") from error

    def view_event_tasks(self, actor, event_id):
        """List every assignment for one of the organizer's own events."""
        organizer = require_role(actor, UserRole.EVENT_ORGANIZER)
        if organizer.user_id is None:
            raise AuthorizationError("authentication is required")
        columns = ("task_assignment_id", "event_id", "volunteer_user_id", "task_name", "task_description", "full_name")
        try:
            with closing(self._connection.cursor()) as cursor:
                require_event_owner(cursor, organizer.user_id, event_id)
                cursor.execute("""SELECT t.task_assignment_id, t.event_id, t.volunteer_user_id,
                    t.task_name, t.task_description, u.full_name
                    FROM task_assignments AS t JOIN users AS u ON u.user_id = t.volunteer_user_id
                    WHERE t.event_id = ? ORDER BY t.task_assignment_id""", (event_id,))
                rows = [row if isinstance(row, dict) else dict(zip(columns, row)) for row in cursor.fetchall()]
                return [{**Task.from_record(row).to_dict(), "full_name": row["full_name"]} for row in rows]
        except (AuthorizationError, EventNotFound, InvalidEventData):
            raise
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            raise EventDatabaseError("event tasks could not be retrieved") from error

    def view_assigned_tasks(self, actor):
        volunteer = require_role(actor, UserRole.VOLUNTEER)
        if volunteer.user_id is None:
            raise AuthorizationError("authentication is required")

        columns = ("task_assignment_id", "event_id", "task_name", "task_description")
        try:
            with closing(self._connection.cursor()) as cursor:
                cursor.execute("""SELECT task_assignment_id, event_id, task_name, task_description
                    FROM task_assignments
                    WHERE volunteer_user_id = ?
                    ORDER BY event_id, task_assignment_id""", (volunteer.user_id,))
                tasks = []
                for row in cursor.fetchall():
                    if not isinstance(row, dict):
                        row = dict(zip(columns, row))
                    task = Task.from_record(dict(row, volunteer_user_id=volunteer.user_id))
                    details = task.to_dict()
                    tasks.append({key: details[key] for key in columns})
                return tasks
        except Exception as error:
            with suppress(Exception):
                self._connection.rollback()
            raise EventDatabaseError("assigned tasks could not be retrieved") from error
