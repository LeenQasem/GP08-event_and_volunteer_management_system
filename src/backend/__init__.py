"""Backend domain models and registration service."""

from .models import ApplicationStatus, Event, EventApplication, EventStatus, Role, User, UserSession
from .registration_service import (
    DefaultRoleMissing,
    EmailAlreadyRegistered,
    InvalidRegistrationData,
    RegistrationDatabaseError,
    RegistrationService,
)

__all__ = [
    "ApplicationStatus",
    "Event",
    "EventApplication",
    "EventStatus",
    "DefaultRoleMissing",
    "EmailAlreadyRegistered",
    "InvalidRegistrationData",
    "RegistrationDatabaseError",
    "RegistrationService",
    "Role",
    "User",
    "UserSession",
]
