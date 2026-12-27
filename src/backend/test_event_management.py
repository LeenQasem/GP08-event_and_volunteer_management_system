"""Organizer service, controller and WSGI tests with mock DB-API cursors."""

import io
import json
import unittest
from datetime import date
from unittest.mock import Mock

from app import create_app_from_connection
from controllers import EventController
from event_service import EventConflict, EventDatabaseError, EventNotFound, EventService, InvalidEventData
from models import Role, User
from rbac import AuthorizationError


DETAILS = dict(title="Park cleanup", description="Collect litter", location="Amman",
               event_date="2030-06-01", required_capacity=5)
ROW = (7, "Park cleanup", "Collect litter", date(2030, 6, 1), "Amman", 5, "Open", 3)


def actor(role="Event Organizer", user_id=3):
    return User(user_id, "Test", "test@example.invalid", "fixture", Role(2, role))


class EventServiceTests(unittest.TestCase):
    def setUp(self):
        self.db = Mock()
        self.cursor = self.db.cursor.return_value
        self.cursor.fetchone.return_value = ROW
        self.cursor.lastrowid = 7
        self.service = EventService(self.db)

    def test_create_binds_normalized_fields_and_authenticated_owner(self):
        title = "Organizer's ? event"
        result = self.service.create_event(actor(), dict(DETAILS, title=" " + title))
        sql, params = self.cursor.execute.call_args.args
        self.assertNotIn(title, sql)
        self.assertEqual(params, (title, ROW[2], ROW[3], ROW[4], 5, 3))
        self.assertEqual(result["event_id"], 7)
        self.assertEqual(result["status"], "Open")
        self.db.commit.assert_called_once()
        self.cursor.close.assert_called_once()

    def test_lists_all_owned_events_in_date_order(self):
        cancelled = (*ROW[:6], "Cancelled", 3, 1)
        opened = (*ROW[:6], "Open", 3, 0)
        self.cursor.fetchall.return_value = [cancelled, opened]
        result = self.service.list_organizer_events(actor())
        sql, params = self.cursor.execute.call_args.args
        self.assertIn("WHERE e.organizer_user_id = ?", sql)
        self.assertIn("ORDER BY e.event_date, e.event_id", sql)
        self.assertEqual(params, (3,))
        self.assertEqual([item["status"] for item in result], ["Cancelled", "Open"])
        self.assertEqual(result[0]["available_capacity"], 0)
        self.assertEqual(result[1]["available_capacity"], 5)
        self.db.commit.assert_called_once()

    def test_invalid_creation_never_writes(self):
        for patch in ({"title": " "}, {"event_date": "2029-02-29"}, {"event_date": "20300601"},
                      {"required_capacity": True}, {"required_capacity": 0}, {"location": None},
                      {"description": ""}, {"organizer_user_id": 10}, {"status": "Open"}):
            with self.subTest(patch=patch), self.assertRaises(InvalidEventData):
                self.service.create_event(actor(), dict(DETAILS, **patch))
        self.cursor.execute.assert_not_called()
        self.db.commit.assert_not_called()

    def test_direct_service_role_check(self):
        for user in (None, actor("Administrator"), actor("Volunteer"), actor(user_id=None)):
            with self.assertRaises(AuthorizationError):
                self.service.create_event(user, DETAILS)
        self.db.cursor.assert_not_called()

    def test_reduce_to_reserved_count_locks_in_order(self):
        self.cursor.fetchone.side_effect = [ROW, (3,)]
        result = self.service.edit_event(actor(), 7, {"required_capacity": 3})
        lock, count, update = self.cursor.execute.call_args_list
        self.assertIn("FOR UPDATE", lock.args[0])
        self.assertIn("Pending", count.args[0])
        self.assertIn("FOR UPDATE", count.args[0])
        self.assertEqual(count.args[1], (7,))
        self.assertEqual(update.args[1], (*ROW[1:5], 3, 7, 3))
        self.assertEqual(result["required_capacity"], 3)
        self.db.commit.assert_called_once()

    def test_below_reserved_rolls_back(self):
        self.cursor.fetchone.side_effect = [ROW, (4,)]
        with self.assertRaises(EventConflict):
            self.service.edit_event(actor(), 7, {"required_capacity": 3})
        self.assertEqual(self.cursor.execute.call_count, 2)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.cursor.close.assert_called_once()

    def test_failed_reservation_read_never_updates(self):
        self.cursor.fetchone.side_effect = [ROW, RuntimeError("private")]
        with self.assertRaises(EventDatabaseError):
            self.service.edit_event(actor(), 7, {"required_capacity": 2})
        self.assertEqual(self.cursor.execute.call_count, 2)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.cursor.close.assert_called_once()

    def test_date_patch_preserves_other_fields(self):
        result = self.service.edit_event(actor(), 7, {"event_date": "2030-07-02"})
        self.assertEqual(result, dict(DETAILS, event_date=date(2030, 7, 2), event_id=7,
                                      organizer_user_id=3, status="Open"))
        self.assertEqual(self.cursor.execute.call_count, 2)

    def test_only_owner_can_edit_or_cancel(self):
        with self.assertRaises(AuthorizationError):
            self.service.edit_event(actor(user_id=9), 7, {"title": "Other"})
        with self.assertRaises(AuthorizationError):
            self.service.cancel_event(actor(user_id=9), 7)
        self.assertEqual(self.cursor.execute.call_count, 2)
        self.db.commit.assert_not_called()

    def test_missing_and_invalid_ids(self):
        self.cursor.fetchone.return_value = None
        with self.assertRaises(EventNotFound):
            self.service.cancel_event(actor(), 7)
        for value in (0, -1, True, 2**64):
            with self.assertRaises(InvalidEventData):
                self.service.cancel_event(actor(), value)
        self.db.commit.assert_not_called()

    def test_cancel_only_updates_status(self):
        result = self.service.cancel_event(actor(), 7)
        self.assertEqual(result["status"], "Cancelled")
        lock, update = self.cursor.execute.call_args_list
        self.assertIn("FOR UPDATE", lock.args[0])
        self.assertIn("UPDATE events SET status = 'Cancelled'", update.args[0])
        self.assertEqual(update.args[1], (7, 3))
        self.db.commit.assert_called_once()

    def test_repeat_cancel_and_edit_cancelled(self):
        self.cursor.fetchone.return_value = (*ROW[:6], "Cancelled", 3)
        self.assertEqual(self.service.cancel_event(actor(), 7)["status"], "Cancelled")
        with self.assertRaises(EventConflict):
            self.service.edit_event(actor(), 7, {"title": "Edit"})
        self.assertEqual(self.cursor.execute.call_count, 2)

    def test_commit_failure_and_cleanup_errors_are_safe(self):
        self.db.commit.side_effect = RuntimeError("private")
        self.db.rollback.side_effect = RuntimeError("private")
        self.cursor.close.side_effect = RuntimeError("private")
        with self.assertRaises(EventDatabaseError) as caught:
            self.service.create_event(actor(), DETAILS)
        self.assertNotIn("private", str(caught.exception))
        self.db.rollback.assert_called_once()
        self.cursor.close.assert_called_once()


class EventControllerTests(unittest.TestCase):
    def setUp(self):
        self.login, self.service = Mock(), Mock()
        self.controller = EventController(self.login, self.service)

    def test_resolves_actor_for_each_action(self):
        user = actor()
        self.login.authenticate_token.return_value = user
        self.controller.create_event("token", DETAILS)
        self.controller.edit_event("token", 7, DETAILS)
        self.controller.cancel_event("token", 7, {})
        self.service.create_event.assert_called_once_with(user, DETAILS)
        self.service.edit_event.assert_called_once_with(user, 7, DETAILS)
        self.service.cancel_event.assert_called_once_with(user, 7)
        self.assertEqual(self.login.authenticate_token.call_count, 3)

    def test_lists_events_for_authenticated_organizer(self):
        user = actor()
        self.login.authenticate_token.return_value = user
        self.service.list_organizer_events.return_value = [{"event_id": 7}]
        self.assertEqual(self.controller.view_organizer_events("token"), {"events": [{"event_id": 7}]})
        self.service.list_organizer_events.assert_called_once_with(user)

    def test_missing_expired_or_wrong_role(self):
        for token, user in ((None, None), ("expired", None), ("other", actor("Volunteer"))):
            self.login.authenticate_token.return_value = user
            with self.assertRaises(AuthorizationError):
                self.controller.cancel_event(token, 7, {})
        self.service.cancel_event.assert_not_called()


class EventRouteTests(unittest.TestCase):
    def request(self, method, path, body=None, token="token", role="Event Organizer",
                event=ROW, pending=0, failure=False):
        db, login, cursor = Mock(), Mock(), Mock()
        db.cursor.side_effect = [login, cursor]
        login.fetchone.return_value = (3, "Test", "t@example.invalid", "fixture", 2, None, None, role)
        if token == "expired":
            login.fetchone.return_value = None
        cursor.lastrowid = 7
        cursor.fetchone.side_effect = [event, (pending,)]
        if failure:
            cursor.execute.side_effect = ValueError("private SQL")
        raw = json.dumps(body).encode() if body is not None else b""
        environ = {"REQUEST_METHOD": method, "PATH_INFO": "/api/events" + path,
                   "CONTENT_LENGTH": str(len(raw)), "wsgi.input": io.BytesIO(raw)}
        if token:
            environ["HTTP_AUTHORIZATION"] = "Bearer " + token
        start = Mock()
        response = b"".join(create_app_from_connection(db)(environ, start))
        return int(start.call_args.args[0][:3]), json.loads(response)

    def test_successful_routes(self):
        self.assertEqual(self.request("POST", "", DETAILS),
                         (201, dict(DETAILS, event_id=7, organizer_user_id=3, status="Open")))
        self.assertEqual(self.request("PATCH", "/7", {"location": "Irbid"}),
                         (200, dict(DETAILS, event_id=7, organizer_user_id=3, status="Open", location="Irbid")))
        code, result = self.request("PATCH", "/7/cancel")
        self.assertEqual((code, result["status"]), (200, "Cancelled"))

    def test_all_routes_require_organizer_and_hide_database_errors(self):
        for method, path, body in (("POST", "", DETAILS), ("PATCH", "/7", DETAILS),
                                   ("PATCH", "/7/cancel", {})):
            with self.subTest(path=path):
                self.assertEqual(self.request(method, path, body, token=None)[0], 401)
                self.assertEqual(self.request(method, path, body, token="expired")[0], 401)
                self.assertEqual(self.request(method, path, body, role="Administrator")[0], 403)
                self.assertEqual(self.request(method, path, body, failure=True),
                                 (500, {"error": "event operation could not be completed"}))

    def test_invalid_fields_and_missing_event(self):
        self.assertEqual(self.request("POST", "", {"title": "Incomplete"})[0], 400)
        for body in ({}, {"status": "Open"}, {"organizer_user_id": 3}, {"required_capacity": -1}):
            self.assertEqual(self.request("PATCH", "/7", body)[0], 400)
        self.assertEqual(self.request("PATCH", "/7/cancel", {"event_id": 2})[0], 400)
        self.assertEqual(self.request("PATCH", "/7", DETAILS, event=None)[0], 404)
        self.assertEqual(self.request("GET", "/7/cancel")[0], 404)

    def test_ownership_and_state_conflicts(self):
        self.assertEqual(self.request("PATCH", "/7/cancel", event=(*ROW[:-1], 4))[0], 403)
        self.assertEqual(self.request("PATCH", "/7", DETAILS, event=(*ROW[:6], "Cancelled", 3))[0], 409)
        self.assertEqual(self.request("PATCH", "/7", {"required_capacity": 2}, pending=3)[0], 409)


class OrganizerEventListRouteTests(unittest.TestCase):
    def request(self, token="valid", role="Event Organizer", rows=()):
        db, login, listing = Mock(), Mock(), Mock()
        db.cursor.side_effect = [login, listing]
        login.fetchone.return_value = None if token == "invalid" else (
            3, "Organizer", "owner@example.invalid", "fixture", 2, None, None, role)
        listing.fetchall.return_value = rows
        environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/api/organizer/events",
                   "QUERY_STRING": "", "CONTENT_LENGTH": "0", "wsgi.input": io.BytesIO(b"")}
        if token:
            environ["HTTP_AUTHORIZATION"] = "Bearer " + token
        start = Mock()
        response = b"".join(create_app_from_connection(db)(environ, start))
        return int(start.call_args.args[0][:3]), json.loads(response), listing

    def test_returns_owned_open_and_cancelled_events_in_order(self):
        rows = [
            (7, "First", "Details", date(2030, 6, 1), "Amman", 5, "Cancelled", 3, 1),
            (8, "Second", "Details", date(2030, 6, 2), "Irbid", 4, "Open", 3, 2),
        ]
        code, result, listing = self.request(rows=rows)
        self.assertEqual(code, 200)
        self.assertEqual([item["event_id"] for item in result["events"]], [7, 8])
        self.assertEqual([item["status"] for item in result["events"]], ["Cancelled", "Open"])
        self.assertEqual(listing.execute.call_args.args[1], (3,))
        self.assertIn("WHERE e.organizer_user_id = ?", listing.execute.call_args.args[0])

    def test_requires_authenticated_organizer(self):
        self.assertEqual(self.request(token=None)[0], 401)
        self.assertEqual(self.request(token="invalid")[0], 401)
        self.assertEqual(self.request(role="Volunteer")[0], 403)
        self.assertEqual(self.request(role="Administrator")[0], 403)
