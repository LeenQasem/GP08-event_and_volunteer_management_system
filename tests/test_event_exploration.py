"""Offline public event reads using real SQL against in-memory fixtures."""

import json
import sqlite3
import unittest
from datetime import date
from unittest.mock import Mock

from app import create_app_from_connection
from controllers import EventExplorationController
from event_exploration_service import EventExplorationService
from event_service import EventDatabaseError, EventNotFound, InvalidEventData


class ExplorationFixture(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        # Emulate MySQL LOCATE and Connector/Python's DATE conversion.
        self.db.create_function("LOCATE", 2, lambda term, text:
                                text.casefold().find(term.casefold()) + 1 if term is not None else None)
        self.db.executescript("""
            CREATE TABLE events (event_id INTEGER, title TEXT, description TEXT,
                event_date TEXT, location TEXT, required_capacity INTEGER,
                status TEXT, organizer_user_id INTEGER);
            CREATE TABLE event_applications (event_id INTEGER, status TEXT);
            INSERT INTO events VALUES
                (1,'Park cleanup','Bring gloves','2030-06-02','Amman',3,'Open',8),
                (2,'Tree planting','Park project','2030-06-01','Irbid',4,'Open',9),
                (3,'Park walk','Full','2030-06-01','Amman',1,'Open',8),
                (4,'Park tour','Cancelled','2030-06-01','Amman',2,'Cancelled',8),
                (5,'100% fun','Games','2030-06-02','East Amman',1,'Open',8);
            INSERT INTO event_applications VALUES (1,'Pending'),(1,'Pending'),(3,'Pending');
        """)
        self.db.row_factory = lambda cursor, row: (*row[:3], date.fromisoformat(row[3]), *row[4:])
        self.service = EventExplorationService(self.db)


class ExplorationServiceTests(ExplorationFixture):
    def test_browse_filters_and_orders_by_date_then_id(self):
        events = self.service.browse_events()
        self.assertEqual([(e["event_id"], e["available_capacity"]) for e in events],
                         [(2, 4), (1, 1), (5, 1)])

    def test_mixed_status_capacity(self):
        self.db.execute("INSERT INTO event_applications VALUES (1,'Rejected')")
        self.assertEqual(self.service.view_event_details(1)["available_capacity"], 1)
        self.db.execute("INSERT INTO event_applications VALUES (1,'Approved')")
        self.assertEqual(self.service.view_event_details(1)["available_capacity"], 0)
        for results in (self.service.browse_events(), self.service.search_events("Park")):
            self.assertNotIn(1, [event["event_id"] for event in results])

    def test_optional_browse_filters(self):
        events = self.service.browse_events("2030-06-02", "east")
        self.assertEqual([e["event_id"] for e in events], [5])

    def test_title_and_description_exclude_full_and_cancelled(self):
        events = self.service.search_events(" PARK ")
        self.assertEqual([e["event_id"] for e in events], [2, 1])

    def test_filters_combine_with_keyword(self):
        self.assertEqual(len(self.service.search_events("park", "2030-06-02", "amm")), 1)
        self.assertEqual(self.service.search_events("park", "2030-06-01", "Amman"), [])

    def test_search_treats_wildcards_and_quotes_literally(self):
        self.assertEqual([e["event_id"] for e in self.service.search_events("%")], [5])
        self.assertEqual(self.service.search_events("' OR 1=1 --"), [])

    def test_full_and_cancelled_details_are_visible(self):
        for event_id, status in ((3, "Open"), (4, "Cancelled")):
            result = self.service.view_event_details(event_id)
            self.assertEqual(result["status"], status)
            self.assertEqual(result["available_capacity"], 0)

    def test_invalid_and_missing_identifiers(self):
        for value in (0, -1, None, False, 1.5, 2**64):
            with self.subTest(value=value), self.assertRaises(InvalidEventData):
                self.service.view_event_details(value)
        with self.assertRaises(EventNotFound):
            self.service.view_event_details(999)

    def test_invalid_search_inputs(self):
        for args in [(None,), (" ",), ("x"*65536,), ("park", "2030-02-29"),
                     ("park", "20300601"), ("park", None, "x"*256)]:
            with self.assertRaises(InvalidEventData):
                self.service.search_events(*args)

    def test_dictionary_rows_and_public_projection(self):
        self.db.row_factory = lambda cur, row: dict(zip(
            [column[0] for column in cur.description], (*row[:3], date.fromisoformat(row[3]), *row[4:])))
        result = self.service.view_event_details(1)
        self.assertEqual(result["available_capacity"], 1)
        self.assertNotIn("organizer_user_id", result)
        self.assertNotIn("occupied_count", result)

    def test_failure_closes_cursor_and_rolls_back(self):
        db = Mock()
        cursor = db.cursor.return_value
        cursor.fetchall.side_effect = RuntimeError("private")
        with self.assertRaises(EventDatabaseError) as caught:
            EventExplorationService(db).browse_events()
        self.assertNotIn("private", str(caught.exception))
        cursor.close.assert_called_once()
        db.rollback.assert_called_once()
        db.commit.assert_not_called()


class ExplorationControllerTests(unittest.TestCase):
    def test_lists_and_detail_delegate_without_login(self):
        service = Mock()
        login, applications = Mock(), Mock()
        controller = EventExplorationController(service, login, applications)
        service.browse_events.return_value = []
        service.search_events.return_value = [{"event_id": 1}]
        service.view_event_details.return_value = {"event_id": 1}
        self.assertEqual(controller.browse_events(), {"events": []})
        self.assertEqual(controller.search_events("park", "2030-06-02", "Amman"),
                         {"events": [{"event_id": 1}]})
        service.search_events.assert_called_once_with("park", "2030-06-02", "Amman")
        self.assertEqual(controller.view_event_details(1), {"event_id": 1})
        service.view_event_details.assert_called_once_with(1)
        self.assertEqual(login.mock_calls, [])
        self.assertEqual(applications.mock_calls, [])


class ExplorationRouteTests(ExplorationFixture):
    def request(self, path, db=None):
        route, _, query = path.partition("?")
        start = Mock()
        app = create_app_from_connection(db or self.db)
        body = b"".join(app({"REQUEST_METHOD": "GET", "PATH_INFO": "/api/events" + route,
                            "QUERY_STRING": query}, start))
        return int(start.call_args.args[0][:3]), json.loads(body)

    def test_public_browse_and_search(self):
        status, body = self.request("?location=East+Amman")
        self.assertEqual(status, 200)
        self.assertEqual(body["events"][0]["event_id"], 5)
        status, body = self.request("/search?q=park%20project&date=2030-06-01&location=Irbid")
        self.assertEqual(status, 200)
        self.assertEqual(body["events"][0]["event_id"], 2)
        self.assertEqual(self.request("/search?q=missing"), (200, {"events": []}))

    def test_public_details_and_missing(self):
        self.assertEqual(self.request("/1"), (200, {
            "event_id": 1, "title": "Park cleanup", "description": "Bring gloves",
            "event_date": "2030-06-02", "location": "Amman", "required_capacity": 3,
            "available_capacity": 1, "status": "Open"}))
        self.assertEqual(self.request("/99"), (404, {"error": "event not found"}))

    def test_malformed_ids_and_queries(self):
        for path in ("/0", "/-1", "/abc", "/18446744073709551616", "/search", "/search?q=",
                     "/search?q=park&q=tree", "/search?q=%ZZ", "?date=bad", "?location=+",
                     "?unknown=1", "/1?q=a", "/search?q=%FF"):
            with self.subTest(path=path):
                self.assertEqual(self.request(path)[0], 400)

    def test_database_errors_are_safe(self):
        db = Mock()
        db.cursor.side_effect = ValueError("private SQL")
        for path in ("", "/search?q=park", "/1"):
            self.assertEqual(self.request(path, db), (500, {"error": "events could not be retrieved"}))
