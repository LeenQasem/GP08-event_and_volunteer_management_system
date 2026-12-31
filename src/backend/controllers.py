"""Controllers for authentication, user management and events."""

from __future__ import annotations

import logging
import re
from decimal import Decimal

try:
    from .login_service import InvalidCredentials, LoginService
    from .rbac import AuthorizationError, UserRole, authenticate_and_require_admin, authenticate_and_require_role
    from .registration_service import RegistrationService
    from .user_management_service import UserManagementService
except ImportError:  # unittest discovery with src/backend on sys.path
    from login_service import InvalidCredentials, LoginService
    from rbac import AuthorizationError, UserRole, authenticate_and_require_admin, authenticate_and_require_role
    from registration_service import RegistrationService
    from user_management_service import UserManagementService


# NFR-14: IDs and outcomes only. Never log names, emails, passwords or tokens.
_audit = logging.getLogger("evms.audit")


def _safe(value):
    """Defensively remove credential digests from controller responses."""
    if isinstance(value, dict):
        return {key: _safe(item) for key, item in value.items() if key not in {"password_hash", "token_hash"}}
    if isinstance(value, list):
        return [_safe(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_safe(item) for item in value)
    return value


class AuthController:
    """Expose safe authentication operations through the service layer."""

    def __init__(self, registration_service: RegistrationService, login_service: LoginService, connection=None):
        self.registration_service = registration_service
        self.login_service = login_service
        self.connection = connection or getattr(registration_service, "_connection", None)

    def register(self, name: str, email: str, password: str) -> dict:
        result = _safe(self.registration_service.register(full_name=name, email=email, password=password))
        _audit.info("account_registered user_id=%s", result.get("user_id"))
        return result

    def login(self, email: str, password: str) -> dict:
        try:
            result = self.login_service.login(email=email, password=password)
        except InvalidCredentials:
            _audit.warning("login_failed")
            raise
        _audit.info("login_succeeded user_id=%s", result["user"].get("user_id"))
        return _safe({"user": result["user"], "access_token": result["access_token"], "expires_at": result["expires_at"]})

    def logout(self, token: str) -> None:
        """Revoke an active token by its digest; never persist the bearer token."""
        from datetime import datetime, timezone
        try:
            from .models import UserSession
        except ImportError:  # pragma: no cover
            from models import UserSession
        if not isinstance(token, str) or not token:
            raise ValueError("authentication token is required")
        if self.connection is None:
            raise RuntimeError("session persistence is unavailable")
        cursor = self.connection.cursor()
        try:
            cursor.execute(
                "UPDATE user_sessions SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL",
                (datetime.now(timezone.utc).replace(tzinfo=None), UserSession.digest_token(token)),
            )
            self.connection.commit()
        except Exception as error:
            try:
                self.connection.rollback()
            except Exception:
                pass
            raise RuntimeError("logout could not be completed") from error
        finally:
            try:
                cursor.close()
            except Exception:
                pass


class AdminUserController:
    """Resolve bearer credentials and delegate administrator operations."""

    def __init__(self, login_service: LoginService, user_management_service: UserManagementService):
        self.login_service = login_service
        self.user_management_service = user_management_service

    def _admin(self, token: str):
        return authenticate_and_require_admin(self.login_service, token)

    def view_users(self, token: str, **page: int) -> list[dict]:
        """Accept optional ``limit`` and ``offset`` paging values."""
        return _safe(self.user_management_service.view_users(self._admin(token), **page))

    def assign_role(self, token: str, user_id: int, role: str) -> dict:
        admin = self._admin(token)
        result = _safe(self.user_management_service.assign_role(admin, user_id, role))
        _audit.info("role_changed admin_id=%s user_id=%s role=%s", admin.user_id, user_id, role)
        return result

    def update_user(self, token: str, user_id: int, changes: dict) -> dict:
        admin = self._admin(token)
        result = _safe(self.user_management_service.update_user(admin, user_id, changes))
        _audit.info("account_updated admin_id=%s user_id=%s", admin.user_id, user_id)
        return result

    def delete_user(self, token: str, user_id: int) -> None:
        admin = self._admin(token)
        self.user_management_service.delete_user(admin, user_id)
        _audit.info("account_deleted admin_id=%s user_id=%s", admin.user_id, user_id)


class EventController:
    def __init__(self, login_service, event_service):
        self.login_service = login_service
        self.event_service = event_service

    def _organizer(self, token):
        return authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)

    def create_event(self, token, payload):
        return self.event_service.create_event(self._organizer(token), payload)

    def view_organizer_events(self, token):
        organizer = authenticate_and_require_role(
            self.login_service, token, UserRole.EVENT_ORGANIZER
        )
        return {"events": self.event_service.list_organizer_events(organizer)}

    def edit_event(self, token, event_id, payload):
        return self.event_service.edit_event(self._organizer(token), event_id, payload)

    def cancel_event(self, token, event_id, payload):
        actor = self._organizer(token)
        if payload:
            raise ValueError("cancellation takes no fields")
        return self.event_service.cancel_event(actor, event_id)


class EventExplorationController:
    """Public event reads and authenticated Volunteer submissions."""

    def __init__(self, service, login_service, application_service):
        self.service = service
        self.login_service = login_service
        self.application_service = application_service

    def browse_events(self, date=None, location=None):
        return {"events": self.service.browse_events(date, location)}

    def search_events(self, q=None, date=None, location=None):
        return {"events": self.service.search_events(q, date, location)}

    def view_event_details(self, event_id):
        return self.service.view_event_details(event_id)

    def apply_for_event(self, token, event_id, payload):
        volunteer = authenticate_and_require_role(self.login_service, token, UserRole.VOLUNTEER)
        if payload != {}:
            raise ValueError("application submission takes no fields")
        return self.application_service.apply_for_event(volunteer, event_id)


class ApplicationController:
    def __init__(self, login_service, application_service):
        self.login_service = login_service
        self.application_service = application_service

    def view_event_applications(self, token, event_id):
        organizer = authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)
        return {"applications": self.application_service.view_event_applications(organizer, event_id)}

    def decide_application(self, token, application_id, payload):
        organizer = authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)
        if set(payload) != {"decision"}:
            raise ValueError("expected only decision")
        return self.application_service.decide_application(organizer, application_id, payload["decision"])

    def view_application_statuses(self, token):
        volunteer = authenticate_and_require_role(self.login_service, token, UserRole.VOLUNTEER)
        return {"applications": self.application_service.view_application_statuses(volunteer)}


class TaskController:
    def __init__(self, login_service, task_service):
        self.login_service = login_service
        self.task_service = task_service

    def assign_task(self, token, event_id, payload):
        organizer = authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)
        if set(payload) != {"volunteer_user_id", "task_name", "task_description"}:
            raise ValueError("expected volunteer_user_id, task_name and task_description")
        return self.task_service.assign_task(organizer, event_id, **payload)

    def view_event_tasks(self, token, event_id):
        organizer = authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)
        return {"tasks": self.task_service.view_event_tasks(organizer, event_id)}

    def view_assigned_tasks(self, token):
        volunteer = authenticate_and_require_role(self.login_service, token, UserRole.VOLUNTEER)
        return {"tasks": self.task_service.view_assigned_tasks(volunteer)}


class AttendanceController:
    def __init__(self, login_service, attendance_service):
        self.login_service = login_service
        self.attendance_service = attendance_service

    def record_attendance(self, token, event_id, volunteer_id, payload):
        organizer = authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)
        if set(payload) != {"attendance_status"}:
            raise ValueError("expected only attendance_status")
        return self.attendance_service.record_attendance(
            organizer, event_id, volunteer_id, payload["attendance_status"])

    def record_volunteer_hours(self, token, event_id, volunteer_id, payload):
        organizer = authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)
        if set(payload) != {"hours"}:
            raise ValueError("expected only hours")
        hours = payload["hours"]
        if type(hours) is int or (isinstance(hours, str) and re.fullmatch(r"[0-9]+(?:[.][0-9]+)?", hours)):
            hours = Decimal(hours)
        if not isinstance(hours, Decimal):
            raise ValueError("hours must be a decimal number")
        return self.attendance_service.record_volunteer_hours(organizer, event_id, volunteer_id, hours)

    def view_event_attendance(self, token, event_id):
        organizer = authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)
        return {"attendance_records": self.attendance_service.view_event_attendance(organizer, event_id)}

    def view_attendance_and_hours(self, token):
        volunteer = authenticate_and_require_role(self.login_service, token, UserRole.VOLUNTEER)
        return self.attendance_service.view_attendance_and_hours(volunteer)


class AnalyticsController:
    def __init__(self, login_service, analytics_service):
        self.login_service = login_service
        self.analytics_service = analytics_service

    def view_event_participation_statistics(self, token, event_id):
        actor = authenticate_and_require_role(self.login_service, token, UserRole.EVENT_ORGANIZER)
        return self.analytics_service.get_event_participation_statistics(actor, event_id).to_dict()

    def view_platform_statistics(self, token, start_date=None, end_date=None):
        actor = authenticate_and_require_role(self.login_service, token, UserRole.ADMINISTRATOR)
        return self.analytics_service.get_platform_statistics(actor, start_date, end_date).to_dict()


__all__ = ["AdminUserController", "ApplicationController", "AuthController", "EventController", "EventExplorationController", "TaskController", "AttendanceController", "AnalyticsController"]
