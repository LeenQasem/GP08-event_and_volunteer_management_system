"""Increment 4 report model and aggregation service tests."""

import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import Mock

from analytics_service import AnalyticsService
from controllers import AnalyticsController
from event_service import EventNotFound, InvalidEventData
from models import EventStatisticsReport, PlatformStatisticsReport, ReportType, Role, User
from rbac import AuthorizationError


def actor(role="Event Organizer", uid=9):
    return User(uid, "Test", "test@example.invalid", "fixture", Role(3, role))


class AnalyticsServiceTests(unittest.TestCase):
    def db(self, rows):
        connection = Mock()
        connection.cursor.return_value.fetchone.side_effect = rows
        return connection

    def test_event_aggregate_and_owner_scope(self):
        connection = self.db([{"organizer_user_id": 9},
            {"event_id": 7, "total_applications": 3, "pending_count": 1, "approved_count": 1,
             "rejected_count": 1, "attended_count": 1, "absent_count": 0,
             "total_volunteer_hours": Decimal("2.50")}])
        report = AnalyticsService(connection).get_event_participation_statistics(actor(), 7)
        self.assertIsInstance(report, EventStatisticsReport)
        self.assertEqual(report.to_dict()["total_volunteer_hours"], Decimal("2.50"))
        calls = connection.cursor.return_value.execute.call_args_list
        self.assertEqual(calls[0].args[1], (7,))
        self.assertEqual(calls[1].args[1], (7, 9))
        self.assertIn("LEFT JOIN", calls[1].args[0])

    def test_event_zeroes_missing_and_foreign_owner(self):
        connection = self.db([{"organizer_user_id": 9}, (7, None, None, None, None, None, None, None)])
        report = AnalyticsService(connection).get_event_participation_statistics(actor(), 7).to_dict()
        self.assertEqual([report[k] for k in ("total_applications", "pending_count", "approved_count",
            "rejected_count", "attended_count", "absent_count")], [0] * 6)
        self.assertEqual(report["total_volunteer_hours"], Decimal("0.00"))
        with self.assertRaises(EventNotFound):
            AnalyticsService(self.db([None])).get_event_participation_statistics(actor(), 7)
        with self.assertRaises(AuthorizationError):
            AnalyticsService(self.db([{"organizer_user_id": 10}])).get_event_participation_statistics(actor(), 7)

    def test_event_requires_organizer_and_valid_id(self):
        service = AnalyticsService(self.db([]))
        for role in ("Volunteer", "Administrator"):
            with self.subTest(role=role), self.assertRaises(AuthorizationError):
                service.get_event_participation_statistics(actor(role), 7)
        with self.assertRaises(AuthorizationError):
            service.get_event_participation_statistics(None, 7)
        with self.assertRaises(InvalidEventData):
            service.get_event_participation_statistics(actor(), 0)

    def test_platform_unfiltered_and_date_bounded(self):
        row = (10, 5, 3, 2, 4, 3, 1, 7, 4, Decimal("6.25"))
        connection = self.db([row, row])
        service = AnalyticsService(connection)
        all_data = service.get_platform_statistics(actor("Administrator"))
        bounded = service.get_platform_statistics(actor("Administrator"), "2026-01-01", "2026-12-31")
        self.assertIsInstance(all_data, PlatformStatisticsReport)
        self.assertEqual((all_data.total_administrators, all_data.total_volunteer_hours), (2, Decimal("6.25")))
        self.assertEqual((bounded.date_range_start, bounded.date_range_end),
                         (date(2026, 1, 1), date(2026, 12, 31)))
        calls = connection.cursor.return_value.execute.call_args_list
        self.assertEqual(calls[0].args[1], (None, None))
        self.assertEqual(calls[1].args[1], (date(2026, 1, 1), date(2026, 12, 31)))

    def test_platform_rejects_bad_dates_and_non_admin(self):
        service = AnalyticsService(self.db([]))
        for start, end in (("2026-1-01", None), ("not-a-date", None),
                           ("2026-12-31", "2026-01-01")):
            with self.subTest(start=start, end=end), self.assertRaises(InvalidEventData):
                service.get_platform_statistics(actor("Administrator"), start, end)
        for principal in (None, actor("Volunteer"), actor("Event Organizer")):
            with self.subTest(principal=principal), self.assertRaises(AuthorizationError):
                service.get_platform_statistics(principal)

    def test_report_serialization(self):
        event = EventStatisticsReport(report_type=ReportType.EVENT_PARTICIPATION,
                                      event_id=4, total_volunteer_hours=Decimal("2.5"))
        platform = PlatformStatisticsReport(report_type=ReportType.PLATFORM_SUMMARY,
                                            total_volunteer_hours=Decimal("3"))
        self.assertEqual(event.to_dict()["total_volunteer_hours"], Decimal("2.50"))
        self.assertEqual(platform.to_dict()["total_volunteer_hours"], Decimal("3.00"))


class AnalyticsControllerTests(unittest.TestCase):
    def test_controller_authenticates_actor_and_serializes_report(self):
        login, service = Mock(), Mock()
        organizer = actor()
        login.authenticate_token.return_value = organizer
        report = EventStatisticsReport(report_type=ReportType.EVENT_PARTICIPATION, event_id=7)
        service.get_event_participation_statistics.return_value = report
        controller = AnalyticsController(login, service)
        self.assertEqual(controller.view_event_participation_statistics("organizer-token", 7), report.to_dict())
        service.get_event_participation_statistics.assert_called_once_with(organizer, 7)

        administrator = actor("Administrator")
        login.authenticate_token.return_value = administrator
        platform = PlatformStatisticsReport(report_type=ReportType.PLATFORM_SUMMARY)
        service.get_platform_statistics.return_value = platform
        self.assertEqual(controller.view_platform_statistics("admin-token", "2026-01-01", None), platform.to_dict())
        service.get_platform_statistics.assert_called_once_with(administrator, "2026-01-01", None)


if __name__ == "__main__":
    unittest.main()
