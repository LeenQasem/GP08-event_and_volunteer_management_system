"""Offline Increment 4 report model and service tests."""

import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import Mock

from analytics_service import AnalyticsService
from event_service import EventNotFound, InvalidEventData
from models import (EventStatisticsReport, PlatformStatisticsReport, ReportType, Role, User)
from rbac import AuthorizationError


def actor(role="Event Organizer", uid=9):
    return User(uid, "Test", "test@example.invalid", "fixture", Role(3, role))


class AnalyticsServiceTests(unittest.TestCase):
    def connection(self, rows):
        db = Mock()
        db.cursor.return_value.fetchone.side_effect = rows
        return db

    def test_event_statistics_uses_owner_and_aggregate_query(self):
        db = self.connection([
            {"organizer_user_id": 9},
            {"event_id": 7, "total_applications": 3, "pending_count": 1,
             "approved_count": 1, "rejected_count": 1, "attended_count": 1,
             "absent_count": 0, "total_volunteer_hours": Decimal("2.50")},
        ])
        report = AnalyticsService(db).get_event_participation_statistics(actor(), 7)
        self.assertIsInstance(report, EventStatisticsReport)
        self.assertEqual(report.to_dict()["total_volunteer_hours"], Decimal("2.50"))
        calls = db.cursor.return_value.execute.call_args_list
        self.assertIn("FROM events WHERE event_id = ?", calls[0].args[0])
        self.assertEqual(calls[0].args[1], (7,))
        self.assertIn("LEFT JOIN", calls[1].args[0])
        self.assertEqual(calls[1].args[1], (7, 9))

    def test_zero_activity_defaults(self):
        db = self.connection([{"organizer_user_id": 9},
                              (7, None, None, None, None, None, None, None)])
        result = AnalyticsService(db).get_event_participation_statistics(actor(), 7).to_dict()
        for name in ("total_applications", "pending_count", "approved_count", "rejected_count",
                     "attended_count", "absent_count"):
            self.assertEqual(result[name], 0)
        self.assertEqual(result["total_volunteer_hours"], Decimal("0.00"))

    def test_event_not_found_and_foreign_owner(self):
        with self.assertRaises(EventNotFound):
            AnalyticsService(self.connection([None])).get_event_participation_statistics(actor(), 7)
        with self.assertRaises(AuthorizationError):
            AnalyticsService(self.connection([{"organizer_user_id": 10}])).get_event_participation_statistics(actor(), 7)

    def test_event_role_and_id_validation(self):
        db = self.connection([])
        service = AnalyticsService(db)
        for role in ("Volunteer", "Administrator"):
            with self.subTest(role=role), self.assertRaises(AuthorizationError):
                service.get_event_participation_statistics(actor(role), 7)
        with self.assertRaises(AuthorizationError):
            service.get_event_participation_statistics(None, 7)
        with self.assertRaises(InvalidEventData):
            service.get_event_participation_statistics(actor(), 0)
        db.cursor.assert_not_called()

    def test_platform_unfiltered_and_bounded(self):
        row = (10, 5, 3, 2, 4, 3, 1, 7, 4, Decimal("6.25"))
        db = self.connection([row, row])
        service = AnalyticsService(db)
        unfiltered = service.get_platform_statistics(actor("Administrator"))
        bounded = service.get_platform_statistics(actor("Administrator"), "2026-01-01", "2026-12-31")
        self.assertIsInstance(unfiltered, PlatformStatisticsReport)
        self.assertEqual(unfiltered.total_administrators, 2)
        self.assertEqual(unfiltered.total_volunteer_hours, Decimal("6.25"))
        self.assertEqual((bounded.date_range_start, bounded.date_range_end),
                         (date(2026, 1, 1), date(2026, 12, 31)))
        calls = db.cursor.return_value.execute.call_args_list
        self.assertIn("WITH date_bounds", calls[0].args[0])
        self.assertEqual(calls[0].args[1], (None, None))
        self.assertEqual(calls[1].args[1], (date(2026, 1, 1), date(2026, 12, 31)))

    def test_platform_date_validation_and_role(self):
        db = self.connection([])
        service = AnalyticsService(db)
        for values in (("2026-1-01", None), ("nonsense", None), ("2026-12-31", "2026-01-01")):
            with self.subTest(values=values), self.assertRaises(InvalidEventData):
                service.get_platform_statistics(actor("Administrator"), *values)
        for principal in (None, actor("Volunteer"), actor("Event Organizer")):
            with self.subTest(principal=principal), self.assertRaises(AuthorizationError):
                service.get_platform_statistics(principal)
        db.cursor.assert_not_called()

    def test_report_serialization(self):
        event = EventStatisticsReport(report_type=ReportType.EVENT_PARTICIPATION,
                                      event_id=8, total_volunteer_hours=Decimal("2.5"))
        platform = PlatformStatisticsReport(report_type=ReportType.PLATFORM_SUMMARY,
                                            total_volunteer_hours=Decimal("3"))
        self.assertEqual(event.to_dict()["report_type"], "EVENT_PARTICIPATION")
        self.assertEqual(event.to_dict()["total_volunteer_hours"], Decimal("2.50"))
        self.assertEqual(platform.to_dict()["total_volunteer_hours"], Decimal("3.00"))


if __name__ == "__main__":
    unittest.main()
