"""HTTP-level WSGI tests for backend API routes."""

import io
import json
import unittest

from datetime import date, datetime
from unittest.mock import Mock

from app import create_app, create_app_from_connection
from rbac import AuthorizationError
from user_management_service import AccountInUse, EmailAlreadyInUse, UnauthorizedUserManagement


class FakeAuth:
    def register(self, name, email, password):
        if not name or not email or not password:
            raise ValueError("registration fields are required")
        return {"user_id": 3, "full_name": name, "email": email, "role": {"role_name": "Volunteer"}}

    def login(self, email, password):
        if not email or not password:
            raise ValueError("login fields are required")
        if password != "secret":
            from login_service import InvalidCredentials
            raise InvalidCredentials("email or password is incorrect")
        return {"user": {"user_id": 3, "full_name": "A", "role": {"role_name": "Volunteer"}}, "access_token": "user-token", "expires_at": "2030-01-01T00:00:00"}

    def logout(self, token):
        if token != "admin-token":
            raise AuthorizationError("authentication is required")


class FakeAdmin:
    def view_users(self, token, **page):
        self.page = page
        if not token:
            raise AuthorizationError("authentication is required")
        if token != "admin-token":
            raise UnauthorizedUserManagement("administrator access is required")
        return [{"user_id": 3, "full_name": "A", "email": "a@example.com", "role": {"role_name": "Volunteer"}}]

    def update_user(self, token, user_id, changes):
        self.view_users(token)
        if changes.get("email") == "taken@example.com":
            raise EmailAlreadyInUse("email address is already in use")
        return {"user_id": user_id, **changes}

    def delete_user(self, token, user_id):
        self.view_users(token)
        if user_id == 4:
            raise AccountInUse("account has event or participation records and cannot be deleted")

    def assign_role(self, token, user_id, role):
        if not token:
            raise AuthorizationError("authentication is required")
        if token != "admin-token":
            raise UnauthorizedUserManagement("administrator access is required")
        if not isinstance(user_id, int) or not role:
            raise ValueError("user_id and role are required")
        return {"user_id": user_id, "role": {"role_name": role}}


class ApplicationStatusRouteTests(unittest.TestCase):
    def request(self, token="valid", role="Volunteer", rows=(), query="", body=b"", failure=None):
        db, login, statuses = Mock(), Mock(), Mock()
        db.cursor.side_effect = [login, statuses]
        login.fetchone.return_value = None if token == "invalid" else (
            8, "Sam", "sam@example.invalid", "fixture", 3, None, None, role)
        statuses.fetchall.return_value = rows
        statuses.execute.side_effect = failure
        environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/api/me/applications",
                   "QUERY_STRING": query, "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body)}
        if token:
            environ["HTTP_AUTHORIZATION"] = "Bearer " + token
        start = Mock()
        response = b"".join(create_app_from_connection(db)(environ, start))
        return int(start.call_args.args[0][:3]), json.loads(response)

    def test_application_and_event_fields_only(self):
        row = dict(application_id=31, event_id=7, title="Cleanup", event_date=date(2027, 1, 1),
                   status="Pending", submitted_at=datetime(2026, 12, 18, 14, 30), email="private")
        expected = dict(application_id=31, event_id=7, title="Cleanup", event_date="2027-01-01",
                        status="Pending", submitted_at="2026-12-18T14:30:00")
        self.assertEqual(self.request(rows=[row]), (200, {"applications": [expected]}))

    def test_empty_collection(self):
        self.assertEqual(self.request(), (200, {"applications": []}))

    def test_identity_overrides_rejected(self):
        for query in ("volunteer_user_id=9", "volunteer_id=9", "user_id=9"):
            self.assertEqual(self.request(query=query)[0], 400)
        self.assertEqual(self.request(body=b'{"volunteer_user_id":9}')[0], 400)

    def test_requires_authenticated_volunteer(self):
        for token in (None, "invalid"):
            self.assertEqual(self.request(token=token)[0], 401)
        for role in ("Administrator", "Event Organizer"):
            self.assertEqual(self.request(role=role)[0], 403)

    def test_safe_database_error(self):
        self.assertEqual(self.request(failure=RuntimeError("private SQL")),
                         (500, {"error": "application statuses could not be retrieved"}))


class ApplicationListingRouteTests(unittest.TestCase):
    def request(self, event_id="7", token="valid", role="Event Organizer",
                event=(4,), rows=(), query="", failure=None, body=b""):
        db, login, listing = Mock(), Mock(), Mock()
        db.cursor.side_effect = [login, listing]
        login.fetchone.return_value = None if token == "invalid" else (
            4, "Organizer", "owner@example.invalid", "fixture", 2, None, None, role)
        listing.fetchone.return_value = event
        listing.fetchall.return_value = rows
        listing.execute.side_effect = failure
        environ = {"REQUEST_METHOD": "GET", "PATH_INFO": f"/api/events/{event_id}/applications",
                   "QUERY_STRING": query, "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body)}
        if token:
            environ["HTTP_AUTHORIZATION"] = "Bearer " + token
        start = Mock()
        body = b"".join(create_app_from_connection(db)(environ, start))
        return int(start.call_args.args[0][:3]), json.loads(body)

    def test_owned_event_returns_only_application_fields_and_name(self):
        row = dict(application_id=31, volunteer_user_id=8, event_id=7, status="Approved",
                   submitted_at=datetime(2026, 12, 18, 14, 30), full_name="Sam",
                   email="private@example.invalid", password_hash="private", token_hash="private")
        self.assertEqual(self.request(event={"organizer_user_id": 4}, rows=[row]),
                         (200, {"applications": [{"application_id": 31, "volunteer_user_id": 8,
                            "event_id": 7, "status": "Approved", "full_name": "Sam",
                            "submitted_at": "2026-12-18T14:30:00"}]}))

    def test_empty_owned_event(self):
        self.assertEqual(self.request(), (200, {"applications": []}))

    def test_session_role_and_ownership(self):
        for token in (None, "invalid"):
            self.assertEqual(self.request(token=token)[0], 401)
        for role in ("Volunteer", "Administrator"):
            self.assertEqual(self.request(role=role)[0], 403)
        self.assertEqual(self.request(event=(5,))[0], 403)
        self.assertEqual(self.request(event=None)[0], 404)

    def test_rejects_nonempty_listing_body(self):
        for body in (b'{}', b'{"organizer_user_id":9}'):
            with self.subTest(body=body):
                self.assertEqual(self.request(body=body)[0], 400)

    def test_invalid_id_and_organizer_override(self):
        for value in ("", "abc", "-1", "0", str(2**64), "1" * 21):
            with self.subTest(value=value):
                self.assertEqual(self.request(event_id=value)[0], 400)
        self.assertEqual(self.request(query="organizer_user_id=5")[0], 400)

    def test_database_details_are_hidden(self):
        self.assertEqual(self.request(failure=RuntimeError("private SQL")),
                         (500, {"error": "applications could not be retrieved"}))


class ApiRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(FakeAuth(), FakeAdmin())

    def request(self, method, path, body=None, token=None):
        raw = json.dumps(body).encode() if body is not None else b""
        environ = {"REQUEST_METHOD": method, "PATH_INFO": path.partition("?")[0], "QUERY_STRING": path.partition("?")[2], "CONTENT_LENGTH": str(len(raw)),
                   "wsgi.input": io.BytesIO(raw), "CONTENT_TYPE": "application/json"}
        if token:
            environ["HTTP_AUTHORIZATION"] = f"Bearer {token}"
        state = {}
        result = b"".join(self.app(environ, lambda status, headers: state.update(status=status, headers=headers)))
        state["body"] = result
        return state

    def test_root_serves_demo_page(self):
        result = self.request("GET", "/")
        self.assertTrue(result["status"].startswith("200"))
        self.assertIn(b"Volunteer Management System", result["body"])

    def test_register_login_logout_and_role_assignment_success(self):
        registered = self.request("POST", "/api/auth/register", {"name": "A", "email": "a@example.com", "password": "secret"})
        self.assertTrue(registered["status"].startswith("201"))
        logged_in = self.request("POST", "/api/auth/login", {"email": "a@example.com", "password": "secret"})
        self.assertTrue(logged_in["status"].startswith("200"))
        self.assertNotIn(b"password_hash", logged_in["body"])
        self.assertTrue(self.request("POST", "/api/auth/logout", {}, "admin-token")["status"].startswith("200"))
        self.assertTrue(self.request("PATCH", "/api/admin/users/3/role", {"role": "ADMINISTRATOR"}, "admin-token")["status"].startswith("200"))
        self.assertTrue(self.request("POST", "/api/admin/users/role", {"user_id": 3, "role": "VOLUNTEER"}, "admin-token")["status"].startswith("200"))

    def test_admin_list_authorization_and_success(self):
        self.assertTrue(self.request("GET", "/api/admin/users")["status"].startswith("401"))
        self.assertTrue(self.request("GET", "/api/admin/users", token="user-token")["status"].startswith("403"))
        result = self.request("GET", "/api/admin/users", token="admin-token")
        self.assertTrue(result["status"].startswith("200"))
        self.assertIn(b"Volunteer", result["body"])

    def test_admin_list_accepts_paging(self):
        self.assertTrue(self.request("GET", "/api/admin/users?limit=100&offset=200", token="admin-token")["status"].startswith("200"))
        for query in ("limit=x", "offset=-1", "page=2"):
            with self.subTest(query=query):
                self.assertTrue(self.request("GET", "/api/admin/users?" + query, token="admin-token")["status"].startswith("400"))

    def test_admin_updates_and_deletes_accounts(self):
        path = "/api/admin/users/3"
        for method in ("PATCH", "DELETE"):
            self.assertTrue(self.request(method, path, {})["status"].startswith("401"))
            self.assertTrue(self.request(method, path, {}, "user-token")["status"].startswith("403"))
        self.assertTrue(self.request("PATCH", path, {"full_name": "B"}, "admin-token")["status"].startswith("200"))
        self.assertTrue(self.request("PATCH", path, {"email": "taken@example.com"}, "admin-token")["status"].startswith("409"))
        self.assertTrue(self.request("DELETE", path, token="admin-token")["status"].startswith("200"))
        self.assertTrue(self.request("DELETE", "/api/admin/users/4", token="admin-token")["status"].startswith("409"))

    def test_validation_and_authentication_errors(self):
        self.assertTrue(self.request("POST", "/api/auth/register", {})["status"].startswith("400"))
        self.assertTrue(self.request("POST", "/api/auth/login", {})["status"].startswith("400"))
        self.assertTrue(self.request("POST", "/api/auth/login", {"email": "a@example.com", "password": "bad"})["status"].startswith("401"))
        self.assertTrue(self.request("POST", "/api/auth/logout", {})["status"].startswith("401"))
        self.assertTrue(self.request("PATCH", "/api/admin/users/3/role", {"role": "VOLUNTEER"})["status"].startswith("401"))
        self.assertTrue(self.request("PATCH", "/api/admin/users/3/role", {"role": "VOLUNTEER"}, "user-token")["status"].startswith("403"))

    def test_malformed_json_and_unknown_route(self):
        environ = {"REQUEST_METHOD": "POST", "PATH_INFO": "/api/auth/login", "CONTENT_LENGTH": "1", "wsgi.input": io.BytesIO(b"{" )}
        state = {}
        b"".join(self.app(environ, lambda status, headers: state.update(status=status)))
        self.assertTrue(state["status"].startswith("400"))
        self.assertTrue(self.request("GET", "/not-found")["status"].startswith("404"))


class AnalyticsRouteTests(unittest.TestCase):
    def setUp(self):
        self.analytics = Mock()
        self.analytics.view_event_participation_statistics.return_value = {"event_id": 7}
        self.analytics.view_platform_statistics.return_value = {"total_events": 4}
        self.app = create_app(FakeAuth(), FakeAdmin(), analytics_controller=self.analytics)

    def request(self, path, token="test-token", body=b""):
        route, _, query = path.partition("?")
        env = {"REQUEST_METHOD": "GET", "PATH_INFO": route, "QUERY_STRING": query,
               "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body)}
        if token:
            env["HTTP_AUTHORIZATION"] = "Bearer " + token
        state = {}
        result = b"".join(self.app(env, lambda status, headers: state.update(status=status)))
        return int(state["status"][:3]), json.loads(result)

    def test_event_and_platform_routes(self):
        self.assertEqual(self.request("/api/organizer/events/7/statistics"), (200, {"event_id": 7}))
        self.analytics.view_event_participation_statistics.assert_called_with("test-token", 7)
        self.assertEqual(self.request("/api/admin/statistics?start_date=2026-01-01&end_date=2026-12-31"),
                         (200, {"total_events": 4}))
        self.analytics.view_platform_statistics.assert_called_with("test-token", "2026-01-01", "2026-12-31")

    def test_bad_paths_query_and_body(self):
        for path in ("/api/organizer/events/0/statistics", "/api/organizer/events/no/statistics",
                     "/api/organizer/events/7/statistics?unexpected=1",
                     "/api/admin/statistics?unexpected=1",
                     "/api/admin/statistics?start_date=2026-01-01&start_date=2026-02-01"):
            with self.subTest(path=path):
                self.assertEqual(self.request(path)[0], 400)
        self.assertEqual(self.request("/api/admin/statistics", body=b"{}")[0], 400)


if __name__ == "__main__":
    unittest.main()
