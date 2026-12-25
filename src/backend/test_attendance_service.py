"""Offline FR-16 service and WSGI tests."""

import unittest
from decimal import Decimal
from unittest.mock import Mock

from attendance_service import AttendanceService
from event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
from models import Role, User
from rbac import AuthorizationError
from test_increment2_mysql import request


def actor(role="Event Organizer", uid=9):
    return User(uid, "Test", "test@example.invalid", "fixture", Role(3, role))


SAVED = (11, 7, 8, "Present", Decimal("0.00"))


def connection(rows=((9,), ("Approved",), SAVED)):
    db = Mock()
    db.cursor.return_value.fetchone.side_effect = rows
    return db


class AttendanceServiceTests(unittest.TestCase):
    def test_event_first_locking_and_status_only_write(self):
        db = connection()
        result = AttendanceService(db).record_attendance(actor(), 7, 8, "Present")
        self.assertEqual(result, dict(attendance_id=11, event_id=7, volunteer_user_id=8,
                                      attendance_status="Present", hours=Decimal("0.00")))
        event, approval, insert, read = db.cursor.return_value.execute.call_args_list
        self.assertIn("FROM events WHERE event_id = ? FOR UPDATE", event.args[0])
        self.assertEqual(event.args[1], (7,))
        self.assertIn("WHERE event_id = ? AND volunteer_user_id = ? FOR UPDATE", approval.args[0])
        self.assertEqual(approval.args[1], (7, 8))
        self.assertIn("ON DUPLICATE KEY UPDATE attendance_status = ?", insert.args[0])
        self.assertNotIn("hours", insert.args[0])
        self.assertEqual(insert.args[1], (7, 8, "Present", "Present"))
        self.assertEqual(read.args[1], (7, 8))
        db.commit.assert_called_once()
        db.rollback.assert_not_called()

    def test_absent_keeps_recorded_hours(self):
        saved = dict(attendance_id=11, event_id=7, volunteer_user_id=8,
                     attendance_status="Absent", hours=Decimal("2.75"))
        db = connection([{"organizer_user_id": 9}, {"status": "Approved"}, saved])
        self.assertEqual(AttendanceService(db).record_attendance(actor(), 7, 8, "Absent"), saved)

    def test_service_requires_authenticated_organizer(self):
        db = connection()
        for user in (None, actor(uid=None), actor("Volunteer"), actor("Administrator")):
            with self.assertRaises(AuthorizationError):
                AttendanceService(db).record_attendance(user, 7, 8, "Present")
        db.cursor.assert_not_called()

    def test_invalid_inputs_before_access(self):
        db = connection()
        for value in (0, -1, True, 2**64, "7", None):
            for pair in ((value, 8), (7, value)):
                with self.assertRaises(InvalidEventData):
                    AttendanceService(db).record_attendance(actor(), *pair, "Present")
        for value in ("present", "Absent ", "Pending", "", None, True, [], {}):
            with self.assertRaises(InvalidEventData):
                AttendanceService(db).record_attendance(actor(), 7, 8, value)
        db.cursor.assert_not_called()

    def test_ownership_and_approval_before_write(self):
        for rows, error in [([None], EventNotFound), ([(10,)], AuthorizationError),
                            ([(9,), None], EventConflict), ([(9,), ("Pending",)], EventConflict),
                            ([(9,), ("Rejected",)], EventConflict)]:
            db = connection(rows)
            with self.assertRaises(error):
                AttendanceService(db).record_attendance(actor(), 7, 8, "Absent")
            self.assertEqual(db.cursor.return_value.execute.call_count, len(rows))
            db.rollback.assert_called_once()
            db.commit.assert_not_called()

    def test_invalid_readback_rolls_back(self):
        for row in (None, (11, 7, 9, "Present", Decimal("0")), (11, 7, 8, "Absent", Decimal("0"))):
            db = connection([(9,), ("Approved",), row])
            with self.assertRaises(EventDatabaseError):
                AttendanceService(db).record_attendance(actor(), 7, 8, "Present")
            db.rollback.assert_called_once()
            db.commit.assert_not_called()


class AttendanceRouteTests(unittest.TestCase):
    def put(self, payload=None, path="events/7/attendance/8", role="Event Organizer", token="token", db=None):
        db = db or connection()
        login = Mock()
        login.fetchone.return_value = None if token == "invalid" else (
            9, "Test", "test@example.invalid", "fixture", 3, None, None, role)
        db.cursor.side_effect = [login, db.cursor.return_value]
        return request(db, "PUT", path, token, {"attendance_status": "Present"} if payload is None else payload)

    def test_saved_record_and_access(self):
        self.assertEqual(self.put(), (200, dict(attendance_id=11, event_id=7, volunteer_user_id=8,
                                                 attendance_status="Present", hours="0.00")))
        for token in (None, "invalid"):
            self.assertEqual(self.put(token=token)[0], 401)
        for role in ("Volunteer", "Administrator"):
            self.assertEqual(self.put(role=role)[0], 403)
        self.assertEqual(self.put(db=connection([(10,)]))[0], 403)
        self.assertEqual(self.put(db=connection([None]))[0], 404)
        self.assertEqual(self.put(db=connection([(9,), None]))[0], 409)

    def test_invalid_paths_and_payloads(self):
        for path in ("events/x/attendance/8", "events/0/attendance/8", "events/7/attendance/-1",
                     "events/7/attendance/0", "events/7/attendance/8?hours=1"):
            self.assertEqual(self.put(path=path)[0], 400)
        for data in ({}, {"attendance_status": "Late"}, {"attendance_status": "Absent", "hours": 0},
                     {"attendance_status": "Present", "volunteer_user_id": 9}):
            self.assertEqual(self.put(data)[0], 400)

    def test_write_and_commit_failures_are_sanitized(self):
        for stage in ("write", "commit"):
            db = connection()
            cursor = db.cursor.return_value
            if stage == "write":
                cursor.execute.side_effect = [None, None, RuntimeError("private")]
            else:
                db.commit.side_effect = RuntimeError("private")
            code, body = self.put(db=db)
            self.assertEqual(code, 500)
            self.assertNotIn("private", str(body))
            db.rollback.assert_called_once()
            cursor.close.assert_called_once()
