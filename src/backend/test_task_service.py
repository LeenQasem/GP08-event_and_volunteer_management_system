"""Offline FR-14 service, controller and WSGI tests."""

import unittest
from unittest.mock import Mock

from event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
from models import Role, User
from rbac import AuthorizationError
from task_service import TaskService
from test_increment2_mysql import request


TASK = dict(volunteer_user_id=8, task_name=" Setup ", task_description=" Arrange chairs ")
RESULT = dict(task_assignment_id=11, event_id=7, volunteer_user_id=8,
              task_name="Setup", task_description="Arrange chairs")


def actor(role="Event Organizer", uid=9):
    return User(uid, "Test", "test@example.invalid", "fixture", Role(3, role))


def connection(rows=((9,), ("Approved",))):
    db = Mock()
    cursor = db.cursor.return_value
    cursor.fetchone.side_effect = rows
    cursor.rowcount = 1
    cursor.lastrowid = 11
    return db


class TaskServiceTests(unittest.TestCase):
    def test_current_reads_then_insert_and_commit(self):
        db = connection()
        self.assertEqual(TaskService(db).assign_task(actor(), 7, **TASK), RESULT)
        event, approval, insert = db.cursor.return_value.execute.call_args_list
        self.assertIn("FROM events WHERE event_id = ? FOR UPDATE", event.args[0])
        self.assertEqual(event.args[1], (7,))
        self.assertIn("WHERE event_id = ? AND volunteer_user_id = ? FOR UPDATE", approval.args[0])
        self.assertEqual(approval.args[1], (7, 8))
        self.assertIn("INSERT INTO task_assignments", insert.args[0])
        self.assertEqual(insert.args[1], (7, 8, "Setup", "Arrange chairs"))
        db.cursor.return_value.close.assert_called_once()
        db.commit.assert_called_once()
        db.rollback.assert_not_called()

    def test_dictionary_rows(self):
        db = connection([{"organizer_user_id": 9}, {"status": "Approved"}])
        self.assertEqual(TaskService(db).assign_task(actor(), 7, **TASK), RESULT)

    def test_requires_persisted_organizer(self):
        db = connection()
        for user in (None, actor(uid=None), actor("Volunteer"), actor("Administrator")):
            with self.assertRaises(AuthorizationError):
                TaskService(db).assign_task(user, 7, **TASK)
        db.cursor.assert_not_called()

    def test_invalid_model_fields_before_queries(self):
        db = connection()
        for changes in ({"volunteer_user_id": False}, {"volunteer_user_id": 0},
                        {"task_name": " "}, {"task_name": "x" * 151}, {"task_description": None},
                        {"task_description": " "}, {"task_description": "x" * 65536}):
            with self.assertRaises(InvalidEventData):
                TaskService(db).assign_task(actor(), 7, **dict(TASK, **changes))
        db.cursor.assert_not_called()

    def test_ineligible_or_unauthorized_never_insert(self):
        for rows, error in [([None], EventNotFound), ([(10,)], AuthorizationError),
                            ([(9,), None], EventConflict), ([(9,), ("Pending",)], EventConflict),
                            ([(9,), ("Rejected",)], EventConflict)]:
            with self.subTest(rows=rows):
                db = connection(rows)
                with self.assertRaises(error):
                    TaskService(db).assign_task(actor(), 7, **TASK)
                self.assertEqual(db.cursor.return_value.execute.call_count, len(rows))
                db.rollback.assert_called_once()
                db.commit.assert_not_called()

    def test_failed_insert_or_missing_id_rolls_back(self):
        for affected, key in [(0, 11), (2, 11), (1, None), (1, -1)]:
            db = connection()
            cursor = db.cursor.return_value
            cursor.rowcount, cursor.lastrowid = affected, key
            with self.assertRaises(EventDatabaseError):
                TaskService(db).assign_task(actor(), 7, **TASK)
            db.rollback.assert_called_once()
            db.commit.assert_not_called()
            cursor.close.assert_called_once()

    def test_database_errors_are_sanitized(self):
        for stage in ("insert", "commit"):
            db = connection()
            cursor = db.cursor.return_value
            if stage == "insert":
                cursor.execute.side_effect = [None, None, RuntimeError("private")]
            else:
                db.commit.side_effect = RuntimeError("private")
            with self.assertRaises(EventDatabaseError) as caught:
                TaskService(db).assign_task(actor(), 7, **TASK)
            self.assertNotIn("private", str(caught.exception))
            db.rollback.assert_called_once()
            cursor.close.assert_called_once()


class TaskRouteTests(unittest.TestCase):
    def post(self, data=TASK, path="events/7/tasks", role="Event Organizer", token="token", db=None):
        db = db or connection()
        login = Mock()
        login.fetchone.return_value = (9, "Test", "test@example.invalid", "fixture", 3, None, None, role)
        db.cursor.side_effect = [login, db.cursor.return_value]
        return request(db, "POST", path, token, data)

    def test_created_and_authorization(self):
        self.assertEqual(self.post(), (201, RESULT))
        self.assertEqual(self.post(token=None)[0], 401)
        self.assertEqual(self.post(role="Volunteer")[0], 403)
        self.assertEqual(self.post(db=connection([(10,)]))[0], 403)
        self.assertEqual(self.post(db=connection([None]))[0], 404)
        self.assertEqual(self.post(db=connection([(9,), None]))[0], 409)

    def test_bad_body_or_path(self):
        for data in ({}, dict(TASK, status="ASSIGNED"), dict(TASK, event_id=3), dict(TASK, task_name="")):
            self.assertEqual(self.post(data)[0], 400)
        for path in ("events/0/tasks", "events/x/tasks", "events/7/tasks?status=1"):
            self.assertEqual(self.post(path=path)[0], 400)

    def test_database_failure(self):
        db = connection()
        db.commit.side_effect = RuntimeError("private")
        code, result = self.post(db=db)
        self.assertEqual(code, 500)
        self.assertNotIn("private", str(result))
