# System Architecture - v1.0.1

## Scope and technology

The implemented stack is a vanilla HTML/CSS/JavaScript browser client, a Python 3 WSGI JSON API served by Waitress, and a MySQL 8.0 relational database. The WSGI application serves current static assets and implements the integrated UC01-UC07 workflows. The repository also contains optional Docker and Nginx deployment configuration.

Increment 1 covers accounts, authentication and role management. Increment 2 adds organizer event management and public event discovery with volunteer applications. Increment 3 adds application decisions, tasks, attendance/hours, and organizer event loading. Increment 4 adds event and platform statistics. These workflows are implemented across the standalone browser client, WSGI API, services, and MySQL persistence.

## Simplified architectural structure

1. **Presentation / Boundary:** `src/frontend/index.html`, `src/frontend/events.html`, their CSS, and vanilla JavaScript provide account, event, participation, coordination, and statistics screens. The client uses same-origin JSON API requests; it does not use React.
2. **Control Layer:** `AuthController`, `AdminUserController`, `EventController`, `EventExplorationController`, `ApplicationController`, `TaskController`, `AttendanceController`, and `AnalyticsController` handle request-level authentication, authorization, validation, and delegation.
3. **Service Layer:** `RegistrationService`, `LoginService`, `UserManagementService`, `EventService`, `EventExplorationService`, `ApplicationService`, `TaskService`, `AttendanceService`, and `AnalyticsService` implement account/session, role/profile, event, application, task, attendance, and reporting operations.
4. **Domain / Entity Layer:** `src/backend/models.py` defines `Role`, `User`, `UserSession`, `Event`, `EventApplication`, `Task`, `Attendance`, `VolunteerParticipationSummary`, `Report`, `EventStatisticsReport`, and `PlatformStatisticsReport`, plus status/type enums and validation helpers. `src/backend/rbac.py` defines `UserRole` and shared authorization functions.
5. **Persistence (MySQL 8.0):** `src/backend/run_server.py` opens a connection per API request. Services use parameterized statements. Database documentation covers the seven tables, indexes, and reservation transaction.

## Registration, roles, and persisted sessions

Public registration accepts a name, email, and password. The backend validates and sanitizes the input, enforces valid unique email, hashes the password using a salted one-way algorithm (NFR-10), and always assigns `VOLUNTEER`. It ignores or rejects any client-supplied role. Plaintext passwords are never stored.

`AuthController.login()` verifies the password hash and establishes a persisted session with a default 12-hour lifetime. MySQL stores a SHA-256 token digest, expiry and optional revocation time. Each protected request resolves the current user and role from an active session. Logout revokes the token.

Public signup cannot grant Administrator or Event Organizer privileges. Create the first administrator with the [setup command](installation.md#create-the-first-administrator). An authenticated Administrator can assign the Event Organizer role to a registered user through the existing role-management API. The backend checks the role against `UserRole` and enforces access through `User.has_role()`.

### Account administration API

These routes need an Administrator's bearer token. The [admin page](../src/frontend/index.html) uses them.

| FR | Method and path | Request | Success |
|---|---|---|---|
| FR-20 | `GET /api/admin/users` | Optional `limit` and `offset` | 200 list of accounts, 100 by default |
| FR-20 | `PATCH /api/admin/users/{user_id}` | `full_name`, `email` or both | 200 updated account |
| FR-20 | `DELETE /api/admin/users/{user_id}` | No body | Account and its sessions deleted |
| FR-03 | `PATCH /api/admin/users/{user_id}/role` | `role` | 200 updated account |

An email that is already in use returns 409. Administrators cannot delete their own account. An account that has events, applications, tasks or attendance also returns 409 and is kept, because deleting it would remove participation records.

## Persistence and security

The backend uses parameterized MySQL statements. The hosted site uses HTTPS. Encryption of stored data and storage access controls depend on the database provider and have not been checked (NFR-11).

Automated tests exercise input validation, safe database errors, access control, concurrency, and Increment 4 report aggregation and access. See [verification scope](testing.md#increment-4-backend-verification). Performance, browser accessibility and recovery need separate evidence.

**Security log (NFR-14).** The `evms.audit` logger records successful and failed logins, registrations, denied access, role changes, and account edits and deletions. Entries contain user IDs and outcomes, not names, emails, passwords or tokens. They go to the server's log output. The application does not store them separately or set a retention period.

**External email notifications: Not Implemented in v1.0.1.** Registration and application status changes do not send email; no external provider is integrated.

## Deployment choices

The application runs locally with Waitress and MySQL 8.0. The repository includes Docker configuration; `Dockerfile.frontend` and `nginx.conf` support optional Nginx static serving and reverse proxying. Docker, Nginx, and cloud hosting are deployment options, not application requirements. Production TLS, host hardening, secrets management, and database network restrictions must be configured for the target environment.

**Automated backups: Not Implemented in v1.0.1.** No automated cloud backup service or application backup scheduler is configured. Backup and recovery require a separately configured operational process.

## Increment 2 API

The reservation examples below describe the original Pending-only increment. For current availability and capacity reductions, see [Increment 3 rules](#participation-rules-and-transactions).

Use same-origin paths from the browser. Send JSON objects with `Content-Type: application/json`. For protected requests, log in through `POST /api/auth/login` with `email` and `password`. Use the returned `access_token` in `Authorization: Bearer <access_token>`. Never include credentials or tokens in URLs or logs. On logout, call `POST /api/auth/logout` with the header and discard the token. The session supplies the actor ID. Never send ownership, status or generated fields.

| Requirement | Method and path | Access | Request | Success |
|---|---|---|---|---|
| FR-05 | `POST /api/events` | Event Organizer | All five editable fields | 201 organizer event |
| FR-06 | `PATCH /api/events/{event_id}` | Owning organizer | Nonempty subset of editable fields | 200 updated organizer event |
| FR-06 | `PATCH /api/events/{event_id}/cancel` | Owning organizer | Empty body or `{}` | 200 organizer event with `Cancelled` status |
| FR-07 | `GET /api/events` | Public | Optional `date`, `location` | 200 event list |
| FR-08 | `GET /api/events/search` | Public | Required `q`, optional `date`, `location` | 200 event list |
| FR-09 | `GET /api/events/{event_id}` | Public | Positive numeric ID in path | 200 public event |
| FR-10 | `POST /api/events/{event_id}/applications` | Volunteer | Empty body or `{}`, no query fields | 201 application |

### Organizer requests

Example creation body and 201 response, using illustrative IDs throughout.

```json
{"title":"Park cleanup","description":"Collect litter","event_date":"2032-05-12","location":"Amman","required_capacity":5}
```

```json
{"event_id":7,"title":"Park cleanup","description":"Collect litter","event_date":"2032-05-12","location":"Amman","required_capacity":5,"organizer_user_id":3,"status":"Open"}
```

Text must be nonblank. Title and location allow 150 and 255 characters respectively. Description allows 65,535 UTF-8 bytes. Use a valid MySQL calendar date in `YYYY-MM-DD` format and a positive unsigned 32-bit integer capacity. No future-date restriction applies.

For `PATCH /api/events/7`, send `{"location":"Irbid","required_capacity":4}`. The response has the same shape as creation with both changes applied. Omitted fields remain unchanged. A reduction below the number of Pending and Approved applications fails. To cancel, send `{}` to `PATCH /api/events/7/cancel`. The same event returns with `"status":"Cancelled"`. Repeating cancellation succeeds. Existing applications remain stored.

### Public reads

Examples are `GET /api/events?location=Irbid` and `GET /api/events/search?q=park&date=2032-05-12&location=Irbid`. URL-encode each value. Search matches literal substrings in title or description. The date must match exactly and location uses a substring match. Supplied filters combine with AND. Blank, repeated and unknown parameters are invalid. The search term allows up to 65,535 characters and location up to 255.

Both list routes return Open events with available places, ordered by date then ID. An empty result is `{"events":[]}`. Each Pending application reserves one place. For example, after one reservation the list contains this event.

```json
{"events":[{"event_id":7,"title":"Park cleanup","description":"Collect litter","event_date":"2032-05-12","location":"Irbid","required_capacity":4,"status":"Open","available_capacity":3}]}
```

`GET /api/events/7` returns the inner object directly. Public responses omit the organizer ID. Full and cancelled events remain viewable by ID with zero available places.

### Volunteer submission and errors

Send `{}` to `POST /api/events/7/applications`. Example 201 response for the reservation above.

```json
{"application_id":31,"volunteer_user_id":8,"event_id":7,"status":"Pending","submitted_at":"2032-05-01T14:30:00"}
```

MySQL generates the timestamp in a UTC session. The JSON string has no offset suffix. Interpret it as UTC; the events page converts it to the browser's local time. Keep date-only event values separate from timestamps.

Check HTTP status before rendering results. Failures use a JSON object such as `{"error":"event is full"}`. Handle 400 for invalid input, 401 for missing or invalid sessions, 403 for wrong role or ownership, 404 for missing events or unmatched paths, 409 for conflicts and 500 for unexpected failures. A stale availability display can lead to 409. Refresh details after writes or conflicts. Duplicate submissions, cancelled-event edits or submissions, and reductions below reserved places also return 409.

## Increment 2 design differences

As shown in the [class diagram source](../uml/class%20diagrams/CD%20Increment%202.puml) ([rendered PNG](../uml/class%20diagrams/rendered/CD%20Increment%202.png)), `EventExplorationController` handles browsing, searching, details and applications. Only `apply_for_event()` authenticates the Volunteer and delegates the transaction to `ApplicationService`. `EventController` handles organizer writes.

The original Increment 2 design used Pending-only reservations; the current implementation counts both Pending and Approved applications, as documented in the participation rules below. `Event.has_available_capacity(consumed_capacity)` accepts an explicit occupied-place count. The services and SQL implement the same comparison using current counts. The [event-first lock order](../src/database/README.md#reservation-integrity) and transactional readback add detail beyond the sequence diagrams.
## Increment 2 — Event Management & Exploration (`v0.2.0`)

Increment 2 covers **UC03 Event Management** and **UC04 Event Exploration**, implementing the design scope for **FR-05–FR-10**: Create Events, Edit & Cancel Events, Browse Events, Search Events, View Event Details, and Apply for Events. Its related non-functional requirements are **NFR-04, NFR-05, NFR-09, NFR-12, NFR-13, NFR-19, and NFR-21**. These address concurrent data integrity, safe errors, event capacity, role/ownership authorization, input validation, layered modularity, and automated critical-workflow tests.

The Increment 2 design extends the architecture with:

1. **Control Layer:** `EventController` handles `createEvent()`, `editEvent()`, and `cancelEvent()` for authenticated `EVENT_ORGANIZER` users. `EventExplorationController` handles `browseEvents()`, `searchEvents()`, `viewEventDetails()`, and `applyForEvent()`.
2. **Service Layer:** `EventService` validates event input and ownership, and provides event creation, editing, cancellation, and organizer event listing. `EventExplorationService` provides public browsing, searching, and detail retrieval. `ApplicationService` validates volunteer eligibility, duplicate applications, event status, and capacity before creating an application.
3. **Domain / Persistence:** `Event` has `EventStatus` values `Open` and `Cancelled`. In Increment 2, `EventApplication` has `ApplicationStatus` value `Pending`. The Increment 2 ERD extends the existing `Role`, `User`, and `UserSession` persistence with `Event` and `EventApplication` and enforces unique volunteer/event applications. In the current implementation, each Pending or Approved application reserves one place.

This section records the Increment 2 design and implementation history. The current backend API, MySQL persistence, and browser client are integrated. Optional Docker and Nginx deployment configuration is included in the repository. The diagram sources are:

- [C3 Increment 2 backend components source](../uml/C4%20diagrams/C3%20Increment%202.puml) ([rendered PNG](../uml/C4%20diagrams/rendered/C3%20Increment%202.png))
- [CD Increment 2 class diagram source](../uml/class%20diagrams/CD%20Increment%202.puml) ([rendered PNG](../uml/class%20diagrams/rendered/CD%20Increment%202.png))
- [ERD Increment 2 source](../uml/entity%20relationship%20diagrams/ERD%20Increment%202.puml) ([rendered PNG](../uml/entity%20relationship%20diagrams/rendered/ERD%20Increment%202.png))
- [UCD Increment 2 source](../uml/use%20case%20diagrams/UCD%20Increment%202.puml) ([rendered PNG](../uml/use%20case%20diagrams/rendered/UCD%20Increment%202.png))
- [UCD Overall Increment 2 source](../uml/use%20case%20diagrams/UCD%20Overall%20Increment%202.puml) ([rendered PNG](../uml/use%20case%20diagrams/rendered/UCD%20Overall%20Increment%202.png))
- [AD Increment 2 — Event Application source](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Application%29.puml) ([rendered PNG](../uml/activity%20diagrams/rendered/AD%20Increment%202%20%28Event%20Application%29.png))
- [AD Increment 2 — Event Browsing source](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Browsing%29.puml) ([rendered PNG](../uml/activity%20diagrams/rendered/AD%20Increment%202%20%28Event%20Browsing%29.png))
- [AD Increment 2 — Event Creation source](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Creation%29.puml) ([rendered PNG](../uml/activity%20diagrams/rendered/AD%20Increment%202%20%28Event%20Creation%29.png))
- [AD Increment 2 — Event Editing & Cancellation source](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Editing%20%26%20Cancellation%29.puml) ([rendered PNG](../uml/activity%20diagrams/rendered/AD%20Increment%202%20%28Event%20Editing%20%26%20Cancellation%29.png))
- [AD Increment 2 — Event Search source](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Search%29.puml) ([rendered PNG](../uml/activity%20diagrams/rendered/AD%20Increment%202%20%28Event%20Search%29.png))
- [AD Increment 2 — Event Viewing source](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Viewing%29.puml) ([rendered PNG](../uml/activity%20diagrams/rendered/AD%20Increment%202%20%28Event%20Viewing%29.png))
- [SD Increment 2 — App HL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28App%29%20HL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28App%29%20HL.png)) and [App LL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28App%29%20LL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28App%29%20LL.png))
- [SD Increment 2 — Browsing HL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Browsing%29%20HL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Browsing%29%20HL.png)) and [Browsing LL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Browsing%29%20LL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Browsing%29%20LL.png))
- [SD Increment 2 — Creation HL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Creation%29%20HL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Creation%29%20HL.png)) and [Creation LL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Creation%29%20LL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Creation%29%20LL.png))
- [SD Increment 2 — Editing & Cancellation HL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Editing%20%26%20Cancellation%29%20HL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Editing%20%26%20Cancellation%29%20HL.png)) and [Editing & Cancellation LL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Editing%20%26%20Cancellation%29%20LL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Editing%20%26%20Cancellation%29%20LL.png))
- [SD Increment 2 — Search HL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Search%29%20HL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Search%29%20HL.png)) and [Search LL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Search%29%20LL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Search%29%20LL.png))
- [SD Increment 2 — Viewing HL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Viewing%29%20HL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Viewing%29%20HL.png)) and [Viewing LL source](../uml/sequence%20diagrams/SD%20Increment%202%20%28Viewing%29%20LL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%202%20%28Viewing%29%20LL.png))

## Increment 3 API

The [WSGI routes](../src/backend/app.py) delegate to [controllers](../src/backend/controllers.py). Each controller authenticates the bearer token and enforces the role. Services check the actor again and use prepared SQL on the request connection.

| Workflow | Controller and service | Responsibility |
|---|---|---|
| Organizer event loading | `EventController` and [EventService](../src/backend/event_service.py) | `GET /api/organizer/events` returns the authenticated organizer's Open and Cancelled events ordered by event date and event ID. The service filters by session-derived `organizer_user_id`. |
| UC05 Application Management | `ApplicationController` and [ApplicationService](../src/backend/application_service.py) | Review owned events, decide applications and list personal statuses. FR-10 submission stays with `EventExplorationController`. |
| UC06 Participation Management | `TaskController` and [TaskService](../src/backend/task_service.py) | Assign tasks and list personal assignments. |
| UC06 Participation Management | `AttendanceController` and [AttendanceService](../src/backend/attendance_service.py) | Record attendance, replace hours and return a personal `VolunteerParticipationSummary`. |

The [browser event page](../src/frontend/events.html) and its [JavaScript controller](../src/frontend/events.js) request `GET /api/organizer/events` when an Organizer loads the page or changes the active session. They render the returned events in **Manage your events** and in the **Volunteer coordination** selector; create, edit and cancel responses keep the displayed list synchronized. The same page renders the Increment 3 Volunteer Workspace from the three `/api/me/*` reads and the Organizer Volunteer Coordination workflows for application decisions, task assignment, attendance and hours. Selecting an event loads its saved tasks and attendance.

Send `Authorization: Bearer <access_token>` on every request. Organizer routes require the Event Organizer role; event-specific operations also verify ownership. Only Volunteers can use `/api/me/*`. The session supplies the caller ID. A volunteer ID on an organizer request identifies the participant. IDs are positive unsigned 64-bit integers. These routes reject query parameters, nonempty GET bodies and extra write fields. Send writes as JSON objects.

| FR | Method and path | Role | Exact body example | Success |
|---|---|---|---|---|
| FR-05/FR-06 support | `GET /api/organizer/events` | Event Organizer | None | 200 `{"events":[…]}` with all owned Open and Cancelled events, ordered by date then ID |
| FR-11 | `GET /api/events/{event_id}/applications` | Organizer | None | 200 `{"applications":[…]}` with application fields plus `full_name`, oldest first |
| FR-12 | `PATCH /api/applications/{application_id}/decision` | Organizer | `{"decision":"Approved"}` or `{"decision":"Rejected"}` | 200 application |
| FR-13 | `GET /api/me/applications` | Volunteer | None | 200 `{"applications":[…]}` with `application_id`, `event_id`, `title`, `event_date`, `status`, `submitted_at`, newest first |
| FR-14 | `POST /api/events/{event_id}/tasks` | Organizer | `{"volunteer_user_id":8,"task_name":"Setup","task_description":"Arrange chairs"}` | 201 task |
| FR-14 | `GET /api/events/{event_id}/tasks` | Organizer | None | 200 `{"tasks":[…]}` with task fields plus `full_name` |
| FR-15 | `GET /api/me/tasks` | Volunteer | None | 200 `{"tasks":[…]}` with task fields except `volunteer_user_id` |
| FR-16 | `PUT /api/events/{event_id}/attendance/{volunteer_id}` | Organizer | `{"attendance_status":"Present"}` or `{"attendance_status":"Absent"}` | 200 attendance on create, update or repeat |
| FR-16/FR-17 | `GET /api/events/{event_id}/attendance` | Organizer | None | 200 `{"attendance_records":[…]}` with attendance fields plus `full_name` |
| FR-17 | `PATCH /api/events/{event_id}/attendance/{volunteer_id}/hours` | Organizer | `{"hours":"2.75"}` or `{"hours":2.75}` | 200 attendance plus `total_hours` |
| FR-18 | `GET /api/me/attendance` | Volunteer | None | 200 `{"attendance_records":[…],"total_hours":"2.75"}` with attendance fields except `volunteer_user_id` |

In the table, `…` denotes list items. The examples below show the full application, task and attendance objects in order. Each write returns a single object.

```json
[
  {"application_id":31,"volunteer_user_id":8,"event_id":7,"status":"Approved","submitted_at":"2032-05-01T14:30:00"},
  {"task_assignment_id":11,"event_id":7,"volunteer_user_id":8,"task_name":"Setup","task_description":"Arrange chairs"},
  {"attendance_id":12,"event_id":7,"volunteer_user_id":8,"attendance_status":"Present","hours":"2.75"}
]
```

Application lists break submission-time ties by application ID in the same direction. Tasks and attendance sort by event ID then record ID ascending. Empty collections return 200 with `[]`. Empty history returns `{"attendance_records":[],"total_hours":"0.00"}`. Dates and timestamps use ISO format. Hours and totals are two-decimal strings.

Errors use `{"error":"message"}`. Expect 400 for invalid input, 401 for missing or invalid sessions, 403 for role or ownership failures and 500 for sanitized persistence failures. Missing events or applications on organizer lookup and missing attendance on FR-17 return 404. FR-12 returns 409 for a non-Pending decision, exhausted approval capacity or a failed conditional update. FR-14, FR-16 and FR-17 return 409 without same-event approval.

### Participation rules and transactions

- **Capacity.** Pending and Approved each occupy one place for browsing, search, details, submission and capacity reductions. Rejection releases the place. A volunteer can apply once per event across all statuses. Only Pending applications can change. Approval requires fewer Approved volunteers than required capacity and converts the reservation in place. Rejection skips the capacity check. The conditional update must affect one owned Pending row.
- **Eligibility.** Organizers can assign multiple tasks and record participation only for volunteers Approved for that event. Trimmed task fields must be nonblank. Names allow 150 characters and descriptions allow 65,535 UTF-8 bytes.
- **Independent updates.** FR-16 inserts or updates one row per event and volunteer. New rows default to `0.00` hours. Status changes preserve hours. FR-17 requires that row and replaces only hours, preserving ID and status. JSON fractions parse directly as Decimal. Decimal strings and numbers must be finite, non-negative and fit `DECIMAL(5,2)` (0–999.99, at most two decimal places). Booleans and excess precision are rejected.
- **Concurrency.** Writers lock the event first, then check current applications. FR-17 locks the shared volunteer row before individual attendance and the locking SUM, serializing cross-event hours writes for that person. Writes commit on success and roll back on failure.
- **Totals.** `calculate_total_hours` is internal. FR-17 sums the volunteer’s current hours in MySQL. FR-18 sums the exact records from one volunteer-scoped read with Decimal, avoiding a second query that could observe a newer commit. This differs from the [LL sequence source](../uml/sequence%20diagrams/SD%20Increment%203%20%28Attendance%20and%20Volunteer%20Hours%29%20LL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%203%20%28Attendance%20and%20Volunteer%20Hours%29%20LL.png)). Totals are computed on demand and can exceed 999.99.

### Implementation notes and limitations

All valid stored attendance hours count, including Absent records. Cancellation blocks new applications; no additional participation restriction applies. Although `src/backend/models.py` defines an optional in-memory `Task.status`, task status is not persisted or exposed: the `task_assignments` table has no status column, the API endpoints omit it, and no `update_status()` operation exists. The `Attendance` model includes a recording-time value that is not exposed by the API or persisted in the attendance table.

The [reference SQL](../src/database/operations.sql) documents current operations, including FR-19 and FR-21 on-demand aggregates. Increment 3 browser workflows are implemented. The account page requests platform statistics for FR-21; the event page requests owner-scoped event statistics for FR-19. See [verification](testing.md#final-integration-verification).

## Increment 4 API and reporting

`AnalyticsController` authenticates report requests and delegates to `AnalyticsService`. The service repeats role checks, validates date bounds, verifies organizer ownership, and reads prepared aggregate queries. `Report`, `EventStatisticsReport`, `PlatformStatisticsReport`, and `ReportType` represent results generated on demand; no report table or cached counters are added. Volunteer hours serialize as two-decimal strings in JSON.

| Requirement | Method and path | Access | Query parameters | Success |
|---|---|---|---|---|
| FR-19 | `GET /api/organizer/events/{event_id}/statistics` | Owning Event Organizer | None | 200 event ID, application status totals, attendance totals, volunteer hours |
| FR-21 | `GET /api/admin/statistics` | Administrator | Optional `start_date=YYYY-MM-DD`, `end_date=YYYY-MM-DD` | 200 platform totals; event-related metrics use inclusive event-date bounds |

Missing events return 404, wrong roles or event ownership return 403, and malformed or reversed dates return 400. User counts remain platform-wide when event-date bounds are supplied; application and attendance metrics follow the related event date.

The [Increment 4 C3 source](../uml/C4%20diagrams/C3%20Increment%204.puml) ([rendered PNG](../uml/C4%20diagrams/rendered/C3%20Increment%204.png)), [class diagram source](../uml/class%20diagrams/CD%20Increment%204.puml) ([rendered PNG](../uml/class%20diagrams/rendered/CD%20Increment%204.png)), [ERD source](../uml/entity%20relationship%20diagrams/ERD%20Increment%204.puml) ([rendered PNG](../uml/entity%20relationship%20diagrams/rendered/ERD%20Increment%204.png)), [use case diagram source](../uml/use%20case%20diagrams/UCD%20Increment%204.puml) ([rendered PNG](../uml/use%20case%20diagrams/rendered/UCD%20Increment%204.png)), and [high-level statistics sequence source](../uml/sequence%20diagrams/SD%20Increment%204%20%28Statistics%20and%20Analytics%29%20HL.puml) ([rendered PNG](../uml/sequence%20diagrams/rendered/SD%20Increment%204%20%28Statistics%20and%20Analytics%29%20HL.png)) document the design. Participation and platform activity diagrams are also under `uml/activity diagrams/`.

## Integrated statistics frontends

The Administrator account page sends optional `start_date` and `end_date` values to `GET /api/admin/statistics` and renders returned platform counts and volunteer hours. The Organizer workspace requests `GET /api/organizer/events/{event_id}/statistics` for its selected owned event and renders application statuses, attendance counts and volunteer hours. Both requests use the shared bearer token and existing same-origin JSON API adapter; the backend continues to enforce role and ownership checks. Browser and live MySQL verification are tracked in [testing](testing.md#final-integration-verification).


## Diagram sources and rendering

Architecture diagram sources and available rendered PNGs for this release:

- C1: [Increment 1 source](../uml/C4%20diagrams/C1%20Increment%201.puml) ([PNG](../uml/C4%20diagrams/rendered/C1%20Increment%201.png)); [Final source](../uml/C4%20diagrams/C1%20Final.puml) ([PNG](../uml/C4%20diagrams/rendered/C1%20Final.png))
- C2: [Increment 1 source](../uml/C4%20diagrams/C2%20Increment%201.puml) ([PNG](../uml/C4%20diagrams/rendered/C2%20Increment%201.png)); [Final source](../uml/C4%20diagrams/C2%20Final.puml) ([PNG](../uml/C4%20diagrams/rendered/C2%20Final.png))
- C3: [Increment 1 source](../uml/C4%20diagrams/C3%20Increment%201.puml) ([PNG](../uml/C4%20diagrams/rendered/C3%20Increment%201.png)); [Increment 2 source](../uml/C4%20diagrams/C3%20Increment%202.puml) ([PNG](../uml/C4%20diagrams/rendered/C3%20Increment%202.png)); [Increment 3 source](../uml/C4%20diagrams/C3%20Increment%203.puml) ([PNG](../uml/C4%20diagrams/rendered/C3%20Increment%203.png)); [Increment 4 source](../uml/C4%20diagrams/C3%20Increment%204.puml) ([PNG](../uml/C4%20diagrams/rendered/C3%20Increment%204.png))
- Deployment: [Early Plan source](../uml/deployment%20diagram/deployment.puml) ([PNG](../uml/deployment%20diagram/rendered/deployment.png)); [Final source](../uml/deployment%20diagram/deployment%20Final.puml) ([PNG](../uml/deployment%20diagram/rendered/deployment%20Final.png))
- Class diagrams: [Increment 1 source](../uml/class%20diagrams/CD%20Increment%201.puml) ([PNG](../uml/class%20diagrams/rendered/CD%20Increment%201.png)); [Increment 2 source](../uml/class%20diagrams/CD%20Increment%202.puml) ([PNG](../uml/class%20diagrams/rendered/CD%20Increment%202.png)); [Increment 3 source](../uml/class%20diagrams/CD%20Increment%203.puml) ([PNG](../uml/class%20diagrams/rendered/CD%20Increment%203.png)); [Increment 4 source](../uml/class%20diagrams/CD%20Increment%204.puml) ([PNG](../uml/class%20diagrams/rendered/CD%20Increment%204.png))

PlantUML sources and renders use the repository's current folders: `uml/C4 diagrams/`, `uml/class diagrams/`, `uml/deployment diagram/`, `uml/sequence diagrams/`, `uml/use case diagrams/`, `uml/activity diagrams/`, and `uml/entity relationship diagrams/`. Generated PNGs are stored in each folder's `rendered/` subdirectory.

From the repository root, with Java and `plantuml.jar` available, render each source into its folder's `rendered/` directory. Process sources individually so repeated internal identifiers cannot overwrite one another. PlantUML names output from the `@startuml` identifier when present, so the command renames each generated image to match its source basename.

```powershell
$diagramFolders = @(
  "uml/C4 diagrams",
  "uml/class diagrams",
  "uml/deployment diagram",
  "uml/sequence diagrams",
  "uml/use case diagrams",
  "uml/activity diagrams",
  "uml/entity relationship diagrams"
)

foreach ($folder in $diagramFolders) {
  $rendered = (Resolve-Path (Join-Path $folder "rendered")).Path
  Get-ChildItem -LiteralPath $folder -Filter "*.puml" -File | ForEach-Object {
    $source = $_
    $line = Get-Content -LiteralPath $source.FullName -TotalCount 1
    $generatedBase = $source.BaseName
    if ($line -match '^\s*@startuml\s+"([^"]+)"') {
      $generatedBase = $Matches[1]
    } elseif ($line -match '^\s*@startuml\s+(\S+)') {
      $generatedBase = $Matches[1]
    }

    java -jar plantuml.jar -tpng -o $rendered $source.FullName
    if ($LASTEXITCODE -ne 0) { throw "PlantUML failed for $($source.FullName)" }

    $generated = Join-Path $rendered "$generatedBase.png"
    $expected = Join-Path $rendered "$($source.BaseName).png"
    if ($generated -ne $expected) {
      Move-Item -LiteralPath $generated -Destination $expected -Force
    }
  }
}
```

The generated PNGs are diagram renders, not evidence of working application behavior.
