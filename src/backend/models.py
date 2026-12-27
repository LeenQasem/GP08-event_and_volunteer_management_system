"""Validated domain models matching ``src/database/schema.sql``.

Persistence is intentionally left to the application's MySQL data-access
layer. These models accept database IDs and provide record conversion helpers
so a DB-API adapter can map rows without introducing an ORM dependency.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import StrEnum


_ROLE_NAMES = frozenset({"Administrator", "Event Organizer", "Volunteer"})
_ROLE_ALIASES = {"ADMINISTRATOR": "Administrator", "EVENT_ORGANIZER": "Event Organizer", "VOLUNTEER": "Volunteer"}
_TOKEN_HASH_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_PASSWORD_HASH_PREFIX = "scrypt"


def _required_text(value: str, field_name: str, max_length: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required")
    value = value.strip()
    if len(value) > max_length:
        raise ValueError(f"{field_name} must be at most {max_length} characters")
    return value


def _is_timezone_aware(value: datetime) -> bool:
    return value.utcoffset() is not None


def _require_matching_timezone_awareness(*values: datetime | None) -> None:
    awareness = {_is_timezone_aware(value) for value in values if value is not None}
    if len(awareness) > 1:
        raise ValueError("datetime values must be consistently timezone-aware or timezone-naive")


def hash_password(password: str) -> str:
    """Return a salted scrypt password hash; plaintext is never retained."""
    if not isinstance(password, str) or not password:
        raise ValueError("password is required")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"{_PASSWORD_HASH_PREFIX}${salt.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against a hash emitted by :func:`hash_password`."""
    try:
        algorithm, salt_hex, digest_hex = password_hash.split("$", 2)
        if algorithm != _PASSWORD_HASH_PREFIX:
            return False
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(digest_hex)
        if len(salt) != 16 or len(expected) != 64:
            return False
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except (AttributeError, TypeError, ValueError):
        return False


@dataclass(frozen=True, slots=True)
class Role:
    """A row in ``roles``; role names are constrained by the schema."""

    role_id: int
    role_name: str

    def __post_init__(self) -> None:
        if not isinstance(self.role_id, int) or isinstance(self.role_id, bool) or self.role_id <= 0:
            raise ValueError("role_id must be a positive integer")
        if self.role_name not in _ROLE_NAMES:
            raise ValueError("role_name must be one of the seeded role names")

    @classmethod
    def from_record(cls, row: dict) -> Role:
        return cls(role_id=row["role_id"], role_name=row["role_name"])

    def to_dict(self) -> dict:
        return {"role_id": self.role_id, "role_name": self.role_name}


@dataclass(slots=True)
class User:
    """A user row with one required Role and zero or more UserSessions."""

    user_id: int | None
    full_name: str
    email: str
    password_hash: str = field(repr=False)
    role: Role
    created_at: datetime | None = None
    updated_at: datetime | None = None
    sessions: list[UserSession] = field(default_factory=list, repr=False)

    def __post_init__(self) -> None:
        if self.user_id is not None and (
            not isinstance(self.user_id, int) or isinstance(self.user_id, bool) or self.user_id <= 0
        ):
            raise ValueError("user_id must be a positive integer when provided")
        self.full_name = _required_text(self.full_name, "full_name", 150)
        self.email = _required_text(self.email, "email", 254)
        if "@" not in self.email or self.email.startswith("@") or self.email.endswith("@"):
            raise ValueError("email must be a valid email address")
        if not isinstance(self.password_hash, str) or not self.password_hash or len(self.password_hash) > 255:
            raise ValueError("password_hash must be nonempty and at most 255 characters")
        if not isinstance(self.role, Role):
            raise ValueError("role must be a Role")
        if self.created_at is not None and not isinstance(self.created_at, datetime):
            raise ValueError("created_at must be a datetime or None")
        if self.updated_at is not None and not isinstance(self.updated_at, datetime):
            raise ValueError("updated_at must be a datetime or None")
        _require_matching_timezone_awareness(self.created_at, self.updated_at)
        for session in self.sessions:
            if session.user_id != self.user_id:
                raise ValueError("session user_id must match the owning user")

    @classmethod
    def create(cls, full_name: str, email: str, password: str, role: Role) -> User:
        return cls(None, full_name, email, hash_password(password), role)

    @classmethod
    def from_record(cls, row: dict, role: Role) -> User:
        return cls(
            user_id=row["user_id"], full_name=row["full_name"], email=row["email"],
            password_hash=row["password_hash"], role=role,
            created_at=row.get("created_at"), updated_at=row.get("updated_at"),
        )

    def verify_password(self, password: str) -> bool:
        return verify_password(password, self.password_hash)

    def has_role(self, role: str | Role) -> bool:
        """Return whether the user has the requested canonical role."""
        name = role.role_name if isinstance(role, Role) else role
        name = _ROLE_ALIASES.get(name, name) if isinstance(name, str) else name
        return self.role.role_name == name

    hasRole = has_role

    def add_session(self, session: UserSession) -> None:
        if self.user_id is None:
            raise ValueError("user must be persisted before sessions can be associated")
        if session.user_id != self.user_id:
            raise ValueError("session belongs to a different user")
        if any(
            existing is session
            or (session.session_id is not None and existing.session_id == session.session_id)
            for existing in self.sessions
        ):
            raise ValueError("session is already associated with this user")
        self.sessions.append(session)

    def to_dict(self) -> dict:
        """Safe public representation; omits password hash and session data."""
        return {
            "user_id": self.user_id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role.to_dict(),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass(slots=True)
class UserSession:
    """Persisted session metadata; stores a SHA-256 token digest only."""

    session_id: int | None
    user_id: int
    token_hash: str = field(repr=False)
    expires_at: datetime
    created_at: datetime | None = None
    revoked_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.session_id is not None and (
            not isinstance(self.session_id, int) or isinstance(self.session_id, bool) or self.session_id <= 0
        ):
            raise ValueError("session_id must be a positive integer when provided")
        if not isinstance(self.user_id, int) or isinstance(self.user_id, bool) or self.user_id <= 0:
            raise ValueError("user_id must be a positive integer")
        if not isinstance(self.token_hash, str) or not _TOKEN_HASH_RE.fullmatch(self.token_hash):
            raise ValueError("token_hash must be a 64-character hexadecimal digest")
        if not isinstance(self.expires_at, datetime):
            raise ValueError("expires_at must be a datetime")
        if self.created_at is not None and not isinstance(self.created_at, datetime):
            raise ValueError("created_at must be a datetime when provided")
        if self.revoked_at is not None and not isinstance(self.revoked_at, datetime):
            raise ValueError("revoked_at must be a datetime or None")

        _require_matching_timezone_awareness(self.created_at, self.expires_at, self.revoked_at)
        # MySQL supplies created_at for a new row. Before insertion, the
        # current time is the closest validation point for its CHECK constraint.
        comparison_created_at = self.created_at
        if comparison_created_at is None:
            if self.revoked_at is not None:
                raise ValueError("created_at is required to validate revoked_at")
            comparison_created_at = datetime.now(self.expires_at.tzinfo)
        if self.expires_at <= comparison_created_at:
            raise ValueError("expires_at must be later than created_at")
        if self.revoked_at is not None and self.revoked_at < comparison_created_at:
            raise ValueError("revoked_at cannot be earlier than created_at")

    @classmethod
    def from_record(cls, row: dict) -> UserSession:
        return cls(
            session_id=row["session_id"], user_id=row["user_id"], token_hash=row["token_hash"],
            created_at=row.get("created_at"), expires_at=row["expires_at"],
            revoked_at=row.get("revoked_at"),
        )

    @staticmethod
    def digest_token(token: str) -> str:
        if not isinstance(token, str) or not token:
            raise ValueError("token is required")
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @classmethod
    def create(cls, user_id: int, token: str, expires_at: datetime) -> UserSession:
        return cls(None, user_id, cls.digest_token(token), expires_at)

    @property
    def is_active(self) -> bool:
        if self.revoked_at is not None:
            return False
        try:
            now = datetime.now(self.expires_at.tzinfo)
            return self.expires_at > now
        except (TypeError, ValueError):
            # A mutated or malformed datetime should fail closed rather than
            # make session inspection raise during request handling.
            return False

    def to_dict(self) -> dict:
        """Safe public representation; never includes token credentials."""
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "revoked_at": self.revoked_at,
        }


class EventStatus(StrEnum):
    OPEN = "Open"
    CANCELLED = "Cancelled"


class ApplicationStatus(StrEnum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"


def _require_id(value: int, name: str) -> None:
    if type(value) is not int or not 0 < value < 2**64:
        raise ValueError(f"{name} must be a positive BIGINT UNSIGNED integer")


@dataclass(slots=True)
class Event:
    """An organizer's event. MySQL assigns the ID on insertion."""

    event_id: int | None
    title: str
    description: str
    event_date: date
    location: str
    required_capacity: int
    organizer_user_id: int
    status: EventStatus = EventStatus.OPEN

    def __post_init__(self) -> None:
        if self.event_id is not None:
            _require_id(self.event_id, "event_id")
        _require_id(self.organizer_user_id, "organizer_user_id")
        self.status = EventStatus(self.status)
        self.update_details(self.title, self.description, self.event_date,
                            self.location, self.required_capacity)

    def update_details(self, title: str, description: str, event_date: date,
                       location: str, required_capacity: int) -> None:
        """Validate all changes before replacing any existing details."""
        title = _required_text(title, "title", 150)
        location = _required_text(location, "location", 255)
        description = _required_text(description, "description", 65535)
        if len(description.encode("utf-8")) > 65535:
            raise ValueError("description exceeds the MySQL TEXT limit of 65535 bytes")
        if type(event_date) is not date or event_date.year < 1000:
            raise ValueError("event_date must be a MySQL DATE without a time")
        if type(required_capacity) is not int or not 0 < required_capacity < 2**32:
            raise ValueError("required_capacity must be a positive INT UNSIGNED integer")
        self.title, self.description = title, description
        self.event_date, self.location = event_date, location
        self.required_capacity = required_capacity

    def cancel(self) -> None:
        self.status = EventStatus.CANCELLED

    def is_open_for_applications(self) -> bool:
        """Check status only. Capacity is evaluated separately."""
        return self.status == EventStatus.OPEN

    def has_available_capacity(self, consumed_capacity: int) -> bool:
        """The caller supplies occupied places according to the capacity policy."""
        if type(consumed_capacity) is not int or consumed_capacity < 0:
            raise ValueError("consumed_capacity must be a nonnegative integer")
        return consumed_capacity < self.required_capacity

    @classmethod
    def from_record(cls, row: dict) -> Event:
        _require_id(row["event_id"], "event_id")
        return cls(
            event_id=row["event_id"], title=row["title"], description=row["description"],
            event_date=row["event_date"], location=row["location"],
            required_capacity=row["required_capacity"], organizer_user_id=row["organizer_user_id"],
            status=EventStatus(row["status"]),
        )

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id, "title": self.title, "description": self.description,
            "event_date": self.event_date, "location": self.location,
            "required_capacity": self.required_capacity, "status": self.status.value,
            "organizer_user_id": self.organizer_user_id,
        }


@dataclass(frozen=True, slots=True)
class EventApplication:
    """MySQL supplies the ID and submission timestamp and enforces pair uniqueness."""

    application_id: int | None
    volunteer_user_id: int
    event_id: int
    status: ApplicationStatus = ApplicationStatus.PENDING
    submitted_at: datetime | None = None

    def __post_init__(self) -> None:
        _require_id(self.volunteer_user_id, "volunteer_user_id")
        _require_id(self.event_id, "event_id")
        object.__setattr__(self, "status", ApplicationStatus(self.status))
        if self.application_id is not None:
            _require_id(self.application_id, "application_id")
        if self.application_id is not None or self.submitted_at is not None:
            if not isinstance(self.submitted_at, datetime) or self.submitted_at.year < 1000:
                raise ValueError("submitted_at must be a MySQL DATETIME")

    @classmethod
    def submit(cls, volunteer_user_id: int, event_id: int) -> EventApplication:
        """Build a new Pending application without performing database I/O."""
        return cls(None, volunteer_user_id, event_id)

    def get_status(self) -> ApplicationStatus:
        return self.status

    def decide(self, status: ApplicationStatus) -> EventApplication:
        """Return a decided copy of this immutable Pending application."""
        if self.status is not ApplicationStatus.PENDING:
            raise ValueError("only Pending applications can be decided")
        status = ApplicationStatus(status)
        if status not in (ApplicationStatus.APPROVED, ApplicationStatus.REJECTED):
            raise ValueError("decision must be Approved or Rejected")
        return replace(self, status=status)

    @classmethod
    def from_record(cls, row: dict) -> EventApplication:
        _require_id(row["application_id"], "application_id")
        return cls(
            application_id=row["application_id"], volunteer_user_id=row["volunteer_user_id"],
            event_id=row["event_id"], status=ApplicationStatus(row["status"]),
            submitted_at=row["submitted_at"],
        )

    def to_dict(self) -> dict:
        return {
            "application_id": self.application_id, "volunteer_user_id": self.volunteer_user_id,
            "event_id": self.event_id, "status": self.status.value, "submitted_at": self.submitted_at,
        }


class TaskStatus(StrEnum):
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


@dataclass(frozen=True, slots=True)
class Task:
    """An assignment. The task_assignments table has no status column."""

    task_id: int | None
    event_id: int
    volunteer_user_id: int
    name: str
    description: str
    status: TaskStatus | None = None

    def __post_init__(self) -> None:
        if self.task_id is not None:
            _require_id(self.task_id, "task_id")
        _require_id(self.event_id, "event_id")
        _require_id(self.volunteer_user_id, "volunteer_user_id")
        object.__setattr__(self, "name", _required_text(self.name, "task_name", 150))
        description = _required_text(self.description, "task_description", 65535)
        if len(description.encode("utf-8")) > 65535:
            raise ValueError("task_description exceeds the MySQL TEXT limit of 65535 bytes")
        object.__setattr__(self, "description", description)
        if self.status is not None:
            object.__setattr__(self, "status", TaskStatus(self.status))

    @classmethod
    def from_record(cls, row: dict) -> Task:
        _require_id(row["task_assignment_id"], "task_assignment_id")
        return cls(task_id=row["task_assignment_id"], event_id=row["event_id"],
                   volunteer_user_id=row["volunteer_user_id"], name=row["task_name"],
                   description=row["task_description"])

    def to_dict(self) -> dict:
        return {
            "task_assignment_id": self.task_id, "event_id": self.event_id,
            "volunteer_user_id": self.volunteer_user_id, "task_name": self.name,
            "task_description": self.description,
        }


class AttendanceStatus(StrEnum):
    PRESENT = "Present"
    ABSENT = "Absent"


def _validate_hours(hours: Decimal) -> None:
    if not isinstance(hours, Decimal) or not hours.is_finite() or hours < 0:
        raise ValueError("hours must be a finite non-negative Decimal")
    if hours.as_tuple().exponent < -2:
        raise ValueError("hours must have at most two decimal places")


@dataclass(frozen=True, slots=True)
class Attendance:
    """One event/volunteer record. The schema has no recorded_at column."""

    attendance_id: int | None
    event_id: int
    volunteer_user_id: int
    status: AttendanceStatus
    hours_worked: Decimal = Decimal("0.00")
    recorded_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.attendance_id is not None:
            _require_id(self.attendance_id, "attendance_id")
        _require_id(self.event_id, "event_id")
        _require_id(self.volunteer_user_id, "volunteer_user_id")
        object.__setattr__(self, "status", AttendanceStatus(self.status))
        _validate_hours(self.hours_worked)
        if self.hours_worked > Decimal("999.99"):
            raise ValueError("hours exceed DECIMAL(5,2)")
        if self.recorded_at is not None and not isinstance(self.recorded_at, datetime):
            raise ValueError("recorded_at must be a datetime")

    def update_status(self, status: AttendanceStatus) -> Attendance:
        return replace(self, status=status)

    def record_hours(self, hours: Decimal) -> Attendance:
        return replace(self, hours_worked=hours)

    @classmethod
    def from_record(cls, row: dict) -> Attendance:
        _require_id(row["attendance_id"], "attendance_id")
        return cls(attendance_id=row["attendance_id"], event_id=row["event_id"],
                   volunteer_user_id=row["volunteer_user_id"], status=row["attendance_status"],
                   hours_worked=row["hours"])

    def to_dict(self) -> dict:
        return {
            "attendance_id": self.attendance_id, "event_id": self.event_id,
            "volunteer_user_id": self.volunteer_user_id, "attendance_status": self.status.value,
            "hours": self.hours_worked,
        }


@dataclass(frozen=True, slots=True)
class VolunteerParticipationSummary:
    """The attendance service supplies the total across eligible records."""

    attendance_records: tuple[Attendance, ...]
    total_hours: Decimal

    def __post_init__(self) -> None:
        records = tuple(self.attendance_records)
        if not all(isinstance(record, Attendance) for record in records):
            raise ValueError("attendance_records must contain Attendance objects")
        object.__setattr__(self, "attendance_records", records)
        _validate_hours(self.total_hours)

    def to_dict(self) -> dict:
        return {
            "attendance_records": [record.to_dict() for record in self.attendance_records],
            "total_hours": self.total_hours,
        }


class ReportType(StrEnum):
    EVENT_PARTICIPATION = "EVENT_PARTICIPATION"
    PLATFORM_SUMMARY = "PLATFORM_SUMMARY"


@dataclass(frozen=True, slots=True, kw_only=True)
class Report:
    """On-demand report metadata; reports are not persisted in the schema."""

    report_type: ReportType
    report_id: int | None = None
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    date_range_start: date | None = None
    date_range_end: date | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "report_type", ReportType(self.report_type))
        if self.report_id is not None:
            _require_id(self.report_id, "report_id")
        if not isinstance(self.generated_at, datetime):
            raise ValueError("generated_at must be a datetime")
        if self.date_range_start is not None and type(self.date_range_start) is not date:
            raise ValueError("date_range_start must be a date")
        if self.date_range_end is not None and type(self.date_range_end) is not date:
            raise ValueError("date_range_end must be a date")
        if (self.date_range_start is not None and self.date_range_end is not None
                and self.date_range_start > self.date_range_end):
            raise ValueError("date_range_start must not be after date_range_end")

    def to_dict(self) -> dict:
        return {
            "report_id": self.report_id,
            "report_type": self.report_type.value,
            "generated_at": self.generated_at,
            "date_range_start": self.date_range_start,
            "date_range_end": self.date_range_end,
        }


@dataclass(frozen=True, slots=True)
class EventStatisticsReport(Report):
    event_id: int
    total_applications: int = 0
    pending_count: int = 0
    approved_count: int = 0
    rejected_count: int = 0
    attended_count: int = 0
    absent_count: int = 0
    total_volunteer_hours: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        Report.__post_init__(self)
        _require_id(self.event_id, "event_id")
        _validate_report_counts(self, ("total_applications", "pending_count", "approved_count",
                                       "rejected_count", "attended_count", "absent_count"))
        _validate_hours(self.total_volunteer_hours)

    def to_dict(self) -> dict:
        return {**Report.to_dict(self), "event_id": self.event_id,
                "total_applications": self.total_applications,
                "pending_count": self.pending_count, "approved_count": self.approved_count,
                "rejected_count": self.rejected_count, "attended_count": self.attended_count,
                "absent_count": self.absent_count,
                "total_volunteer_hours": self.total_volunteer_hours.quantize(Decimal("0.01"))}


@dataclass(frozen=True, slots=True)
class PlatformStatisticsReport(Report):
    total_users: int = 0
    total_volunteers: int = 0
    total_organizers: int = 0
    total_administrators: int = 0
    total_events: int = 0
    open_events: int = 0
    cancelled_events: int = 0
    total_applications: int = 0
    approved_applications: int = 0
    total_volunteer_hours: Decimal = Decimal("0.00")

    def __post_init__(self) -> None:
        Report.__post_init__(self)
        _validate_report_counts(self, ("total_users", "total_volunteers", "total_organizers",
                                       "total_administrators", "total_events", "open_events",
                                       "cancelled_events", "total_applications",
                                       "approved_applications"))
        _validate_hours(self.total_volunteer_hours)

    def to_dict(self) -> dict:
        fields = ("total_users", "total_volunteers", "total_organizers", "total_administrators",
                  "total_events", "open_events", "cancelled_events", "total_applications",
                  "approved_applications")
        return {**Report.to_dict(self), **{name: getattr(self, name) for name in fields},
                "total_volunteer_hours": self.total_volunteer_hours.quantize(Decimal("0.01"))}


def _validate_report_counts(report, names) -> None:
    for name in names:
        value = getattr(report, name)
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
