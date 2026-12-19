# System Architecture — Increment 1 (v0.1.0-design)

## Scope and technology

The planned stack is React, Python, and MySQL. The current Increment 1 implementation includes a static HTML/CSS/JavaScript browser client at `src/frontend/index.html` and a Python standard-library WSGI JSON API at `src/backend/app.py`. The repository has no frontend dependency manifest/build system and does not configure a DB-API connection factory or select a MySQL driver, so full local database-backed operation requires deployment configuration.

Increment 1 covers **UC01 User Account & Authentication**, **UC02 User Management & RBAC**, and the persistence entities in the Increment 1 ERD: `Role`, `User`, and `UserSession`. Each user has one role; a user may have zero or more persisted sessions. UC03–UC07 are deferred across Increments 2–4 (`v0.2.0`–`v0.4.0`): Events & Exploration; Applications, Tasks & Attendance; and Statistics & Analytics.

## Simplified architectural structure

1. **Presentation / Boundary (static browser UI):** `src/frontend/index.html` provides registration, login/logout, and administrator user-management screens. It calls same-origin JSON API routes with `fetch`; HTTPS is required when deployed beyond local development.
2. **Control Layer:** `AuthController` handles `register()`, `login()`, and `logout()`. `AdminUserController` handles administrator-only `viewUsers()` and `assignRole()` operations.
3. **Domain / Entity Layer:** `User` holds `id`, `name`, `email`, `passwordHash`, and one role reference; its helper methods are `verifyPassword()` and `hasRole()`. `Role` defines the three supported roles. `UserSession` represents a user's persisted authentication session.
4. **Persistence (MySQL):** Stores `roles`, `users`, and `user_sessions`. The user table has a unique email and salted one-way `password_hash`; each user references exactly one role. Session rows store a unique token hash and creation, expiry, and revocation timestamps.

## Registration, roles, and persisted sessions

Public registration accepts a name, email, and password. The backend validates and sanitizes the input, enforces valid unique email, hashes the password using a salted one-way algorithm (NFR-10), and always assigns `VOLUNTEER`. It ignores or rejects any client-supplied role. Plaintext passwords are never stored.

`AuthController.login()` verifies the password hash and establishes a persisted `UserSession`. The database stores the token hash rather than the bearer token, together with creation, expiry, and revocation timestamps. Requests are authenticated against a non-revoked, unexpired session. `AuthController.logout()` revokes the active session. The ERD does not define the token format or how the token hash is generated; those details must be selected during backend design.

The first Administrator is created manually through a guarded one-time setup, never through public registration. Setup requires protected one-time authorization, refuses to run if an Administrator already exists, serializes concurrent attempts, and consumes the authorization. Thereafter, only an authenticated Administrator may call `AdminUserController.assignRole()`. The backend validates the requested value against `UserRole` and uses `User.hasRole()` for RBAC checks (FR-04, NFR-12). Public registration cannot grant Administrator or Event Organizer privileges.

## Persistence and security

The `roles` table contains the three supported roles. The `users` table has a primary key, unique `email`, required `password_hash`, required role foreign key, and creation/update timestamps. The `user_sessions` table belongs to one user and stores a unique token hash with creation, expiry, and optional revocation timestamps. MySQL access is limited to the backend and uses parameterized statements. HTTPS/TLS protects data in transit; appropriate encryption or access controls protect data at rest (NFR-11).

Use safe user-facing errors without exposing internal details (NFR-05), validate and sanitize inputs (NFR-13), record security-relevant events without passwords or authentication secrets (NFR-14, NFR-20), and collect only necessary account data (NFR-15). Responsive UI, consistent navigation, and field-level validation feedback are required (NFR-16–NFR-18). The login performance target (NFR-01) and automated auth/RBAC tests (NFR-21) require verification when implementation exists. Backup and recovery constraints (NFR-02, NFR-03) are operational requirements and do not add tables to the Increment 1 account model.

Email Service notifications, including registration verification and application status messages, are deferred to later increments; email is not part of Increment 1 account registration. Provider selection and configuration remain future integration decisions.

## Increment 2 — Event Management & Exploration (`v0.2.0-design`)

Increment 2 covers **UC03 Event Management** and **UC04 Event Exploration**, implementing the design scope for **FR-05–FR-10**: Create Events, Edit & Cancel Events, Browse Events, Search Events, View Event Details, and Apply for Events. Its related non-functional requirements are **NFR-04, NFR-05, NFR-09, NFR-12, NFR-13, NFR-19, and NFR-21**. These address concurrent data integrity, safe errors, event capacity, role/ownership authorization, input validation, layered modularity, and automated critical-workflow tests.

The Increment 2 design extends the architecture with:

1. **Control Layer:** `EventController` handles `createEvent()`, `editEvent()`, and `cancelEvent()` for authenticated `EVENT_ORGANIZER` users. `EventExplorationController` handles `browseEvents()`, `searchEvents()`, `viewEventDetails()`, and `applyForEvent()`.
2. **Service Layer:** `EventService` validates event input and ownership, and provides event creation, editing, cancellation, browsing, searching, and detail retrieval. `ApplicationService` validates volunteer eligibility, duplicate applications, event status, and capacity before creating an application.
3. **Domain / Persistence:** `Event` has `EventStatus` values `Open` and `Cancelled`. `EventApplication` has `ApplicationStatus` value `Pending`. The Increment 2 ERD extends the existing `Role`, `User`, and `UserSession` persistence with `Event` and `EventApplication`; it enforces unique volunteer/event applications and documents that the policy for counting Pending applications toward capacity remains unspecified.

This is the `v0.2.0-design` architecture; Increment 2 backend implementation and its tests are not part of the current `src/` codebase. The diagram sources are:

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

- **Increment 2 (`v0.2.0-design` / `v0.2.0`):** Event Management & Exploration (UC03, UC04; FR-05–FR-10).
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
