"""Offline FR-10, FR-11 and FR-13 tests. No MySQL connection is opened."""

import io
import json
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier, Lock
from unittest.mock import Mock, patch

from app import create_app_from_connection
from application_service import ApplicationService
from controllers import EventExplorationController
from event_service import EventConflict, EventDatabaseError, EventNotFound, InvalidEventData
from models import Role, User
from rbac import AuthorizationError


STAMP = datetime(2026, 12, 18, 14, 30)
SAVED = (31, 8, 7, "Pending", STAMP)
RESULT = dict(application_id=31, volunteer_user_id=8, event_id=7, status="Pending", submitted_at=STAMP)


def user(user_id=8, role="Volunteer"):
    return User(user_id, "Test", "test@example.invalid", "fixture", Role(3, role))


def connection(rows):
    db = Mock()
    cursor = db.cursor.return_value
    cursor.fetchone.side_effect = rows
    cursor.rowcount = 1
    cursor.lastrowid = 31
    return db


class ApplicationStatusTests(unittest.TestCase):
    def test_statuses_are_isolated_and_newest_first(self):
        db = sqlite3.connect(":memory:", detect_types=sqlite3.PARSE_DECLTYPES)
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE events (event_id INTEGER, title TEXT, event_date TEXT);
            CREATE TABLE event_applications (application_id INTEGER, volunteer_user_id INTEGER,
                event_id INTEGER, status TEXT, submitted_at TIMESTAMP);
            INSERT INTO events VALUES (7, 'Cleanup', '2027-01-01'), (8, 'Fair', '2027-02-01'),
                (9, 'Market', '2027-03-01');
            INSERT INTO event_applications VALUES
                (31, 8, 7, 'Pending', '2026-12-18 14:30:00'),
                (32, 8, 8, 'Approved', '2026-12-18 14:30:00'),
                (33, 8, 9, 'Rejected', '2026-12-17 12:00:00'),
                (34, 9, 7, 'Approved', '2026-12-19 10:00:00');
        """)
        service = ApplicationService(db)
        with patch.dict(sqlite3.converters, TIMESTAMP=lambda raw: datetime.fromisoformat(raw.decode())):
            mine = service.view_application_statuses(user(8))
            other = service.view_application_statuses(user(9))
        self.assertEqual([(r["application_id"], r["title"], r["status"]) for r in mine],
                         [(32, "Fair", "Approved"), (31, "Cleanup", "Pending"), (33, "Market", "Rejected")])
        self.assertEqual([r["application_id"] for r in other], [34])

    def test_requires_persisted_volunteer_before_query(self):
        db = Mock()
        for actor in (None, user(None), user(role="Administrator"), user(role="Event Organizer")):
            with self.assertRaises(AuthorizationError):
                ApplicationService(db).view_application_statuses(actor)
        db.cursor.assert_not_called()

    def test_status_query_failure_closes_cursor_and_rolls_back(self):
        db = Mock()
        db.cursor.return_value.fetchall.side_effect = RuntimeError("private SQL")
        with self.assertRaises(EventDatabaseError):
            ApplicationService(db).view_application_statuses(user())
        db.rollback.assert_called_once()
        db.cursor.return_value.close.assert_called_once()


class ApplicationListingTests(unittest.TestCase):
    def test_owned_event_filters_and_orders_all_statuses(self):
        db = sqlite3.connect(":memory:", detect_types=sqlite3.PARSE_DECLTYPES)
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE events (event_id INTEGER, organizer_user_id INTEGER);
            CREATE TABLE users (user_id INTEGER, full_name TEXT);
            CREATE TABLE event_applications (application_id INTEGER, volunteer_user_id INTEGER,
                event_id INTEGER, status TEXT, submitted_at TIMESTAMP);
            INSERT INTO events VALUES (7, 4), (9, 4), (10, 5);
            INSERT INTO users VALUES (8, 'Sam'), (9, 'Ali'), (10, 'Jo');
            INSERT INTO event_applications VALUES
                (32, 9, 7, 'Approved', '2026-12-18 14:30:00'),
                (31, 8, 7, 'Pending', '2026-12-18 14:30:00'),
                (33, 10, 7, 'Rejected', '2026-12-17 14:30:00'),
                (34, 8, 9, 'Pending', '2026-12-18 14:30:00'),
                (35, 8, 10, 'Pending', '2026-12-18 14:30:00');
        """)
        # Match the MySQL driver's datetime values without SQLite's deprecated converter.
        with patch.dict(sqlite3.converters, TIMESTAMP=lambda raw: datetime.fromisoformat(raw.decode())):
            results = ApplicationService(db).view_event_applications(user(4, "Event Organizer"), 7)
        self.assertEqual([(r["application_id"], r["status"], r["full_name"]) for r in results],
                         [(33, "Rejected", "Jo"), (31, "Pending", "Sam"), (32, "Approved", "Ali")])
        self.assertEqual(results[1], dict(RESULT, full_name="Sam"))

    def test_invalid_actor_or_id_does_not_query_database(self):
        db = Mock()
        service = ApplicationService(db)
        for actor in (None, user(), user(None, "Event Organizer"), user(role="Administrator")):
            with self.assertRaises(AuthorizationError):
                service.view_event_applications(actor, 7)
        for value in (None, 0, -1, True, "7", 7.5, 2**64):
            with self.assertRaises(InvalidEventData):
                service.view_event_applications(user(4, "Event Organizer"), value)
        db.cursor.assert_not_called()

    def test_missing_and_foreign_events_stop_before_listing(self):
        for event, error in [(None, EventNotFound), ((5,), AuthorizationError)]:
            db = connection([event])
            with self.assertRaises(error):
                ApplicationService(db).view_event_applications(user(4, "Event Organizer"), 7)
            db.cursor.return_value.execute.assert_called_once()
            db.cursor.return_value.close.assert_called_once()

    def test_listing_failure_rolls_back_and_closes_cursor(self):
        db = connection([(4,)])
        db.cursor.return_value.fetchall.side_effect = RuntimeError("private")
        with self.assertRaisesRegex(EventDatabaseError, "applications could not be retrieved"):
            ApplicationService(db).view_event_applications(user(4, "Event Organizer"), 7)
        db.rollback.assert_called_once()
        db.cursor.return_value.close.assert_called_once()


class ApplicationServiceTests(unittest.TestCase):
    def setUp(self):
        self.db = connection([("Open", 3), (2, 0), SAVED])
        self.cursor = self.db.cursor.return_value
        self.service = ApplicationService(self.db)

    def test_last_place_and_transaction_order(self):
        self.assertEqual(self.service.apply_for_event(user(), 7), RESULT)
        lock, count, insert, read = self.cursor.execute.call_args_list
        self.assertIn("FROM events WHERE event_id = ? FOR UPDATE", lock.args[0])
        self.assertEqual(lock.args[1], (7,))
        self.assertIn("status = 'Pending' FOR UPDATE", count.args[0])
        self.assertEqual(count.args[1], (8, 7))
        self.assertIn("INSERT INTO event_applications", insert.args[0])
        self.assertNotIn("submitted_at", insert.args[0])
        self.assertEqual(insert.args[1], (8, 7))
        self.assertIn("submitted_at", read.args[0])
        self.assertEqual(read.args[1], (31,))
        self.assertEqual([call[0] for call in self.db.mock_calls][-3:],
                         ["cursor().fetchone", "commit", "cursor().close"])
        self.db.rollback.assert_not_called()

    def test_dictionary_records(self):
        self.cursor.fetchone.side_effect = [
            {"status": "Open", "required_capacity": 2},
            {"consumed_capacity": 0, "already_applied": 0}, RESULT]
        self.assertEqual(self.service.apply_for_event(user(), 7), RESULT)

    def test_role_and_persisted_identity_required(self):
        for actor in (None, user(None), user(role="Administrator"), user(role="Event Organizer")):
            with self.assertRaises(AuthorizationError):
                self.service.apply_for_event(actor, 7)
        self.db.cursor.assert_not_called()

    def test_invalid_event_id(self):
        for value in (None, 0, -1, True, "7", 7.5, 2**64):
            with self.subTest(value=value), self.assertRaises(InvalidEventData):
                self.service.apply_for_event(user(), value)
        self.db.cursor.assert_not_called()

    def test_missing_cancelled_duplicate_and_full_prevent_inserts(self):
        for rows, error, message in [
            ([None], EventNotFound, "not found"),
            ([("Cancelled", 3)], EventConflict, "not open"),
            ([("Open", 3), (1, 1)], EventConflict, "already applied"),
            ([("Open", 3), (3, 0)], EventConflict, "full"),
            ([("Open", 3), (4, 0)], EventConflict, "full"),
        ]:
            with self.subTest(rows=rows):
                db = connection(rows)
                with self.assertRaisesRegex(error, message):
                    ApplicationService(db).apply_for_event(user(), 7)
                self.assertEqual(db.cursor.return_value.execute.call_count, len(rows))
                db.rollback.assert_called_once()
                db.commit.assert_not_called()
                db.cursor.return_value.close.assert_called_once()

    def test_unique_key_conflict_after_precheck(self):
        duplicate = Exception("private database detail")
        duplicate.errno = 1062
        self.cursor.execute.side_effect = [None, None, duplicate]
        with self.assertRaisesRegex(EventConflict, "already applied"):
            self.service.apply_for_event(user(), 7)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.cursor.close.assert_called_once()

    def test_other_insert_failure_is_not_a_duplicate(self):
        self.cursor.execute.side_effect = [None, None, Exception(1452, "private")]
        with self.assertRaises(EventDatabaseError):
            self.service.apply_for_event(user(), 7)
        self.db.rollback.assert_called_once()
        self.cursor.close.assert_called_once()

    def test_invalid_generated_values_or_wrong_owner_roll_back(self):
        for row in (None, (*SAVED[:4], None), (31, 9, 7, "Pending", STAMP)):
            db = connection([("Open", 3), (1, 0), row])
            with self.assertRaises(EventDatabaseError):
                ApplicationService(db).apply_for_event(user(), 7)
            db.commit.assert_not_called()
            db.rollback.assert_called_once()
            db.cursor.return_value.close.assert_called_once()

    def test_missing_insert_id_or_zero_rows(self):
        for count, generated in ((0, 31), (1, None)):
            db = connection([("Open", 3), (0, 0)])
            db.cursor.return_value.rowcount = count
            db.cursor.return_value.lastrowid = generated
            with self.assertRaises(EventDatabaseError):
                ApplicationService(db).apply_for_event(user(), 7)
            db.commit.assert_not_called()
            db.rollback.assert_called_once()

    def test_cleanup_errors_do_not_leak_commit_failure(self):
        self.db.commit.side_effect = RuntimeError("private")
        self.db.rollback.side_effect = RuntimeError("private")
        self.cursor.close.side_effect = RuntimeError("private")
        with self.assertRaises(EventDatabaseError) as caught:
            self.service.apply_for_event(user(), 7)
        self.assertNotIn("private", str(caught.exception))
        self.db.rollback.assert_called_once()
        self.cursor.close.assert_called_once()

    def test_simulated_contention_for_one_place(self):
        # Python simulates the event row lock; this does not test InnoDB.
        start, lock, committed = Barrier(2), Lock(), []

        def apply(volunteer):
            db = connection([])
            cursor = db.cursor.return_value
            cursor.fetchone.side_effect = None

            def execute(sql, params):
                if "FROM events " in sql:
                    start.wait(timeout=5)
                    self.assertIn("FOR UPDATE", sql)
                    self.assertTrue(lock.acquire(timeout=5))
                    cursor.fetchone.return_value = ("Open", 1)
                elif "COUNT(*)" in sql:
                    cursor.fetchone.return_value = (len(committed), 0)
                elif "INSERT INTO" in sql:
                    self.assertEqual(params, (volunteer, 7))
                else:
                    cursor.fetchone.return_value = (31, volunteer, 7, "Pending", STAMP)

            def commit():
                committed.append(volunteer)
                lock.release()

            cursor.execute.side_effect = execute
            db.commit.side_effect = commit
            db.rollback.side_effect = lock.release
            try:
                return ApplicationService(db).apply_for_event(user(volunteer), 7)["status"]
            except EventConflict as error:
                return str(error)

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(apply, [8, 9]))
        self.assertCountEqual(outcomes, ["Pending", "event is full"])
        self.assertEqual(len(committed), 1)


class ExplorationSubmissionTests(unittest.TestCase):
    def setUp(self):
        self.login, self.service = Mock(), Mock()
        self.controller = EventExplorationController(Mock(), self.login, self.service)

    def test_actor_comes_from_session(self):
        actor = user()
        self.login.authenticate_token.return_value = actor
        self.service.apply_for_event.return_value = RESULT
        self.assertEqual(self.controller.apply_for_event("token", 7, {}), RESULT)
        self.login.authenticate_token.assert_called_once_with("token")
        self.service.apply_for_event.assert_called_once_with(actor, 7)

    def test_unauthenticated_and_wrong_roles_never_reach_service(self):
        for token, actor in [(None, None), ("expired", None), ("admin", user(role="Administrator")),
                             ("organizer", user(role="Event Organizer"))]:
            self.login.authenticate_token.return_value = actor
            with self.assertRaises(AuthorizationError):
                self.controller.apply_for_event(token, 7, {})
        self.service.apply_for_event.assert_not_called()

    def test_client_fields_are_rejected(self):
        self.login.authenticate_token.return_value = user()
        for field in ("volunteer_user_id", "event_id", "status", "submitted_at"):
            with self.assertRaises(ValueError):
                self.controller.apply_for_event("token", 7, {field: 1})
        self.service.apply_for_event.assert_not_called()


class ApplicationRouteTests(unittest.TestCase):
    def request(self, event_id="7", token="token", role="Volunteer", raw=b"", query="",
                event=("Open", 3), counts=(1, 0), failure=None, method="POST"):
        db = connection([event, counts, SAVED])
        login, cursor = Mock(), db.cursor.return_value
        login.fetchone.return_value = (8, "Test", "test@example.invalid", "fixture", 3, None, None, role)
        if token == "invalid":
            login.fetchone.return_value = None
        db.cursor.side_effect = [login, cursor]
        cursor.execute.side_effect = failure
        environ = {"REQUEST_METHOD": method, "PATH_INFO": f"/api/events/{event_id}/applications",
                   "QUERY_STRING": query, "CONTENT_LENGTH": str(len(raw)), "wsgi.input": io.BytesIO(raw)}
        if token:
            environ["HTTP_AUTHORIZATION"] = "Bearer " + token
        start = Mock()
        body = b"".join(create_app_from_connection(db)(environ, start))
        return int(start.call_args.args[0][:3]), json.loads(body)

    def test_created_json_and_database_timestamp(self):
        for raw in (b"", b"{}"):
            self.assertEqual(self.request(raw=raw), (201, dict(RESULT, submitted_at=STAMP.isoformat())))

    def test_bad_requests_and_ids(self):
        for event_id in ("", "abc", "-1", "0", "18446744073709551616", "1"*21):
            self.assertEqual(self.request(event_id=event_id)[0], 400)
        for raw in (b'{"volunteer_user_id":9}', b'{"status":"Pending"}', b'[]', b'{'):
            self.assertEqual(self.request(raw=raw)[0], 400)
        self.assertEqual(self.request(query="volunteer_user_id=9")[0], 400)

    def test_authentication_and_role_errors(self):
        for token in (None, "invalid"):
            self.assertEqual(self.request(token=token)[0], 401)
        for role in ("Event Organizer", "Administrator"):
            self.assertEqual(self.request(role=role)[0], 403)

    def test_missing_and_conflicts(self):
        self.assertEqual(self.request(event=None)[0], 404)
        self.assertEqual(self.request(event=("Cancelled", 3))[0], 409)
        self.assertEqual(self.request(counts=(3, 0))[0], 409)
        self.assertEqual(self.request(counts=(1, 1))[0], 409)
        self.assertEqual(self.request(failure=[None, None, Exception(1062, "private")]),
                         (409, {"error": "you have already applied for this event"}))

    def test_safe_database_failure(self):
        self.assertEqual(self.request(failure=ValueError("private SQL")),
                         (500, {"error": "application could not be submitted"}))

    def test_volunteers_cannot_list_applications(self):
        self.assertEqual(self.request(method="GET")[0], 403)
