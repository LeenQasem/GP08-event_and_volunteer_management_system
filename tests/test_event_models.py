"""Increment 2 domain tests. No database connection required."""

import unittest
from datetime import date, datetime

from models import ApplicationStatus, Event, EventApplication, EventStatus


class EventTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(event_id=7, title="Cleanup", description="Clean the park",
                        event_date=date(2028, 2, 29), location="Amman", required_capacity=4,
                        organizer_user_id=10, status="Open")

    def test_new_event_and_record_round_trip(self):
        event = Event(None, " Cleanup ", " Clean the park ", date(2028, 2, 29), " Amman ", 4, 10)
        self.assertIs(event.status, EventStatus.OPEN)
        self.assertEqual(event.to_dict(), dict(self.row, event_id=None))
        saved = Event.from_record(self.row)
        self.assertEqual(saved.to_dict(), self.row)
        self.assertIs(type(saved.to_dict()["status"]), str)

    def test_database_ids(self):
        for field in ("event_id", "organizer_user_id"):
            for value in (None, 0, -1, True, 1.5, "1", 2**64):
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    Event.from_record({**self.row, field: value})
            self.assertEqual(getattr(Event.from_record({**self.row, field: 2**64-1}), field), 2**64-1)

    def test_required_text(self):
        for field in ("title", "description", "location"):
            for value in (None, 42, "", "  "):
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    Event.from_record({**self.row, field: value})

    def test_varchar_characters_and_text_bytes(self):
        for field, text in (("title", "é"*150), ("location", "é"*255),
                            ("description", "é"*32767 + "x")):
            with self.subTest(field=field):
                self.assertEqual(getattr(Event.from_record({**self.row, field: text}), field), text)
                with self.assertRaisesRegex(ValueError, field):
                    Event.from_record({**self.row, field: text + "x"})

    def test_date_only_and_mysql_range(self):
        for value in (None, "2028-02-29", datetime(2028, 2, 29), date(999, 12, 31)):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "event_date"):
                Event.from_record(dict(self.row, event_date=value))
        for value in (date(1000, 1, 1), date.max):
            self.assertEqual(Event.from_record(dict(self.row, event_date=value)).event_date, value)

    def test_positive_unsigned_capacity(self):
        for value in (None, True, 0, -1, 1.5, "4", 2**32):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "required_capacity"):
                Event.from_record(dict(self.row, required_capacity=value))
        self.assertEqual(Event.from_record(dict(self.row, required_capacity=2**32-1)).required_capacity,
                         2**32-1)

    def test_availability_uses_explicit_consumed_count(self):
        event = Event.from_record(self.row)
        self.assertTrue(event.has_available_capacity(3))
        self.assertFalse(event.has_available_capacity(4))
        self.assertFalse(event.has_available_capacity(5))
        for value in (True, -1, 1.2, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                event.has_available_capacity(value)

    def test_update_is_atomic_and_preserves_ownership(self):
        event = Event.from_record(self.row)
        with self.assertRaises(ValueError):
            event.update_details("New", "Details", date.today(), "Park", 0)
        self.assertEqual(event.to_dict(), self.row)
        event.update_details("New", "Details", date.today(), "Park", 1)
        self.assertEqual(event.to_dict(), dict(self.row, title="New", description="Details",
                                               event_date=date.today(), location="Park", required_capacity=1))

    def test_status_and_cancellation(self):
        event = Event.from_record(self.row)
        self.assertTrue(event.is_open_for_applications())
        event.cancel()
        self.assertFalse(event.is_open_for_applications())
        self.assertIs(event.status, EventStatus.CANCELLED)
        self.assertEqual(event, Event.from_record(dict(self.row, status="Cancelled")))
        for value in ("open", "Open ", "Pending", "Closed", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Event.from_record(dict(self.row, status=value))


class EventApplicationTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(application_id=5, volunteer_user_id=3, event_id=7,
                        status="Pending", submitted_at=datetime(2026, 12, 18, 10, 30))

    def test_submit_defers_database_defaults(self):
        application = EventApplication.submit(3, 7)
        self.assertIs(application.get_status(), ApplicationStatus.PENDING)
        self.assertEqual(application.to_dict(), dict(self.row, application_id=None, submitted_at=None))

    def test_record_round_trip_preserves_volunteer_event_pair(self):
        application = EventApplication.from_record(self.row)
        self.assertEqual(application.to_dict(), self.row)
        self.assertIs(type(application.to_dict()["status"]), str)
        self.assertEqual((application.volunteer_user_id, application.event_id), (3, 7))

    def test_database_ids(self):
        for field in ("application_id", "volunteer_user_id", "event_id"):
            for value in (None, 0, -1, False, 1.5, "1", 2**64):
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    EventApplication.from_record({**self.row, field: value})

    def test_invalid_record_status(self):
        for value in ("pending", "Pending ", "approved", "Rejected ", "Open", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                EventApplication.from_record(dict(self.row, status=value))

    def test_all_statuses_round_trip(self):
        for value in ("Pending", "Approved", "Rejected"):
            with self.subTest(status=value):
                row = dict(self.row, status=value)
                application = EventApplication.from_record(row)
                self.assertIs(application.get_status(), ApplicationStatus(value))
                self.assertEqual(application.to_dict(), row)
                self.assertIs(type(application.to_dict()["status"]), str)

    def test_decide_returns_copy_with_only_status_changed(self):
        application = EventApplication.from_record(self.row)
        for decision in (ApplicationStatus.APPROVED, ApplicationStatus.REJECTED):
            with self.subTest(decision=decision):
                decided = application.decide(decision)
                self.assertIs(decided.get_status(), decision)
                self.assertEqual(decided.to_dict(), dict(self.row, status=decision.value))
                self.assertEqual(application.to_dict(), self.row)

    def test_invalid_decisions_leave_application_pending(self):
        application = EventApplication.from_record(self.row)
        for value in (ApplicationStatus.PENDING, "approved", "Rejected ", "Open", "", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                application.decide(value)
        self.assertEqual(application.to_dict(), self.row)

    def test_terminal_applications_cannot_be_decided_again(self):
        for status in ("Approved", "Rejected"):
            row = dict(self.row, status=status)
            application = EventApplication.from_record(row)
            for decision in ApplicationStatus:
                with self.subTest(status=status, decision=decision), self.assertRaises(ValueError):
                    application.decide(decision)
            self.assertEqual(application.to_dict(), row)

    def test_persisted_timestamp_required(self):
        for value in (None, date.today(), "2026-12-18", 42, datetime(999, 12, 31)):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "submitted_at"):
                EventApplication.from_record(dict(self.row, submitted_at=value))
        with self.assertRaisesRegex(ValueError, "submitted_at"):
            EventApplication(None, 3, 7, submitted_at="invalid")


if __name__ == "__main__":
    unittest.main()
