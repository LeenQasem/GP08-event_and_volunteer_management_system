# Event & Volunteer Management System — Project Report

**Software Engineer (13477)**  
**Group 8**  
**Instructor:** Samer ElKababji  
**Case study:** Event & Volunteer Management System

> Final `v1.0.0` local verification is complete: manual browser end-to-end workflows for FR-01–FR-21 ran against the Python WSGI API at `http://127.0.0.1:8000/` and the XAMPP MySQL database `event_volunteer_management`, including Organizer FR-19 and Administrator FR-21 statistics. Unittest discovery found 259 tests: 231 offline unit/service/route tests passed, 28 opt-in MySQL integration tests were skipped, and there were zero failures or errors. Production hosting, TLS, React migration, and external email/backup providers remain future work.

## 1. Project Overview

### Problem and purpose

Community and institutional events often coordinate event details, volunteer sign-ups, assignments, attendance, and hours through separate spreadsheets, forms, and messaging channels. The project proposes a central web application for event organizers, volunteers, and administrators to manage these activities and their records.

### Objectives and expected outcome

The intended final outcome is a role-aware web system that supports the workflow from publishing events and receiving applications through decisions, task assignment, attendance recording, volunteer-hour totals, and participation reporting. The project objectives are to centralize records, enforce role and event-capacity rules, provide an auditable basis for volunteer participation, and develop the system in traceable increments.

### Scope

The backend covers account management, event management, exploration, volunteer participation and reporting. The browser client supports account, event, participation and statistics flows. The Administrator page requests platform metrics with optional date filters, and the Organizer page requests participation statistics for its selected event. The cumulative MySQL schema supports FR-19/FR-21 aggregates without report tables. React remains planned.

The intended stack documented in the project is HTML/CSS/JavaScript with a React frontend, Python backend, MySQL database, Git/GitHub, and PlantUML. The current `src/frontend/index.html` is a standalone HTML demo; a React application scaffold is not present.

## 2. Requirements Analysis

The requirements source of truth is [`requirements.md`](requirements.md), which defines FR-01 through FR-21 and NFR-01 through NFR-25 (with the source's scalability labels `NFR-6` and `NFR-7`). The four-increment mapping and implementation status are maintained in the [traceability matrix](traceability_matrix.md).

### Functional requirements

| Area | Requirement IDs | Required capability | Current status |
|---|---|---|---|
| Accounts and access | FR-01–FR-04, FR-20 | Register, log in/out, manage roles and accounts, enforce role-based access | Manually verified end to end in the local browser against the WSGI API and XAMPP MySQL as part of `v1.0.0` |
| Events and exploration | FR-05–FR-10 | Create/edit/cancel, browse/search/view, apply | Manually verified end to end in the local browser against the WSGI API and XAMPP MySQL as part of `v1.0.0` |
| Applications | FR-11–FR-13 | View applications, approve/reject, check status | Manually verified end to end in the local browser against the WSGI API and XAMPP MySQL as part of `v1.0.0` |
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

The source's external-interface section also contains stale NFR references; this report uses the individual requirement statements above. In particular, backup maps to NFR-02, recovery to NFR-03, horizontal scaling to NFR-08, TLS to NFR-11, responsiveness to NFR-16, browser compatibility to NFR-23, and portability to NFR-24.

### Actors and responsibilities

- **Volunteer:** register, authenticate, discover events, apply, view application decisions and assigned tasks, and review attendance and hours.
- **Event Organizer:** manage owned events, process applications, assign tasks to approved volunteers, record attendance/hours, and view statistics for owned events.
- **Administrator:** manage user accounts and roles, oversee activity, and view platform statistics.
- **External services / operations:** an Email Service and offsite backup storage appear in requirements/design material. Provider, configuration, operational owner, and deployed integration are not documented as implemented. No initiating human actor is specified for backup/recovery.

### Business rules

Registration assigns Volunteer. Administrators manage role assignments. Organizers can edit or cancel only their own events. Each Pending application reserves one place. Volunteers may apply once to an Open event with remaining capacity. Cancellation preserves submissions. Approval keeps the reservation and rejection releases it. All statuses prevent reapplication. Tasks, attendance and hours require same-event approval and organizer ownership.

## 3. System Architecture

### Approach and responsibilities

The intended architecture is a three-tier browser client, Python application/backend, and MySQL relational database. Increment 1 design separates presentation/boundary, controllers, domain entities, and persistence. The intended React client presents role-specific workflows and sends JSON API requests. Python handles validation, authentication, authorization, business rules, and data access. MySQL stores persistent records; access is intended to be restricted to the backend.

[run_server.py](../src/backend/run_server.py) serves the WSGI API and static demo. [database.py](../src/backend/database.py) provides MySQL connections and prepared cursors. See the [local setup](../README.md#running-the-backend-locally).

### External integrations and deployment view

Email over SMTP/HTTPS and cloud backup storage over HTTPS are shown in architecture material as intended integrations; no selected provider or deployment configuration is present. The C4 deployment diagram is a logical deployment view: its nodes, network, TLS links, replicas, and external services describe an intended arrangement. It does not prove that servers, TLS, horizontal scaling, backups, or a live deployment exist. Correct requirement mappings are NFR-11 for TLS, NFR-08 for horizontal scaling, NFR-02 for backup, NFR-03 for recovery, NFR-23 for browser support, and NFR-24 for portability. The existing deployment source includes outdated NFR labels and should be synchronized with the requirements document.

### C4 diagrams

The repository contains rendered C1 System Context, C2 Container, and C3 Component PNGs through Increment 4 under [`uml/C4 diagrams/rendered/`](../uml/C4%20diagrams/rendered/), plus a logical deployment image at [`deployment.png`](../uml/deployment%20diagram/rendered/deployment.png). C3 Increment 4 shows AnalyticsController/AnalyticsService and on-demand report models. C1 shows user and external-system context; C2 decomposes browser, application, and data containers; deployment is a logical target, not evidence of a live deployment. C4 sources use remote PlantUML includes.

![C1 System Context — Increment 1](../uml/C4%20diagrams/rendered/C1%20Increment%201.png)

![C2 Container — Increment 1](../uml/C4%20diagrams/rendered/C2%20Increment%201.png)

![C3 Component — Increment 1](../uml/C4%20diagrams/rendered/C3%20Increment%201.png)

![C3 Component — Increment 4](../uml/C4%20diagrams/rendered/C3%20Increment%204.png)

![Logical deployment view](../uml/deployment%20diagram/rendered/deployment.png)

### Architectural decisions and open issues

- Accounts reference role records. Persisted sessions use SHA-256 token digests, expiry and revocation.
- The [design comparison](architecture.md#increment-2-design-differences) explains how the exploration controller handles public reads and authenticated submissions, along with the approved Pending policy and transaction locking.
- Session retention, production hosting and external providers require operational decisions.

## 4. System Design and UML

PlantUML editable sources and their PNG renders are under `uml/`. Diagrams communicate design intent and support implementation by defining actors, workflows, responsibilities, and persisted relationships.

### Use cases and descriptions

[`docs/use_case_descriptions.md`](use_case_descriptions.md) provides textual scenarios, preconditions, outcomes, alternate/exception flows, and requirement links for UC01–UC07 and the operational backup/recovery scenarios OPS-01/OPS-02. Rendered Increment 1 and Increment 2 use-case diagrams are in `uml/use case diagrams/rendered/`; `UCD Overall Increment 2.puml` is also present as a source. UC01/UC02 cover accounts and access; UC03/UC04 cover event management/exploration; UC05/UC06 cover applications and participation; UC07 covers statistics. Increment 2 diagrams are design artifacts, not proof of implementation.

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

Four Increment 1 diagrams in `uml/sequence diagrams/` cover high-level and low-level authentication and user-management interactions. The high-level views show participants and message order; the low-level views make controller/service/entity interactions more concrete. They inform boundaries and test scenarios. They remain design evidence and should be kept synchronized with current implementation and persisted-session choices.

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

| Increment | Design checkpoint | Planned working capability and deliverables | Evidence/status in this checkout |
|---|---|---|---|
| 1 | `v0.1.0-design`: UC01/UC02, account/authentication/RBAC design | `v0.1.0`: registration, login/logout, role/access control and user management; working code, tests, demo | Backend Python modules, HTML demo, tests, MySQL Increment 1 SQL exist. Git tag `v0.1.0-design` exists. The `v0.1.0` tag is present. |
| 2 | `v0.2.0-design`: UC03/UC04, event management and exploration UML/ERD | `v0.2.0`: event create/edit/cancel, browse/search/details/apply, tests/demo | Fully integrated across MySQL (`schema.sql`, `utf8mb4_unicode_ci`), Python services/routes (`app.py` API and static asset serving), and browser UI (`events.html`, `events.css`, `events.js`); automated and local browser verification completed. |
| 3 | `v0.3.0-design`: UC05/UC06, application/task/attendance UML and ERD | `v0.3.0`: decisions, assignments, attendance/hours, tests/demo | Integrated and verified across the Increment 3 MySQL schema/migration, Python WSGI API and browser UI. Includes persistent organizer event loading through `GET /api/organizer/events`. |
| 4 | `v0.4.0-design`: UC07 use case, component, class, ERD, activity and sequence diagrams | `v0.4.0`: FR-19/FR-21 SQL aggregates, report models, analytics service/controller/API and tests | FR-19 and FR-21 are implemented and manually verified in the local browser against the WSGI API and XAMPP MySQL as part of final `v1.0.0` verification. |
| Final integration | `v1.0.0` | Integrate all four increments and verify FR-01–FR-21 | Manual local browser E2E completed at `http://127.0.0.1:8000/` with `event_volunteer_management`; 259 unittest cases discovered, 231 offline passed, 28 opt-in MySQL tests skipped, zero failures/errors. |

The plan additionally specifies `v1.0.0` final integration of all four increments, full testing, demo, deployment/configuration documentation, and reviewed traceability. Local tags cover design and working checkpoints through `v0.2.0`. The plan's acceptance criteria are targets, not all verified outcomes.

## 6. Implementation

### Implemented structure

The [backend](../src/backend/) provides authentication, event, application, task, attendance and analytics services. `AnalyticsController` and `AnalyticsService` implement FR-19/FR-21; report models represent their responses. The WSGI API exposes organizer event statistics and administrator platform statistics. The browser account page and event workspace request and render these reports.

WSGI routes delegate to controllers. Services validate actors, apply domain rules and execute parameterized SQL on the request connection.

### Implemented versus planned

FR-05-FR-18 are integrated across the database, backend API and browser UI. Increment 4 implements FR-19 and FR-21 in `operations.sql`, `AnalyticsService`, `AnalyticsController` and WSGI routes. Reports aggregate existing users, events, applications and attendance; no report table is added. The Organizer and Administrator frontends call their corresponding APIs and render returned statistics.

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
| `attendance` | Present or Absent with independent Decimal hours. | Unique event/volunteer pair. Default 0.00, non-negative. |

The schema uses the `utf8mb4_unicode_ci` collation for compatibility across MySQL 8.0+ and MariaDB/XAMPP.

InnoDB and `utf8mb4` are used. Schema comments specify MySQL 8.0.16+ for enforced CHECK constraints. [`seed.sql`](../src/database/seed.sql) inserts the three role values. [`operations.sql`](../src/database/operations.sql) documents parameterized operations through FR-21, including event and platform aggregates. Password hashing belongs to the application, not SQL. `models.py` uses salted scrypt password hashing and constant-time comparison and stores only a session token digest in the model/schema path.

The [database guide](../src/database/README.md) documents four smoke scripts, relationships and indexes. Increment 4 reporting adds aggregate queries only and no tables. Prior schema upgrades are recorded in [verification](testing.md#database-initialization-and-migration).

## 8. Testing and Validation

### Test categories and coverage

- **Unit/service tests:** `test_models.py`, `test_registration_service.py`, `test_login_service.py`, `test_user_management_service.py`, and `test_rbac.py` exercise model validation/hash/session helpers, registration/login, account operations, and authorization.
- **Controller/API tests:** `test_controllers.py` and `test_api_routes.py` cover controller behavior and WSGI routes/responses.
- **Increment 2:** Model, service, controller and route tests cover organizer writes, discovery and applications. The live suite exercises MySQL persistence, rollback, uniqueness and three races using independent connections.
- **Historical Increment 2 results:** The [original run](ai_development_log.md#increment-log) passed 136 tests. The [later compatibility run](testing.md#increment-2-verification) passed 139 (127 offline and 12 live). Manual local browser end-to-end verification is also complete for Organizer event management (FR-05–FR-06) and Volunteer/Visitor exploration and Volunteer application (FR-07–FR-10). Production deployment and cross-browser compatibility checks remain future validation work.
- **Increment 3:** Historical MySQL integration and browser verification are recorded below and in the development log.
- **Increment 4 automated verification:** Root-level discovery (`python -m unittest discover -s tests -t . -p "test_*.py"`, with `PYTHONPATH=src/backend`) discovered 259 tests: 231 offline unit/service/route tests passed, 28 opt-in MySQL integration tests were skipped, and there were zero failures or errors. The opt-in automated live MySQL test and SQL smoke script were not run in that test invocation.
- **Final `v1.0.0` local end-to-end verification:** Manual browser workflows for all four increments and FR-01–FR-21 completed against `http://127.0.0.1:8000/` and XAMPP MySQL database `event_volunteer_management`. This includes event participation statistics (FR-19) on `events.html` and overall platform statistics (FR-21) on `index.html`. See [final integration verification](testing.md#final-integration-verification).

Test-to-requirement links are maintained in [traceability_matrix.md](traceability_matrix.md). The full backend suite covers tested workflows through FR-21. NFR-01 performance, NFR-02 backups, NFR-03 recovery, NFR-08 scaling, NFR-11 TLS, NFR-16 responsiveness, NFR-23 browser support, and NFR-24 portability require relevant measured or operational evidence; unit-test outcomes do not establish those properties.

## 9. Agentic AI Development Process

[`ai_development_log.md`](ai_development_log.md) records Codex-assisted design and implementation activities, changed files, prompt references, test outcomes when recorded, and student review status. Detailed prompt records are stored in `prompts/`, including Increment 1 architecture/UML, registration, login, role/RBAC, database, and controller/API work. The documented process uses task prompts tied to roadmap requirements and artifacts, generates or updates focused modules/design files, and records the resulting changes and validation evidence.

The development process is a collaborative team effort. Responsibilities and tasks may overlap, and team members contribute across different areas.

The user approved the Pending reservation policy and later requested alignment with the original class diagram. Application submission now belongs to `EventExplorationController`. Student review of AI-assisted changes remains distinct from automated verification.

## 10. Requirements-to-Implementation Traceability

The traceability matrix links each functional requirement to a use case/design element, increment/version, implementation module, test, and status. The use-case descriptions connect scenarios to FR IDs; UML communicates actor flows, interaction order, model responsibilities, and persistence; code and SQL provide implementation evidence; tests verify selected behaviors. NFR entries associate requirements with design/test/deployment evidence still required.

The [matrix](traceability_matrix.md) maps FR-01-FR-21 to UC01-UC07, UML, SQL/backend modules and tests; NFR entries distinguish implemented safeguards from deployment evidence still needed.

Review status is recorded per task in the AI development log.

## 11. Limitations and Future Work

- Keep remaining UML and requirement mappings synchronized with the requirements source as later increments are designed.
- Migrate the standalone HTML/CSS/JavaScript frontend to React if that remains the selected target; assess browser support, accessibility/usability, and field-level feedback. The current pages implement responsive layouts from 320px.
- Configure and verify production connectivity, hosting, TLS, logging, email and backup/restore providers and procedures. Local WSGI/XAMPP verification does not establish production deployment or external-provider readiness.
- Extend validation to security, load, portability, recovery, and cross-browser compatibility scenarios; local manual E2E does not establish these production and broader compatibility properties.
- Obtain student review for Increment 4 backend/database work and `v1.0.0` AI-assisted changes.

## 12. Conclusion

Manual local browser end-to-end verification for all four increments and FR-01–FR-21 is complete against the Python WSGI API at `http://127.0.0.1:8000/` and XAMPP MySQL database `event_volunteer_management`. This includes Organizer Event Participation Statistics (FR-19 on `events.html`) and Administrator Overall Platform Statistics (FR-21 on `index.html`). Unittest discovery found 259 cases: 231 offline unit/service/route tests passed with zero failures or errors, and 28 opt-in MySQL integration tests were skipped. Local functionality is verified; React migration, production hosting and TLS, external email/backup providers, and broader operational verification remain future work.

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
