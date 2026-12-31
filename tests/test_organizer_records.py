"""Offline tests for organizer record listings, account rules, static pages and audit logging."""

import unittest
from decimal import Decimal
from unittest.mock import Mock, patch

import run_server
from attendance_service import AttendanceService
from controllers import AdminUserController, AuthController
from database import DatabaseError
from event_service import EventDatabaseError, EventNotFound, InvalidEventData
from login_service import InvalidCredentials
from models import Role, User
from rbac import AuthorizationError
from task_service import TaskService
from user_management_service import AccountInUse, InvalidUserManagementData, UserManagementService


def actor(role="Event Organizer", uid=9):
    return User(uid, "Test", "test@example.invalid", "fixture", Role(1, role))


def connection(owner=(9,), rows=()):
    db = Mock()
    db.cursor.return_value.fetchone.return_value = owner
    db.cursor.return_value.fetchall.return_value = rows
    return db


class OrganizerRecordTests(unittest.TestCase):
    def listings(self, db):
        return TaskService(db).view_event_tasks, AttendanceService(db).view_event_attendance

    def test_owner_reads_saved_records(self):
        tasks = TaskService(connection(rows=[(11, 7, 8, "Setup", "Chairs", "Sam")]))
        self.assertEqual(tasks.view_event_tasks(actor(), 7), [dict(
            task_assignment_id=11, event_id=7, volunteer_user_id=8, task_name="Setup",
            task_description="Chairs", full_name="Sam")])
        attendance = AttendanceService(connection(rows=[(3, 7, 8, "Present", Decimal("2.5"))]))
        record = attendance.view_event_attendance(actor(), 7)[0]
        self.assertEqual((record["attendance_status"], str(record["hours"])), ("Present", "2.50"))

    def test_other_organizers_missing_events_and_bad_ids(self):
        for owner, event_id, error in (((4,), 7, AuthorizationError), (None, 7, EventNotFound),
                                       ((9,), 0, InvalidEventData)):
            db = connection(owner)
            for listing in self.listings(db):
                with self.subTest(error=error.__name__), self.assertRaises(error):
                    listing(actor(), event_id)
            db.cursor.return_value.fetchall.assert_not_called()

    def test_wrong_role_and_database_failure(self):
        db = connection()
        for listing in self.listings(db):
            with self.assertRaises(AuthorizationError):
                listing(actor("Volunteer"), 7)
        db.cursor.return_value.execute.side_effect = RuntimeError("private detail")
        for listing in self.listings(db):
            with self.assertRaises(EventDatabaseError) as caught:
                listing(actor(), 7)
            self.assertNotIn("private", str(caught.exception))


class AccountRuleTests(unittest.TestCase):
    def test_administrator_cannot_delete_own_account(self):
        db = Mock()
        with self.assertRaises(InvalidUserManagementData):
            UserManagementService(db).delete_user(actor("Administrator", 1), 1)
        db.cursor.assert_not_called()

    def test_account_with_records_is_kept(self):
        db = Mock()
        db.cursor.return_value.fetchone.return_value = (8, "Sam", "s@example.invalid", "x", 3, None, None, "Volunteer")
        db.cursor.return_value.execute.side_effect = [None, Exception(1451, "foreign key constraint fails")]
        with self.assertRaises(AccountInUse):
            UserManagementService(db).delete_user(actor("Administrator", 1), 8)
        db.commit.assert_not_called()
        db.rollback.assert_called_once()


class ServerTests(unittest.TestCase):
    def test_pages_load_without_a_database(self):
        with patch.object(run_server, "connect", side_effect=DatabaseError("down")):
            for path, status in (("/", "200"), ("/events.html", "200"), ("/events.js", "200"),
                                 ("/events.css", "200"), ("/api/events", "500")):
                start = Mock()
                run_server.application({"REQUEST_METHOD": "GET", "PATH_INFO": path}, start)
                with self.subTest(path=path):
                    self.assertTrue(start.call_args.args[0].startswith(status))


class AuditLogTests(unittest.TestCase):
    def test_logins_are_logged_without_credentials(self):
        login = Mock()
        login.login.side_effect = [InvalidCredentials("no"), {
            "user": {"user_id": 4}, "access_token": "secret-token", "expires_at": "later"}]
        controller = AuthController(Mock(), login)
        with self.assertLogs("evms.audit", "INFO") as logs:
            with self.assertRaises(InvalidCredentials):
                controller.login("sam@example.invalid", "secret-password")
            controller.login("sam@example.invalid", "secret-password")
        text = "\n".join(logs.output)
        self.assertIn("login_failed", text)
        self.assertIn("login_succeeded user_id=4", text)
        self.assertNotIn("secret", text)
        self.assertNotIn("sam@", text)

    def test_admin_actions_name_the_administrator(self):
        login, service = Mock(), Mock()
        login.authenticate_token.return_value = actor("Administrator", 1)
        service.assign_role.return_value = service.update_user.return_value = {}
        controller = AdminUserController(login, service)
        with self.assertLogs("evms.audit", "INFO") as logs:
            controller.assign_role("token", 8, "VOLUNTEER")
            controller.update_user("token", 8, {"full_name": "Private Name"})
            controller.delete_user("token", 8)
        self.assertEqual(sum("admin_id=1 user_id=8" in line for line in logs.output), 3)
        self.assertNotIn("Private Name", "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
