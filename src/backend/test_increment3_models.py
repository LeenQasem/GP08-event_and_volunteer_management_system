"""Offline UC06 domain validation and record mapping."""

import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime
from decimal import Decimal

from models import Attendance, AttendanceStatus, Task, TaskStatus, VolunteerParticipationSummary


TASK = dict(task_assignment_id=1, event_id=7, volunteer_user_id=8,
            task_name="Welcome", task_description="Greet participants")
ATTENDANCE = dict(attendance_id=2, event_id=7, volunteer_user_id=8,
                  attendance_status="Present", hours=Decimal("2.50"))
INVALID_HOURS = (None, True, 1, 0.1, "1.00", Decimal("-0.01"), Decimal("0.001"),
                 Decimal("NaN"), Decimal("sNaN"), Decimal("Infinity"), Decimal("-Infinity"))


class IdentifierTests(unittest.TestCase):
    def test_persisted_unsigned_identifiers(self):
        for model, row, key in ((Task, TASK, "task_assignment_id"),
                                (Attendance, ATTENDANCE, "attendance_id")):
            for field in (key, "event_id", "volunteer_user_id"):
                for value in (None, 0, -1, True, "1", 1.5, 2**64):
                    with self.subTest(model=model, field=field, value=value), self.assertRaises(ValueError):
                        model.from_record({**row, field: value})
                maximum = {**row, field: 2**64 - 1}
                self.assertEqual(model.from_record(maximum).to_dict(), maximum)

    def test_only_new_records_can_defer_primary_keys(self):
        self.assertIsNone(Task(None, 7, 8, "Name", "Details").task_id)
        self.assertIsNone(Attendance(None, 7, 8, "Present").attendance_id)
        with self.assertRaises(ValueError):
            Task(0, 7, 8, "Name", "Details")
        with self.assertRaises(ValueError):
            Attendance(-1, 7, 8, "Present")


class TaskTests(unittest.TestCase):
    def test_assignment_mapping_without_invented_status(self):
        task = Task.from_record(TASK)
        self.assertEqual((task.task_id, task.name, task.description), (1, "Welcome", "Greet participants"))
        self.assertIsNone(task.status)
        self.assertEqual(task.to_dict(), TASK)
        with self.assertRaises(FrozenInstanceError):
            task.name = "Changed"

    def test_uml_status_is_in_memory_only(self):
        for value in ("ASSIGNED", "IN_PROGRESS", "COMPLETED"):
            task = Task(1, 7, 8, "Welcome", "Greet participants", value)
            self.assertIs(task.status, TaskStatus(value))
            self.assertEqual(task.to_dict(), TASK)
        with self.assertRaises(ValueError):
            Task(1, 7, 8, "Name", "Details", "unknown")

    def test_required_trimmed_text(self):
        task = Task(None, 7, 8, " Name ", " Details ")
        self.assertEqual((task.name, task.description), ("Name", "Details"))
        for field in ("task_name", "task_description"):
            for value in (None, "", "  ", 12):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    Task.from_record({**TASK, field: value})

    def test_name_character_and_description_byte_limits(self):
        task = Task(None, 7, 8, "é" * 150, "€" * 21845)
        self.assertEqual(len(task.description.encode("utf-8")), 65535)
        with self.assertRaises(ValueError):
            Task(None, 7, 8, "é" * 151, "Details")
        with self.assertRaises(ValueError):
            Task(None, 7, 8, "Name", "€" * 21846)
        with self.assertRaises(ValueError):
            Task(None, 7, 8, "Name", "x" * 65536)


class AttendanceTests(unittest.TestCase):
    def test_record_round_trip_without_timestamp(self):
        for status in ("Present", "Absent"):
            row = dict(ATTENDANCE, attendance_status=status, hours=Decimal("0.00"))
            record = Attendance.from_record(row)
            self.assertIs(record.status, AttendanceStatus(status))
            self.assertIsNone(record.recorded_at)
            self.assertEqual(record.to_dict(), row)
            self.assertIs(type(record.to_dict()["attendance_status"]), str)
            self.assertIsInstance(record.to_dict()["hours"], Decimal)

    def test_status_change_returns_new_record(self):
        original = Attendance(None, 7, 8, AttendanceStatus.ABSENT)
        self.assertEqual(original.hours_worked, Decimal("0.00"))
        updated = original.update_status(AttendanceStatus.PRESENT)
        self.assertEqual(updated, Attendance(None, 7, 8, "Present"))
        self.assertIs(original.status, AttendanceStatus.ABSENT)
        with self.assertRaises(FrozenInstanceError):
            original.status = AttendanceStatus.PRESENT

    def test_invalid_statuses(self):
        record = Attendance.from_record(ATTENDANCE)
        for value in ("present", "Absent ", "Pending", "", None, 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                record.update_status(value)
        self.assertEqual(record.to_dict(), ATTENDANCE)

    def test_hours_boundaries_and_immutable_updates(self):
        record = Attendance.from_record(ATTENDANCE)
        for value in ("0", "0.01", "1.5", "999.99"):
            hours = Decimal(value)
            self.assertEqual(record.record_hours(hours).to_dict(), dict(ATTENDANCE, hours=hours))
        self.assertEqual(record.to_dict(), ATTENDANCE)

    def test_invalid_hours_are_never_rounded(self):
        record = Attendance.from_record(ATTENDANCE)
        for value in INVALID_HOURS + (Decimal("1000.00"), Decimal("999.999")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                record.record_hours(value)
        self.assertEqual(record.to_dict(), ATTENDANCE)

    def test_explicit_timestamp_is_in_memory_only(self):
        stamp = datetime(2026, 12, 18, 12, 30)
        record = Attendance(2, 7, 8, "Present", recorded_at=stamp).record_hours(Decimal("2.50"))
        self.assertEqual(record.recorded_at, stamp)
        self.assertEqual(record.to_dict(), ATTENDANCE)
        with self.assertRaises(ValueError):
            Attendance(2, 7, 8, "Present", recorded_at="2026-12-18")


class ParticipationSummaryTests(unittest.TestCase):
    def test_empty_summary(self):
        summary = VolunteerParticipationSummary((), Decimal("0.00"))
        self.assertEqual(summary.to_dict(), {"attendance_records": [], "total_hours": Decimal("0.00")})

    def test_immutable_history_and_total_above_single_record_limit(self):
        rows = [dict(ATTENDANCE, hours=Decimal("999.99")),
                dict(ATTENDANCE, attendance_id=3, event_id=9, hours=Decimal("0.02"))]
        records = [Attendance.from_record(row) for row in rows]
        summary = VolunteerParticipationSummary(records, Decimal("1000.01"))
        records.clear()
        self.assertIsInstance(summary.attendance_records, tuple)
        self.assertEqual(summary.to_dict(), {"attendance_records": rows, "total_hours": Decimal("1000.01")})

    def test_invalid_records_and_totals(self):
        with self.assertRaises(ValueError):
            VolunteerParticipationSummary((ATTENDANCE,), Decimal("2.50"))
        for value in INVALID_HOURS:
            with self.subTest(value=value), self.assertRaises(ValueError):
                VolunteerParticipationSummary((), value)


if __name__ == "__main__":
    unittest.main()
