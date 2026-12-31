"""WSGI JSON API. Use run_server.py for local MySQL serving."""

from __future__ import annotations

import json
import logging
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from http import HTTPStatus
from pathlib import Path
from urllib.parse import parse_qsl

try:
    from .event_exploration_service import EventExplorationService
    from .event_service import EventConflict, EventNotFound, EventService
    from .login_service import InvalidCredentials, InvalidLoginData, LoginDatabaseError, LoginError
    from .registration_service import (DefaultRoleMissing, EmailAlreadyRegistered,
        InvalidRegistrationData, RegistrationDatabaseError, RegistrationError)
    from .rbac import AuthorizationError
    from .user_management_service import (AccountInUse, EmailAlreadyInUse, InvalidUserManagementData, UnauthorizedUserManagement,
        UserManagementDatabaseError, UserManagementError, UserNotFound)
except ImportError:  # pragma: no cover
    from event_exploration_service import EventExplorationService
    from event_service import EventConflict, EventNotFound, EventService
    from login_service import InvalidCredentials, InvalidLoginData, LoginDatabaseError, LoginError
    from registration_service import (DefaultRoleMissing, EmailAlreadyRegistered,
        InvalidRegistrationData, RegistrationDatabaseError, RegistrationError)
    from rbac import AuthorizationError
    from user_management_service import (AccountInUse, EmailAlreadyInUse, InvalidUserManagementData, UnauthorizedUserManagement,
        UserManagementDatabaseError, UserManagementError, UserNotFound)


STATIC_ASSETS = {
    "/events.html": ("events.html", "text/html; charset=utf-8"),
    "/events.css": ("events.css", "text/css; charset=utf-8"),
    "/events.js": ("events.js", "text/javascript; charset=utf-8"),
}


def _json_default(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"unsupported JSON value: {type(value).__name__}")


def _event_params(environ, allowed):
    raw = environ.get("QUERY_STRING", "")
    if re.search(r"%(?![0-9a-fA-F]{2})", raw):
        raise ValueError("invalid query encoding")
    try:
        pairs = parse_qsl(raw, keep_blank_values=True, strict_parsing=True,
                          errors="strict", max_num_fields=3)
    except ValueError:
        raise ValueError("invalid event query") from None
    params = dict(pairs)
    if len(params) != len(pairs) or params.keys() - allowed:
        raise ValueError("unknown or repeated event parameter")
    return params


def create_app(auth_controller, admin_controller, frontend_path=None, event_controller=None,
               exploration_controller=None, application_controller=None, task_controller=None,
               attendance_controller=None, analytics_controller=None):
    """Return a WSGI callable suitable for tests and ``wsgiref`` serving."""
    page = Path(frontend_path) if frontend_path else Path(__file__).resolve().parents[1] / "frontend" / "index.html"

    def app(environ, start_response):
        method, path = environ.get("REQUEST_METHOD", "GET").upper(), environ.get("PATH_INFO", "/")
        try:
            if method == "GET" and path == "/":
                body, content_type = page.read_bytes(), "text/html; charset=utf-8"
                return _respond(start_response, HTTPStatus.OK, body, content_type)
            if method == "GET" and path in STATIC_ASSETS:
                filename, content_type = STATIC_ASSETS[path]
                body = (page.parent / filename).read_bytes()
                return _respond(start_response, HTTPStatus.OK, body, content_type)
            hours_route = method == "PATCH" and path.endswith("/hours")
            payload = _read_json(environ, hours_route) if method in {"POST", "PATCH", "PUT"} else {}
            token = _bearer(environ)
            if method == "POST" and path == "/api/auth/register":
                result = auth_controller.register(payload.get("name"), payload.get("email"), payload.get("password"))
                return _respond(start_response, HTTPStatus.CREATED, result)
            if method == "POST" and path == "/api/auth/login":
                return _respond(start_response, HTTPStatus.OK, auth_controller.login(payload.get("email"), payload.get("password")))
            if method == "POST" and path == "/api/auth/logout":
                if not token:
                    return _respond(start_response, HTTPStatus.UNAUTHORIZED, {"error": "authentication is required"})
                auth_controller.logout(token)
                return _respond(start_response, HTTPStatus.OK, {"message": "Logged out"})
            if method == "GET" and path == "/api/admin/users":
                params = _event_params(environ, {"limit", "offset"})
                if not all(re.fullmatch(r"[0-9]{1,9}", value) for value in params.values()):
                    raise ValueError("limit and offset must be whole numbers")
                page_args = {key: int(value) for key, value in params.items()}
                return _respond(start_response, HTTPStatus.OK,
                                {"users": admin_controller.view_users(token, **page_args)})
            account = re.fullmatch(r"/api/admin/users/([0-9]{1,20})", path)
            if method == "PATCH" and account:
                result = admin_controller.update_user(token, int(account[1]), payload)
                return _respond(start_response, HTTPStatus.OK, result)
            if method == "DELETE" and account:
                admin_controller.delete_user(token, int(account[1]))
                return _respond(start_response, HTTPStatus.OK, {"message": "Account deleted"})
            if method == "GET" and path == "/api/admin/statistics" and analytics_controller is not None:
                if environ.get("CONTENT_LENGTH") not in (None, "", "0"):
                    raise ValueError("statistics requests take no body")
                params = _event_params(environ, {"start_date", "end_date"})
                return _respond(start_response, HTTPStatus.OK,
                                analytics_controller.view_platform_statistics(
                                    token, params.get("start_date"), params.get("end_date")))
            statistics = re.fullmatch(r"/api/organizer/events/([^/]*)/statistics", path)
            if method == "GET" and statistics and analytics_controller is not None:
                if environ.get("CONTENT_LENGTH") not in (None, "", "0"):
                    raise ValueError("statistics requests take no body")
                _event_params(environ, set())
                if (not re.fullmatch(r"[0-9]{1,20}", statistics[1])
                        or not 0 < int(statistics[1]) < 2**64):
                    raise ValueError("invalid event_id")
                return _respond(start_response, HTTPStatus.OK,
                                analytics_controller.view_event_participation_statistics(
                                    token, int(statistics[1])))
            role_match = re.fullmatch(r"/api/admin/users/(\d+)/role", path)
            if method == "PATCH" and role_match:
                result = admin_controller.assign_role(token, int(role_match.group(1)), payload.get("role"))
                return _respond(start_response, HTTPStatus.OK, result)
            if method == "POST" and path == "/api/admin/users/role":
                result = admin_controller.assign_role(token, payload.get("user_id"), payload.get("role"))
                return _respond(start_response, HTTPStatus.OK, result)
            if method == "PATCH" and application_controller is not None:
                decision = re.fullmatch(r"/api/applications/([^/]*)/decision", path)
                if decision:
                    _event_params(environ, set())
                    if not re.fullmatch(r"[0-9]{1,20}", decision[1]):
                        raise ValueError("invalid application_id")
                    result = application_controller.decide_application(token, int(decision[1]), payload)
                    return _respond(start_response, HTTPStatus.OK, result)
            if (method == "PUT" or hours_route) and attendance_controller is not None:
                suffix = "/hours" if hours_route else ""
                attendance = re.fullmatch(r"/api/events/([^/]*)/attendance/([^/]*)" + suffix, path)
                if attendance:
                    _event_params(environ, set())
                    if not all(re.fullmatch(r"[0-9]{1,20}", part) for part in attendance.groups()):
                        raise ValueError("invalid event or volunteer ID")
                    action = (attendance_controller.record_volunteer_hours if hours_route
                              else attendance_controller.record_attendance)
                    result = action(token, int(attendance[1]), int(attendance[2]), payload)
                    return _respond(start_response, HTTPStatus.OK, result)
            event_records = re.fullmatch(r"/api/events/([0-9]{1,20})/(tasks|attendance)", path)
            if method == "GET" and event_records:
                _event_params(environ, set())
                view = {"tasks": getattr(task_controller, "view_event_tasks", None),
                        "attendance": getattr(attendance_controller, "view_event_attendance", None)}[event_records[2]]
                if view is not None:
                    return _respond(start_response, HTTPStatus.OK, view(token, int(event_records[1])))
            if method == "GET" and path == "/api/me/attendance" and attendance_controller is not None:
                _event_params(environ, set())
                if environ.get("CONTENT_LENGTH") not in (None, "", "0"):
                    raise ValueError("attendance history requests take no body")
                result = attendance_controller.view_attendance_and_hours(token)
                return _respond(start_response, HTTPStatus.OK, result)
            if method == "GET" and path == "/api/me/tasks" and task_controller is not None:
                _event_params(environ, set())
                if environ.get("CONTENT_LENGTH") not in (None, "", "0"):
                    raise ValueError("assigned task requests take no body")
                return _respond(start_response, HTTPStatus.OK, task_controller.view_assigned_tasks(token))
            if method == "GET" and application_controller is not None:
                if path == "/api/me/applications":
                    _event_params(environ, set())
                    if environ.get("CONTENT_LENGTH") not in (None, "", "0"):
                        raise ValueError("application status requests take no body")
                    result = application_controller.view_application_statuses(token)
                    return _respond(start_response, HTTPStatus.OK, result)
                listing = re.fullmatch(r"/api/events/([^/]*)/applications", path)
                if listing:
                    _event_params(environ, set())
                    if environ.get("CONTENT_LENGTH") not in (None, "", "0"):
                        raise ValueError("application listing requests take no body")
                    if not re.fullmatch(r"[0-9]{1,20}", listing[1]):
                        raise ValueError("invalid event_id")
                    result = application_controller.view_event_applications(token, int(listing[1]))
                    return _respond(start_response, HTTPStatus.OK, result)
            if method == "POST" and task_controller is not None:
                assignment = re.fullmatch(r"/api/events/([^/]*)/tasks", path)
                if assignment:
                    _event_params(environ, set())
                    if not re.fullmatch(r"[0-9]{1,20}", assignment[1]):
                        raise ValueError("invalid event_id")
                    result = task_controller.assign_task(token, int(assignment[1]), payload)
                    return _respond(start_response, HTTPStatus.CREATED, result)
            if method == "POST" and exploration_controller is not None:
                submission = re.fullmatch(r"/api/events/([^/]*)/applications", path)
                if submission:
                    _event_params(environ, set())
                    if not re.fullmatch(r"[0-9]{1,20}", submission[1]):
                        raise ValueError("invalid event_id")
                    result = exploration_controller.apply_for_event(token, int(submission[1]), payload)
                    return _respond(start_response, HTTPStatus.CREATED, result)
            if method == "GET" and exploration_controller is not None:
                if path == "/api/events":
                    params = _event_params(environ, {"date", "location"})
                    return _respond(start_response, HTTPStatus.OK, exploration_controller.browse_events(**params))
                if path == "/api/events/search":
                    params = _event_params(environ, {"q", "date", "location"})
                    return _respond(start_response, HTTPStatus.OK, exploration_controller.search_events(**params))
                detail = re.fullmatch(r"/api/events/([^/]+)", path)
                if detail:
                    _event_params(environ, set())
                    if not re.fullmatch(r"[0-9]{1,20}", detail[1]):
                        raise ValueError("invalid event_id")
                    result = exploration_controller.view_event_details(int(detail[1]))
                    return _respond(start_response, HTTPStatus.OK, result)
            if event_controller is not None:
                if method == "GET" and path == "/api/organizer/events":
                    _event_params(environ, set())
                    if environ.get("CONTENT_LENGTH") not in (None, "", "0"):
                        raise ValueError("organizer event requests take no body")
                    return _respond(start_response, HTTPStatus.OK,
                                    event_controller.view_organizer_events(token))
                if method == "POST" and path == "/api/events":
                    result = event_controller.create_event(token, payload)
                    return _respond(start_response, HTTPStatus.CREATED, result)
                match = re.fullmatch(r"/api/events/([0-9]{1,20})(/cancel)?", path)
                if method == "PATCH" and match:
                    action = event_controller.cancel_event if match[2] else event_controller.edit_event
                    return _respond(start_response, HTTPStatus.OK, action(token, int(match[1]), payload))
            return _respond(start_response, HTTPStatus.NOT_FOUND, {"error": "Route not found"})
        except (ValueError, TypeError, InvalidLoginData, InvalidRegistrationData, InvalidUserManagementData) as error:
            return _respond(start_response, HTTPStatus.BAD_REQUEST, {"error": str(error)})
        except (InvalidCredentials, AuthorizationError, UnauthorizedUserManagement) as error:
            logging.getLogger("evms.audit").warning("access_denied method=%s path=%r", method, path)
            unauthorized = isinstance(error, InvalidCredentials) or "authentication is required" in str(error).lower()
            return _respond(start_response, HTTPStatus.UNAUTHORIZED if unauthorized else HTTPStatus.FORBIDDEN,
                            {"error": str(error)})
        except (UserNotFound, EventNotFound) as error:
            return _respond(start_response, HTTPStatus.NOT_FOUND, {"error": str(error)})
        except (EmailAlreadyRegistered, EmailAlreadyInUse, AccountInUse, EventConflict) as error:
            return _respond(start_response, HTTPStatus.CONFLICT, {"error": str(error)})
        except (RegistrationError, LoginError, UserManagementError, RuntimeError) as error:
            return _respond(start_response, HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(error)})
        except Exception:
            logging.getLogger(__name__).exception(
                "Unhandled request error for %s %s", method, path
            )
            return _respond(start_response, HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Request could not be completed"})

    return app


def create_app_from_connection(connection, frontend_path=None):
    """Wire the existing services/controllers around an injected DB connection."""
    try:
        from .application_service import ApplicationService
        from .analytics_service import AnalyticsService
        from .attendance_service import AttendanceService
        from .controllers import (AdminUserController, AnalyticsController, ApplicationController, AttendanceController, AuthController,
                                  EventController, EventExplorationController, TaskController)
        from .login_service import LoginService
        from .task_service import TaskService
        from .registration_service import RegistrationService
        from .user_management_service import UserManagementService
    except ImportError:  # pragma: no cover
        from application_service import ApplicationService
        from analytics_service import AnalyticsService
        from attendance_service import AttendanceService
        from controllers import (AdminUserController, AnalyticsController, ApplicationController, AttendanceController, AuthController,
                                  EventController, EventExplorationController, TaskController)
        from login_service import LoginService
        from task_service import TaskService
        from registration_service import RegistrationService
        from user_management_service import UserManagementService
    registration, login = RegistrationService(connection), LoginService(connection)
    auth = AuthController(registration, login, connection)
    admin = AdminUserController(login, UserManagementService(connection))
    applications = ApplicationService(connection)
    exploration = EventExplorationController(EventExplorationService(connection), login, applications)
    return create_app(auth, admin, frontend_path, EventController(login, EventService(connection)),
                      exploration, ApplicationController(login, applications), TaskController(login, TaskService(connection)),
                      AttendanceController(login, AttendanceService(connection)),
                      AnalyticsController(login, AnalyticsService(connection)))


def serve(connection, host="127.0.0.1", port=8000):
    """Run the demo using a caller-provided DB-API connection."""
    from wsgiref.simple_server import make_server
    application = create_app_from_connection(connection)
    with make_server(host, port, application) as server:
        print(f"Increment 1 demo listening at http://{host}:{port}/")
        server.serve_forever()


def _read_json(environ, decimal_numbers=False):
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError as error:
        raise ValueError("invalid content length") from error
    if length < 0 or length > 1024 * 1024:
        raise ValueError("request body is too large")
    raw = environ["wsgi.input"].read(length) if length else b"{}"
    try:
        value = json.loads(raw.decode("utf-8"), parse_float=Decimal if decimal_numbers else float)
    except (UnicodeDecodeError, json.JSONDecodeError, InvalidOperation) as error:
        raise ValueError("request body must be valid JSON") from error
    if not isinstance(value, dict):
        raise ValueError("JSON body must be an object")
    return value


def _bearer(environ):
    value = environ.get("HTTP_AUTHORIZATION", "")
    if not value:
        return None
    scheme, separator, token = value.partition(" ")
    return token.strip() if separator and scheme.lower() == "bearer" and token.strip() else None


def _respond(start_response, status, data, content_type="application/json; charset=utf-8"):
    body = data if isinstance(data, bytes) else json.dumps(data, default=_json_default).encode("utf-8")
    phrase = status.phrase
    start_response(f"{status.value} {phrase}", [("Content-Type", content_type), ("Content-Length", str(len(body))), ("Cache-Control", "no-store")])
    return [body]


__all__ = ["create_app", "create_app_from_connection", "serve"]
