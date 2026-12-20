# System Architecture — Increments 1 and 2

## Scope and technology

The browser client includes the Increment 1 account interface and the Increment 2 event interface in `src/frontend/events.html`, `events.css`, and `events.js`. The [WSGI application](../src/backend/app.py) serves these assets and implements UC01–UC04 with Python and MySQL. React remains a planned client technology. [Local setup](../README.md#running-the-backend-locally) uses the pinned MySQL connector.

Increment 1 covers accounts, authentication and role management. Increment 2 adds organizer event management (UC03) and public discovery with authenticated volunteer submission (UC04). The Increment 2 browser workflows are integrated and locally verified.

## Simplified architectural structure

1. **Presentation / Boundary (static browser UI):** `src/frontend/index.html` provides registration, login/logout, and administrator user-management screens. It calls same-origin JSON API routes with `fetch`; HTTPS is required when deployed beyond local development.
2. **Control Layer:** `AuthController` handles `register()`, `login()`, and `logout()`. `AdminUserController` handles administrator-only `viewUsers()` and `assignRole()` operations.
3. **Domain / Entity Layer:** `User` holds `id`, `name`, `email`, `passwordHash`, and one role reference; its helper methods are `verifyPassword()` and `hasRole()`. `Role` defines the three supported roles. `UserSession` represents a user's persisted authentication session.
4. **Persistence (MySQL):** [run_server.py](../src/backend/run_server.py) opens a connection per API request. Services use prepared statements. [Database documentation](../src/database/README.md) covers the five tables, indexes and reservation transaction.

## Registration, roles, and persisted sessions

Public registration accepts a name, email, and password. The backend validates and sanitizes the input, enforces valid unique email, hashes the password using a salted one-way algorithm (NFR-10), and always assigns `VOLUNTEER`. It ignores or rejects any client-supplied role. Plaintext passwords are never stored.

`AuthController.login()` verifies the password hash and establishes a persisted session with a default 12-hour lifetime. MySQL stores a SHA-256 token digest, expiry and optional revocation time. Each protected request resolves the current user and role from an active session. Logout revokes the token.

Public signup cannot grant Administrator or Event Organizer privileges. Use the [initial administrator helper](../src/backend/bootstrap_admin.py) only through a controlled setup process. An authenticated Administrator can assign the Event Organizer role to a registered user through the existing role-management API. The backend checks the role against `UserRole` and enforces access through `User.has_role()`.

## Persistence and security

The backend uses parameterized MySQL statements. Deployment still requires verified transport security, appropriate storage access controls and protection of database credentials (NFR-11).

Automated tests exercise input validation, safe database errors, access control and concurrency. See [verification scope](testing.md#increment-2-verification). Performance, audit and operational logging, browser accessibility, backup and recovery require separate evidence.

Email Service notifications, including registration verification and application status messages, are deferred to later increments; email is not part of Increment 1 account registration. Provider selection and configuration remain future integration decisions.

## Increment 2 API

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

For `PATCH /api/events/7`, send `{"location":"Irbid","required_capacity":4}`. The response has the same shape as creation with both changes applied. Omitted fields remain unchanged. A reduction below existing Pending reservations fails. To cancel, send `{}` to `PATCH /api/events/7/cancel`. The same event returns with `"status":"Cancelled"`. Repeating cancellation succeeds. Existing applications remain stored.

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

MySQL generates the timestamp in a UTC session. The JSON string has no offset suffix. Interpret it as UTC and keep date-only event values separate from timestamps.

Check HTTP status before rendering results. Failures use a JSON object such as `{"error":"event is full"}`. Handle 400 for invalid input, 401 for missing or invalid sessions, 403 for wrong role or ownership, 404 for missing events or unmatched paths, 409 for conflicts and 500 for unexpected failures. A stale availability display can lead to 409. Refresh details after writes or conflicts. Duplicate submissions, cancelled-event edits or submissions, and reductions below reserved places also return 409.

## Increment 2 design differences

As shown in the [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), `EventExplorationController` handles browsing, searching, details and applications. Only `apply_for_event()` authenticates the Volunteer and delegates the transaction to `ApplicationService`. `EventController` handles organizer writes.

The approved Pending reservation rule resolves an open question in the [ERD](../uml/entity%20relationship%20diagrams/ERD%20Increment%202.puml). `Event.has_available_capacity(consumed_capacity)` accepts an explicit occupied-place count. The services and SQL implement the same comparison using current counts. The [event-first lock order](../src/database/README.md#reservation-integrity) and transactional readback add detail beyond the sequence diagrams.
## Increment 2 — Event Management & Exploration (`v0.2.0`)

Increment 2 covers **UC03 Event Management** and **UC04 Event Exploration**, implementing the design scope for **FR-05–FR-10**: Create Events, Edit & Cancel Events, Browse Events, Search Events, View Event Details, and Apply for Events. Its related non-functional requirements are **NFR-04, NFR-05, NFR-09, NFR-12, NFR-13, NFR-19, and NFR-21**. These address concurrent data integrity, safe errors, event capacity, role/ownership authorization, input validation, layered modularity, and automated critical-workflow tests.

The Increment 2 design extends the architecture with:

1. **Control Layer:** `EventController` handles `createEvent()`, `editEvent()`, and `cancelEvent()` for authenticated `EVENT_ORGANIZER` users. `EventExplorationController` handles `browseEvents()`, `searchEvents()`, `viewEventDetails()`, and `applyForEvent()`.
2. **Service Layer:** `EventService` validates event input and ownership, and provides event creation, editing, cancellation, browsing, searching, and detail retrieval. `ApplicationService` validates volunteer eligibility, duplicate applications, event status, and capacity before creating an application.
3. **Domain / Persistence:** `Event` has `EventStatus` values `Open` and `Cancelled`. In Increment 2, `EventApplication` has `ApplicationStatus` value `Pending`. The Increment 2 ERD extends the existing `Role`, `User`, and `UserSession` persistence with `Event` and `EventApplication` and enforces unique volunteer/event applications. The implemented capacity policy counts each Pending application as one reserved place.

This section records the Increment 2 design and implementation. The backend API, MySQL persistence, browser client, automated tests, and local browser verification are complete. Production deployment remains separate. The diagram sources are:

- [C3 Increment 2 backend components](../uml/C4%20diagrams/C3%20Increment%202.puml)
- [CD Increment 2 class diagram](../uml/class%20diagrams/CD%20Increment%202.puml)
- [ERD Increment 2](../uml/entity%20relationship%20diagrams/ERD%20Increment%202.puml)
- [UCD Increment 2](../uml/use%20case%20diagrams/UCD%20Increment%202.puml)
- [UCD Overall Increment 2](../uml/use%20case%20diagrams/UCD%20Overall%20Increment%202.puml)
- [AD Increment 2 — Event Application](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Application%29.puml)
- [AD Increment 2 — Event Browsing](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Browsing%29.puml)
- [AD Increment 2 — Event Creation](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Creation%29.puml)
- [AD Increment 2 — Event Editing & Cancellation](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Editing%20%26%20Cancellation%29.puml)
- [AD Increment 2 — Event Search](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Search%29.puml)
- [AD Increment 2 — Event Viewing](../uml/activity%20diagrams/AD%20Increment%202%20%28Event%20Viewing%29.puml)
- [SD Increment 2 — App HL](../uml/sequence%20diagrams/SD%20Increment%202%20%28App%29%20HL.puml) and [App LL](../uml/sequence%20diagrams/SD%20Increment%202%20%28App%29%20LL.puml)
- [SD Increment 2 — Browsing HL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Browsing%29%20HL.puml) and [Browsing LL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Browsing%29%20LL.puml)
- [SD Increment 2 — Creation HL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Creation%29%20HL.puml) and [Creation LL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Creation%29%20LL.puml)
- [SD Increment 2 — Editing & Cancellation HL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Editing%20%26%20Cancellation%29%20HL.puml) and [Editing & Cancellation LL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Editing%20%26%20Cancellation%29%20LL.puml)
- [SD Increment 2 — Search HL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Search%29%20HL.puml) and [Search LL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Search%29%20LL.puml)
- [SD Increment 2 — Viewing HL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Viewing%29%20HL.puml) and [Viewing LL](../uml/sequence%20diagrams/SD%20Increment%202%20%28Viewing%29%20LL.puml)

## Later-increment boundary

- **Increment 3 (`v0.3.0-design` / `v0.3.0`):** Applications, Tasks & Attendance (UC05, UC06; FR-11–FR-18).
- **Increment 4 (`v0.4.0-design` / `v0.4.0`):** Statistics & Analytics (UC07; FR-19, FR-21).

## Diagram sources and rendering

Finalized Increment 1 PlantUML sources:

- `uml/use_case.puml`
- `uml/class_diagram.puml`
- `uml/sequence-diagrams/SD01_High_Level_UC01_Auth.puml`
- `uml/sequence-diagrams/SD02_High_Level_UC02_UserManagement.puml`
- `uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml`
- `uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml`
- `uml/activity-diagrams/AD_Increment1_Combined.puml`
- `uml/erd_increment1.puml`

From the repository root, with Java and `plantuml.jar` available, render all finalized Increment 1 diagrams into `uml/rendered/` with one command:

```powershell
java -jar plantuml.jar -tpng -o rendered uml/use_case.puml uml/class_diagram.puml uml/sequence-diagrams/SD01_High_Level_UC01_Auth.puml uml/sequence-diagrams/SD02_High_Level_UC02_UserManagement.puml uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml uml/activity-diagrams/AD_Increment1_Combined.puml uml/erd_increment1.puml
```

The generated PNGs are diagram renders, not evidence of working application behavior.
