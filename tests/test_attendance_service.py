"""Offline FR-16 through FR-18 service and WSGI tests."""

import io
import json
import unittest
from decimal import Decimal
from unittest.mock import Mock

from app import create_app_from_connection
from attendance_service import AttendanceService
from event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
from models import Role, User
from rbac import AuthorizationError
from tests.test_increment2_mysql import request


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


class VolunteerHoursTests(unittest.TestCase):
    def test_replace_only_hours_then_calculate_total(self):
        db = connection([(9,), ("Approved",), (8,), (11, 7, 8, "Absent", Decimal("9.50")),
                         {"total_hours": Decimal("1002.49")}])
        result = AttendanceService(db).record_volunteer_hours(actor(), 7, 8, Decimal("2.5"))
        self.assertEqual(result, dict(attendance_id=11, event_id=7, volunteer_user_id=8,
                                     attendance_status="Absent", hours=Decimal("2.50"),
                                     total_hours=Decimal("1002.49")))
        event, application, volunteer, attendance, update, total = db.cursor.return_value.execute.call_args_list
        for read in (event, application, volunteer, attendance):
            self.assertIn("FOR UPDATE", read.args[0])
        self.assertIn("FROM users WHERE user_id = ? FOR UPDATE", volunteer.args[0])
        self.assertEqual(volunteer.args[1], (8,))
        self.assertEqual(update.args, ("UPDATE attendance SET hours = ? WHERE attendance_id = ?",
                                       (Decimal("2.50"), 11)))
        self.assertIn("SUM(hours)", total.args[0])
        self.assertEqual(total.args[1], (8,))
        db.commit.assert_called_once()

    def test_empty_total(self):
        db = connection([(Decimal("0.00"),)])
        self.assertEqual(str(AttendanceService(db).calculate_total_hours(8)), "0.00")
        self.assertIn("COALESCE(SUM(hours), 0.00)", db.cursor.return_value.execute.call_args.args[0])
        db.commit.assert_not_called()

    def test_requires_owner_approval_and_existing_attendance(self):
        for rows, error in [([None], EventNotFound), ([(10,)], AuthorizationError),
                            ([(9,), None], EventConflict), ([(9,), ("Pending",)], EventConflict),
                            ([(9,), ("Rejected",)], EventConflict), ([(9,), ("Approved",), (8,), None], EventNotFound)]:
            db = connection(rows)
            with self.assertRaises(error):
                AttendanceService(db).record_volunteer_hours(actor(), 7, 8, Decimal("1"))
            self.assertEqual(db.cursor.return_value.execute.call_count, len(rows))
            db.rollback.assert_called_once()
            db.commit.assert_not_called()

    def test_invalid_domain_hours(self):
        for value in (True, 1.25, Decimal("NaN"), Decimal("Infinity"), Decimal("-0.01"),
                      Decimal("1.000"), Decimal("1000")):
            db = connection([(9,), ("Approved",), (8,), SAVED])
            with self.assertRaises(InvalidEventData):
                AttendanceService(db).record_volunteer_hours(actor(), 7, 8, value)
            self.assertEqual(db.cursor.return_value.execute.call_count, 4)
            db.rollback.assert_called_once()

    def test_invalid_ids_and_role(self):
        db = connection()
        service = AttendanceService(db)
        for pair in ((0, 8), (7, -1), (7, True), (2**64, 8)):
            with self.assertRaises(InvalidEventData):
                service.record_volunteer_hours(actor(), *pair, Decimal("1"))
        with self.assertRaises(AuthorizationError):
            service.record_volunteer_hours(actor("Volunteer"), 7, 8, Decimal("1"))
        db.cursor.assert_not_called()

    def patch(self, raw, role="Event Organizer", token="token", db=None):
        db = db or connection([(9,), ("Approved",), (8,), SAVED, (Decimal("3.00"),)])
        login = Mock()
        login.fetchone.return_value = (9, "Test", "test@example.invalid", "fixture", 3, None, None, role)
        db.cursor.side_effect = [login, db.cursor.return_value, db.cursor.return_value]
        env = {"REQUEST_METHOD": "PATCH", "PATH_INFO": "/api/events/7/attendance/8/hours",
               "wsgi.input": io.BytesIO(raw), "CONTENT_LENGTH": str(len(raw))}
        if token:
            env["HTTP_AUTHORIZATION"] = "Bearer " + token
        start = Mock()
        body = b"".join(create_app_from_connection(db)(env, start))
        return int(start.call_args.args[0][:3]), json.loads(body)

    def test_exact_json_hours_and_two_decimal_response(self):
        for raw, expected in [(b'0', "0.00"), (b'1', "1.00"), (b'0.1', "0.10"), (b'"2.50"', "2.50"),
                              (b'999.99', "999.99")]:
            code, result = self.patch(b'{"hours":' + raw + b'}')
            self.assertEqual(code, 200)
            self.assertEqual(result["hours"], expected)
            self.assertEqual(result["total_hours"], "3.00")

    def test_invalid_json_hours_without_rounding(self):
        for raw in (b'true', b'false', b'null', b'[]', b'{}', b'""', b'"1_0"', b'"NaN"', b'Infinity',
                    b'NaN', b'-1', b'1000', b'0.001', b'"2.500"', b'1.00000000000000000001', b'1e400'):
            with self.subTest(raw=raw):
                self.assertEqual(self.patch(b'{"hours":' + raw + b'}')[0], 400)
        for body in (b'{}', b'{"hours":1,"attendance_status":"Present"}'):
            self.assertEqual(self.patch(body)[0], 400)

    def test_auth_and_missing_record(self):
        body = b'{"hours":1}'
        self.assertEqual(self.patch(body, token=None)[0], 401)
        self.assertEqual(self.patch(body, role="Volunteer")[0], 403)
        self.assertEqual(self.patch(body, db=connection([(9,), ("Approved",), (8,), None]))[0], 404)

    def test_write_total_and_commit_failures_roll_back(self):
        for stage in ("write", "total", "commit"):
            db = connection([(9,), ("Approved",), (8,), SAVED, (Decimal("1.00"),)])
            failure = RuntimeError("private")
            if stage == "commit":
                db.commit.side_effect = failure
            else:
                db.cursor.return_value.execute.side_effect = [None] * (4 if stage == "write" else 5) + [failure]
            code, body = self.patch(b'{"hours":1}', db=db)
            self.assertEqual(code, 500)
            self.assertNotIn("private", str(body))
            db.rollback.assert_called_once()


class AttendanceHistoryTests(unittest.TestCase):
    def get(self, db, token="token", role="Volunteer", path="me/attendance", data=None):
        login = Mock()
        login.fetchone.return_value = None if token == "invalid" else (
            8, "Test", "test@example.invalid", "fixture", 3, None, None, role)
        db.cursor.side_effect = [login, db.cursor.return_value]
        return request(db, "GET", path, token, data)

    def test_session_scoped_projection_and_exact_total(self):
        db = Mock()
        cursor = db.cursor.return_value
        cursor.fetchall.return_value = [
            (11, 7, "Present", Decimal("999.99")),
            dict(attendance_id=10, event_id=9, attendance_status="Absent", hours=Decimal("0.1")),
        ]
        self.assertEqual(self.get(db), (200, {
            "attendance_records": [
                dict(attendance_id=11, event_id=7, attendance_status="Present", hours="999.99"),
                dict(attendance_id=10, event_id=9, attendance_status="Absent", hours="0.10"),
            ],
            "total_hours": "1000.09",
        }))
        cursor.execute.assert_called_once()
        sql, params = cursor.execute.call_args.args
        self.assertIn("WHERE volunteer_user_id = ?", sql)
        self.assertEqual(params, (8,))
        self.assertIn("ORDER BY event_id, attendance_id", sql)
        self.assertNotIn("FOR UPDATE", sql)
        cursor.close.assert_called_once()
        db.commit.assert_not_called()

    def test_empty_snapshot_does_not_query_again(self):
        db = Mock()
        db.cursor.return_value.fetchall.return_value = []
        self.assertEqual(self.get(db), (200, {"attendance_records": [], "total_hours": "0.00"}))
        db.cursor.return_value.execute.assert_called_once()

    def test_service_requires_persisted_volunteer(self):
        db = Mock()
        for user in (None, actor(), actor("Administrator"), actor("Volunteer", None)):
            with self.assertRaises(AuthorizationError):
                AttendanceService(db).view_attendance_and_hours(user)
        db.cursor.assert_not_called()

    def test_invalid_session_or_wrong_role(self):
        for options, code in [({"token": None}, 401), ({"token": "invalid"}, 401),
                              ({"role": "Event Organizer"}, 403), ({"role": "Administrator"}, 403)]:
            db = Mock()
            self.assertEqual(self.get(db, **options)[0], code)
            db.cursor.return_value.execute.assert_not_called()

    def test_identity_overrides(self):
        for field in ("volunteer_id", "volunteer_user_id", "user_id"):
            self.assertEqual(self.get(Mock(), path=f"me/attendance?{field}=9")[0], 400)
            self.assertEqual(self.get(Mock(), data={field: 9})[0], 400)

    def test_database_errors_are_sanitized(self):
        for stage in ("execute", "fetchall"):
            db = Mock()
            cursor = db.cursor.return_value
            getattr(cursor, stage).side_effect = RuntimeError("private")
            code, body = self.get(db)
            self.assertEqual(code, 500)
            self.assertNotIn("private", str(body))
            cursor.close.assert_called_once()
            db.rollback.assert_called_once()
