# Event & Volunteer Management System — Project Report

**Software Engineering (CS13477)**  
**Group 8**  
**Instructor:** Samer ElKababji  
**Case study:** Event & Volunteer Management System

> All 21 functional requirements are implemented and were checked in a local browser against the Python API and MySQL. The two email notifications in FR-01 and FR-12 are the exception and are not implemented. The automated suite has 276 tests: 246 offline tests and 30 MySQL tests, all passing. The application is hosted at <https://gp08-event-and-volunteer-management.onrender.com/>.

## 1. Project Overview

### Problem and purpose

Community and institutional events often coordinate event details, volunteer sign-ups, assignments, attendance, and hours through separate spreadsheets, forms, and messaging channels. The project provides a central web application for event organizers, volunteers, and administrators to manage these activities and their records.

### Objectives and expected outcome

The final outcome is a role-aware web system that supports the workflow from publishing events and receiving applications through decisions, task assignment, attendance recording, volunteer-hour totals, and participation reporting. The project objectives are to centralize records, enforce role and event-capacity rules, provide an auditable basis for volunteer participation, and develop the system in traceable increments.

### Scope

The backend covers account management, event management, exploration, volunteer participation and reporting. The browser client supports account, event, participation and statistics flows. The Administrator page requests platform metrics with optional date filters, and the Organizer page requests participation statistics for its selected event. The cumulative MySQL schema supports FR-19/FR-21 aggregates without report tables.

The stack is HTML, CSS and JavaScript without a framework, a Python WSGI backend served by Waitress, and MySQL 8. Git, GitHub and PlantUML support development.

## 2. Requirements Analysis

The requirements source of truth is [`requirements.md`](requirements.md), which defines FR-01 through FR-21 and NFR-01 through NFR-25 (with the source's scalability labels `NFR-6` and `NFR-7`). The four-increment mapping and implementation status are maintained in the [traceability matrix](traceability_matrix.md).

### Functional requirements

| Area | Requirement IDs | Required capability | Current status |
|---|---|---|---|
| Accounts and access | FR-01–FR-04, FR-20 | Register, log in/out, manage roles and accounts, enforce role-based access | Implemented, except registration email. Manually verified end to end in the local browser against the WSGI API and XAMPP MySQL as part of `v1.0.0` |
| Events and exploration | FR-05–FR-10 | Create/edit/cancel, browse/search/view, apply | Manually verified end to end in the local browser against the WSGI API and XAMPP MySQL as part of `v1.0.0` |
| Applications | FR-11–FR-13 | View applications, approve/reject, check status | Implemented, except decision email. Manually verified end to end in the local browser against the WSGI API and XAMPP MySQL as part of `v1.0.0` |
| Tasks and participation | FR-14–FR-18 | Assign/view tasks, record attendance, calculate/view hours | Manually verified end to end in the local browser against the WSGI API and XAMPP MySQL as part of `v1.0.0` |
| Statistics | FR-19, FR-21 | Event participation and platform summaries | Both statistics views manually verified against local WSGI and XAMPP MySQL: FR-19 on `events.html`; FR-21 on `index.html` |

Manual local browser end-to-end verification covers all four increments and FR-01–FR-21 using `http://127.0.0.1:8000/` with the XAMPP database `event_volunteer_management`. Automated unittest results are recorded separately in [Testing and Validation](#8-testing-and-validation).

### Non-functional requirements

The source specifies the following constraints; these are requirements, not verified deployment properties:

| Requirement IDs | Concern |
|---|---|
| NFR-01 | 95% of specified requests complete within 3 seconds, excluding external-service waits |
| NFR-02 / NFR-03 | Daily backup with at least 30-day retention / recovery within 4 hours after declared incident |
| NFR-04 / NFR-05 | Concurrent data integrity / safe user-facing errors |
| NFR-6 / NFR-7 / NFR-8 / NFR-9 | Concurrent and data capacity / horizontal scaling / event capacity enforcement |
| NFR-10–NFR-15 | Password hashing, TLS and protection at rest, authorization, input security, audit, data minimization |
| NFR-16–NFR-18 | Responsive interface from 320px, consistency, field-level validation guidance |
| NFR-19–NFR-22 | Modular separation, operational logging, critical workflow tests, technical documentation |
| NFR-23–NFR-25 | Modern browser support, deployment/data portability, consistent time-zone handling |

The [traceability matrix](traceability_matrix.md#nfr-gaps-in-v101) lists the requirements that are not implemented (NFR-02 and NFR-03), partly implemented, or not yet measured.

### Actors and responsibilities

- **Volunteer:** register, authenticate, discover events, apply, view application decisions and assigned tasks, and review attendance and hours.
- **Event Organizer:** manage owned events, process applications, assign tasks to approved volunteers, record attendance/hours, and view statistics for owned events.
- **Administrator:** manage user accounts and roles, oversee activity, and view platform statistics.
- **External services / operations:** an Email Service and offsite backup storage appear in requirements/design material. Provider, configuration, operational owner, and deployed integration are not documented as implemented. No initiating human actor is specified for backup/recovery.

### Business rules

Registration assigns Volunteer. Administrators manage role assignments. Accounts with events or participation records cannot be deleted. Organizers can edit or cancel only their own events. Each Pending or Approved application takes one place. Volunteers may apply once to an Open event with remaining capacity. Cancellation preserves submissions. Approval keeps the reservation and rejection releases it. All statuses prevent reapplication. Tasks, attendance and hours require same-event approval and organizer ownership.

## 3. System Architecture

### Approach and responsibilities

The system has three tiers: a browser client, a Python backend and a MySQL database. The client presents a workflow for each role and sends JSON requests. Python handles validation, authentication, authorization, business rules and data access. MySQL stores the records, and only the backend connects to it.

[run_server.py](../src/backend/run_server.py) serves the WSGI API and the web pages. [database.py](../src/backend/database.py) provides MySQL connections and prepared cursors. See the [local setup](../README.md#running-the-backend-locally).

### External integrations and deployment view

The application runs on Render as one Python service that serves both the pages and the API, with a separate MySQL service. Render provides HTTPS. Docker Compose instead runs three containers locally: MySQL, the Python backend and an Nginx frontend. In the final deployment diagram, Nginx is therefore marked as optional.

Email and cloud backup are part of the original design but are not implemented, and no provider has been chosen. Horizontal scaling and recovery have not been tested.


### C4 diagrams

The final C1 diagram shows the users and the system. The final C2 diagram shows the browser client, backend and database. The C3 diagrams show how the backend components grew from Increment 1 to Increment 4. Sources and earlier versions are under [`uml/`](../uml/).

![C1 System Context — Final](../uml/C4%20diagrams/rendered/C1%20Final.png)

![C2 Container — Final](../uml/C4%20diagrams/rendered/C2%20Final.png)

![C3 Component — Increment 1](../uml/C4%20diagrams/rendered/C3%20Increment%201.png)

![C3 Component — Increment 4](../uml/C4%20diagrams/rendered/C3%20Increment%204.png)

![Final deployment view](../uml/deployment%20diagram/rendered/deployment%20Final.png)

### Architectural decisions and open issues

- Accounts reference role records. Persisted sessions use SHA-256 token digests, expiry and revocation.
- The [design comparison](architecture.md#increment-2-design-differences) explains how the exploration controller handles public reads and authenticated submissions, along with the approved reservation policy and transaction locking.
- Session cleanup, log retention, and email and backup providers still need decisions.

## 4. System Design and UML

PlantUML editable sources and their PNG renders are under `uml/`. Diagrams communicate design intent and support implementation by defining actors, workflows, responsibilities, and persisted relationships.

### Use cases and descriptions

[`docs/use_case_descriptions.md`](use_case_descriptions.md) provides textual scenarios, preconditions, outcomes, alternate/exception flows, and requirement links for UC01–UC07 and the operational backup/recovery scenarios OPS-01/OPS-02. Sources and renders for all increments are in `uml/use case diagrams/`. UC01/UC02 cover accounts and access; UC03/UC04 cover event management/exploration; UC05/UC06 cover applications and participation; UC07 covers statistics.

![Increment 1 Use Case Diagram](../uml/use%20case%20diagrams/rendered/UCD%20Increment%201.png)

![Increment 2 Use Case Diagram](../uml/use%20case%20diagrams/rendered/UCD%20Increment%202.png)

![Increment 4 Use Case Diagram](../uml/use%20case%20diagrams/rendered/UCD%20Increment%204.png)

![Overall System Use Case Diagram](../uml/use%20case%20diagrams/rendered/UCD%20Overall%20Increment%204.png)

### Activity diagrams

The Increment 1 activity diagram at [`AD Increment 1.png`](../uml/activity%20diagrams/rendered/AD%20Increment%201.png) and its `.puml` source show authentication and role-management actions across user/system steps. It clarifies decisions and control flow for registration/login/logout and privileged account management.

![Increment 1 Activity Diagram](../uml/activity%20diagrams/rendered/AD%20Increment%201.png)

![Event Participation Statistics Activity Diagram](../uml/activity%20diagrams/rendered/AD%20Increment%204%20%28Participation%20Statistics%29.png)

![Overall Platform Statistics Activity Diagram](../uml/activity%20diagrams/rendered/AD%20Increment%204%20%28Platform%20Statistics%29.png)

### Sequence diagrams

Four Increment 1 diagrams in `uml/sequence diagrams/` cover high-level and low-level authentication and user-management interactions. The high-level views show participants and message order; the low-level views make controller/service/entity interactions more concrete. Increments 2 to 4 add sequence diagrams for events, applications, tasks, attendance and statistics. The low-level diagrams for user management and events were updated to match the final code.

![Authentication sequence — high level](../uml/sequence%20diagrams/rendered/SD%20Increment%201%20%28Auth%29%20HL.png)

![Authentication sequence — low level](../uml/sequence%20diagrams/rendered/SD%20Increment%201%20%28Auth%29%20LL.png)

![User management sequence — high level](../uml/sequence%20diagrams/rendered/SD%20Increment%201%20%28UserManagement%29%20HL.png)

![User management sequence — low level](../uml/sequence%20diagrams/rendered/SD%20Increment%201%20%28UserManagement%29%20LL.png)

### Class diagram

The rendered [`CD Increment 1.png`](../uml/class%20diagrams/rendered/CD%20Increment%201.png) and source model `User`, `UserRole`, `AuthController`, and `AdminUserController`, including their operations and associations. Current Python code additionally contains service, persistence, and session concepts, so this simplified design diagram is not a complete code structure diagram.

![Increment 1 Class Diagram](../uml/class%20diagrams/rendered/CD%20Increment%201.png)

![Increment 4 Class Diagram](../uml/class%20diagrams/rendered/CD%20Increment%204.png)

### ERD and other diagrams

The Increment 1 ERD below covers accounts and sessions. Increment 2 adds events/applications; the [Increment 4 ERD](../uml/entity%20relationship%20diagrams/ERD%20Increment%204.puml) is cumulative and has no report table. [CD Increment 4](../uml/class%20diagrams/CD%20Increment%204.puml), [C3 Increment 4](../uml/C4%20diagrams/C3%20Increment%204.puml), [UCD Increment 4](../uml/use%20case%20diagrams/UCD%20Increment%204.puml) and Increment 4 activity/sequence sources document UC07.

![Increment 1 Entity Relationship Diagram](../uml/entity%20relationship%20diagrams/rendered/ERD%20Increment%201.png)

![Cumulative Physical ERD (Increment 3 / 4)](../uml/entity%20relationship%20diagrams/rendered/ERD%20Increment%204.png)

## 5. Incremental Development

The plan separates **design checkpoints** (`-design`) from **working releases**. A design checkpoint delivers reviewed diagrams/traceability; a working release is expected to add executable capability, tests, and a demo. The roadmap has four increments:

| Increment | Design checkpoint | Working capability and deliverables | Evidence/status in this checkout |
|---|---|---|---|
| 1 | `v0.1.0-design`: UC01/UC02, account/authentication/RBAC design | `v0.1.0`: registration, login/logout, role/access control and user management; working code, tests, demo | Backend Python modules, browser pages, tests and MySQL Increment 1 SQL exist. Both tags exist. |
| 2 | `v0.2.0-design`: UC03/UC04, event management and exploration UML/ERD | `v0.2.0`: event create/edit/cancel, browse/search/details/apply, tests/demo | Fully integrated across MySQL (`schema.sql`, `utf8mb4_unicode_ci`), Python services/routes (`app.py` API and static asset serving), and browser UI (`events.html`, `events.css`, `events.js`); automated and local browser verification completed. |
| 3 | `v0.3.0-design`: UC05/UC06, application/task/attendance UML and ERD | `v0.3.0`: decisions, assignments, attendance/hours, tests/demo | Integrated and verified across the Increment 3 MySQL schema/migration, Python WSGI API and browser UI. Includes persistent organizer event loading through `GET /api/organizer/events`. |
| 4 | `v0.4.0-design`: UC07 use case, component, class, ERD, activity and sequence diagrams | `v0.4.0`: FR-19/FR-21 SQL aggregates, report models, analytics service/controller/API and tests | FR-19 and FR-21 are implemented and manually verified in the local browser against the WSGI API and XAMPP MySQL as part of final `v1.0.0` verification. |
| Final integration | `v1.0.0` | Integrate all four increments and verify FR-01–FR-21 | Manual local browser E2E completed at `http://127.0.0.1:8000/` with `event_volunteer_management`. After the final audit corrections, 246 offline tests and 30 MySQL tests pass. |

The [version history](../README.md#version-history-and-releases) lists the tags for each design and working version.

## 6. Implementation

### Implemented structure

The [backend](../src/backend/) provides authentication, event, application, task, attendance and analytics services. `AnalyticsController` and `AnalyticsService` implement FR-19/FR-21; report models represent their responses. The WSGI API exposes organizer event statistics and administrator platform statistics. The browser account page and event workspace request and render these reports.

WSGI routes delegate to controllers. Services validate actors, apply domain rules and execute parameterized SQL on the request connection.

### Implemented versus planned

FR-01–FR-18 are integrated across the database, backend API and browser UI. Increment 4 implements FR-19 and FR-21 in `operations.sql`, `AnalyticsService`, `AnalyticsController` and WSGI routes. Reports aggregate existing users, events, applications and attendance; no report table is added. The Organizer and Administrator frontends call their corresponding APIs and render returned statistics. After the final audit, administrators can also edit and delete accounts, and organizers see saved tasks and attendance after a reload.

Email notifications, automated backups and recovery are not implemented.

## 7. Database Design and Implementation

The [MySQL schema](../src/database/schema.sql) defines seven tables in `event_volunteer_management`; Increment 4 adds no tables.
FR-19 and FR-21 are read-only aggregate queries over `users`, `roles`, `events`, `event_applications`, and `attendance`. `increment_4_smoke.sql` is read-only. The default seed inserts role rows only, so event-specific smoke output requires existing fixture data.

| Entity/table | Purpose and relationships | Key constraints |
|---|---|---|
| `roles` | Allowed system roles; one role can be assigned to multiple users | Primary key, unique name, check limited to Administrator, Event Organizer, Volunteer |
| `users` | Account identity, password hash, role, timestamps | Primary key, unique email, required role FK, non-empty checks; role deletion restricted |
| `user_sessions` | Persisted session digest and lifecycle timestamps; each session belongs to a user | Primary key, unique 64-character token hash, expiry/revocation checks, indexed lookups; deleting user cascades to sessions |
| `events` | Organizer-owned event, date, location, positive capacity and Open or Cancelled status. | One organizer per event. |
| `event_applications` | Pending, Approved or Rejected application with submission time. | Unique volunteer/event pair. |
| `task_assignments` | Task name and description. | Multiple assignments per event and volunteer. |
| `attendance` | Present or Absent with independent Decimal hours. | Unique event/volunteer pair. Status limited to Present or Absent. Default 0.00, non-negative. |

The schema uses the `utf8mb4_unicode_ci` collation for compatibility across MySQL 8.0+ and MariaDB/XAMPP.

InnoDB and `utf8mb4` are used. Schema comments specify MySQL 8.0.16+ for enforced CHECK constraints. [`seed.sql`](../src/database/seed.sql) inserts the three role values. [`operations.sql`](../src/database/operations.sql) documents parameterized operations through FR-21, including event and platform aggregates. Password hashing belongs to the application, not SQL. `models.py` uses salted scrypt password hashing and constant-time comparison and stores only a session token digest in the model/schema path.

The [database guide](../src/database/README.md) documents four smoke scripts, relationships and indexes. Increment 4 reporting adds aggregate queries only and no tables. Prior schema upgrades are recorded in [verification](testing.md#database-initialization-and-migration).

## 8. Testing and Validation

### Test categories and coverage

- **Unit/service tests:** `test_models.py`, `test_registration_service.py`, `test_login_service.py`, `test_user_management_service.py`, and `test_rbac.py` exercise model validation/hash/session helpers, registration/login, account operations, and authorization.
- **Controller/API tests:** `test_controllers.py` and `test_api_routes.py` cover controller behavior and WSGI routes/responses.
- **Increment 2:** Model, service, controller and route tests cover organizer writes, discovery and applications. The live suite exercises MySQL persistence, rollback, uniqueness and three races using independent connections.
- **Historical Increment 2 results:** The [original run](ai_development_log.md#increment-log) passed 136 tests. The [later compatibility run](testing.md#increment-2-verification) passed 139 (127 offline and 12 live). Manual local browser end-to-end verification is also complete for Organizer event management (FR-05–FR-06) and Volunteer/Visitor exploration and Volunteer application (FR-07–FR-10).
- **Increment 3:** Historical MySQL integration and browser verification are recorded below and in the development log.
- **Latest automated results (31 December 2026):** 276 tests were found. All 246 offline tests passed. The 30 MySQL tests, skipped by default, passed separately on MySQL 8.0.40. They include race tests for capacity, approvals and attendance.
- **Scripted browser check (31 December 2026):** account editing and deletion, task assignment, attendance, hours and statistics worked in headless Chrome. The main pages also fit a 320px screen. See [audit corrections](testing.md#audit-corrections-verification-31-december-2026).
- **Final `v1.0.0` local end-to-end verification:** Manual browser workflows for all four increments and FR-01–FR-21 completed against `http://127.0.0.1:8000/` and XAMPP MySQL database `event_volunteer_management`. This includes event participation statistics (FR-19) on `events.html` and overall platform statistics (FR-21) on `index.html`. See [final integration verification](testing.md#final-integration-verification).

Test-to-requirement links are maintained in [traceability_matrix.md](traceability_matrix.md). The full backend suite covers tested workflows through FR-21. NFR-01 performance, NFR-02 backups, NFR-03 recovery, NFR-08 scaling, NFR-23 browser support and NFR-24 portability have not been measured or tested. NFR-11 is met for traffic to the hosted site; protection of stored data was not checked.

## 9. Agentic AI Development Process

[`ai_development_log.md`](ai_development_log.md) records design and implementation work assisted by Codex and Claude Code, changed files, prompt references, test outcomes when recorded, and student review status. Detailed prompt records are stored in `prompts/`, including Increment 1 architecture/UML, registration, login, role/RBAC, database, and controller/API work. The documented process uses task prompts tied to roadmap requirements and artifacts, generates or updates focused modules/design files, and records the resulting changes and validation evidence.

The development process is a collaborative team effort. Responsibilities and tasks may overlap, and team members contribute across different areas.

The user approved the Pending reservation policy and later requested alignment with the original class diagram. Application submission now belongs to `EventExplorationController`. Student review of AI-assisted changes remains distinct from automated verification.

## 10. Requirements-to-Implementation Traceability

The traceability matrix links each functional requirement to a use case/design element, increment/version, implementation module, test, and status. The use-case descriptions connect scenarios to FR IDs; UML communicates actor flows, interaction order, model responsibilities, and persistence; code and SQL provide implementation evidence; tests verify selected behaviors. NFR entries associate requirements with design/test/deployment evidence still required.

The [matrix](traceability_matrix.md) maps FR-01-FR-21 to UC01-UC07, UML, SQL/backend modules and tests; NFR entries distinguish implemented safeguards from deployment evidence still needed.

Review status is recorded per task in the AI development log.

## 11. Limitations and Future Work

- Choose email and backup providers, then add notifications (FR-01, FR-12), daily backups (NFR-02) and a tested recovery procedure (NFR-03).
- Store security events in a protected audit log with a retention period (NFR-14).
- Measure performance and scaling, test the latest versions of the main browsers, and review security and accessibility.
- Decide how to handle deletion requests for accounts with participation records (NFR-15).
- Add an automated browser test suite.

## 12. Conclusion

The system covers the full workflow from creating an event to reporting volunteer hours, with separate access for volunteers, organizers and administrators. All 21 functional requirements work in the browser with MySQL, except the two email notifications. The automated tests pass and the application is hosted online. The main remaining work is email, backups and recovery, and measured performance.

## References

- [README and project identity](../README.md)
- [Project description](project_description.md)
- [Requirements specification](requirements.md)
- [Incremental development plan](incremental_development_plan.md)
- [Architecture](architecture.md)
- [Use case descriptions](use_case_descriptions.md)
- [Traceability matrix](traceability_matrix.md)
- [Testing plan](testing.md)
- [AI development log and prompt records](ai_development_log.md)
- [Database documentation and implementation](../src/database/README.md)
