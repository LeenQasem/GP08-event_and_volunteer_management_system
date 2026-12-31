# Incremental Development Plan

## Four-Increment Roadmap

The roadmap separates design milestones (`-design`) from working releases. UC01-UC02 cover accounts and access, UC03-UC04 cover event management and exploration, UC05-UC06 cover participation workflows, and UC07 covers statistics. Increments 1-3 are integrated across database, Python WSGI API and browser frontend. Increment 4 database aggregates, Python API, UML, automated tests, and organizer/administrator statistics API requests are implemented. Final local browser verification is recorded in [testing](testing.md#final-integration-verification); production deployment and operational verification remain separate.

| Version | Type | Capability / Scope | Deliverable / Evidence | Requirements / Design Links |
|---|---|---|---|---|
| v0.1.0-design | Design | User Account, Authentication & RBAC (UC01, UC02) | Simplified UML, traceability | [FR-01–FR-04, FR-20](requirements.md); [use case](../uml/use%20case%20diagrams/UCD%20Increment%201.puml), [class](../uml/class%20diagrams/CD%20Increment%201.puml), [SD01](../uml/sequence%20diagrams/SD%20Increment%201%20%28Auth%29%20HL.puml), [SD02](../uml/sequence%20diagrams/SD%20Increment%201%20%28UserManagement%29%20HL.puml), [SD03](../uml/sequence%20diagrams/SD%20Increment%201%20%28Auth%29%20LL.puml), [SD04](../uml/sequence%20diagrams/SD%20Increment%201%20%28UserManagement%29%20LL.puml), [combined activity](../uml/activity%20diagrams/AD%20Increment%201.puml), [initial ERD](../uml/entity%20relationship%20diagrams/ERD%20Increment%201.puml), [traceability](traceability_matrix.md) |
| v0.1.0 | Working | User Account, Authentication & RBAC (UC01, UC02) | Working code, tests, demo | [FR-01–FR-04, FR-20](requirements.md); `test_registration_service.py`, `test_login_service.py`, `test_rbac.py`, `test_user_management_service.py`, and `test_api_routes.py`; [test plan](testing.md) |
| v0.2.0-design | Design | Event Management & Exploration (UC03, UC04) | [Class diagram](../uml/class%20diagrams/CD%20Increment%202.puml) and [ERD](../uml/entity%20relationship%20diagrams/ERD%20Increment%202.puml) | [Use cases](use_case_descriptions.md), [implementation differences](architecture.md#increment-2-design-differences) |
| v0.2.0 | Working | Event Management & Exploration (UC03, UC04) | Backend API, MySQL persistence, and browser UI (`events.html`, `events.css`, `events.js`) implemented and verified; tests and local browser demo complete | [FR-05–FR-10](traceability_matrix.md), [API and implementation](architecture.md#increment-2-api), [test evidence](testing.md#increment-2-verification) |
| v0.3.0-design | Design | Applications, Tasks & Attendance (UC05, UC06) | [UCD](../uml/use%20case%20diagrams/UCD%20Increment%203.puml), [CD](../uml/class%20diagrams/CD%20Increment%203.puml), [ERD](../uml/entity%20relationship%20diagrams/ERD%20Increment%203.puml), activity and sequence diagrams | [FR-11-FR-18](requirements.md); categorized UML sources and renders |
| v0.3.0 | Working | Applications, Tasks & Attendance (UC05, UC06) | MySQL migration, WSGI API, Volunteer Workspace, Organizer Volunteer Coordination workflows and persistent organizer event loading; tests and browser verification | [FR-11–FR-18](requirements.md); [API](architecture.md#increment-3-api); [verification](testing.md#increment-3-backend-verification) |
| v0.4.0-design | Design | Statistics & Analytics (UC07) | [UCD](../uml/use%20case%20diagrams/UCD%20Increment%204.puml), [overall UCD](../uml/use%20case%20diagrams/UCD%20Overall%20Increment%204.puml), [C3](../uml/C4%20diagrams/C3%20Increment%204.puml), [CD](../uml/class%20diagrams/CD%20Increment%204.puml), [ERD](../uml/entity%20relationship%20diagrams/ERD%20Increment%204.puml), activity and sequence diagrams | [FR-19, FR-21](requirements.md); categorized UML sources and renders |
| v0.4.0 | Working | Statistics & Analytics (UC07) | Backend/database, automated tests and administrator/organizer statistics API requests implemented; final local browser and database verification recorded in the testing documentation; production deployment and operational verification remain separate. | [FR-19, FR-21](requirements.md); [API and SQL](architecture.md#increment-4-api-and-reporting); [verification](testing.md#final-integration-verification) |
| v1.0.0 | Final Integration | Full Event & Volunteer Management System | Integrated code, full test suite, release demo | [FR-01–FR-21](requirements.md); all modules; [`tests/`](../tests/); [manual browser verification](testing.md#final-integration-verification-v100) |
| v1.0.1 | Maintenance | Repository and documentation finalization | Relocated Python tests from `src/backend/` to root `tests/`; updated root-level test discovery and imports; updated README and project documentation; added the installation/local-development guide; aligned traceability; corrected the audit findings; root discovery runs 276 tests (246 pass, 30 opt-in tests are skipped by default and pass on MySQL); tagged on `main` after the final pull request is reviewed and merged | [Installation guide](installation.md); [testing instructions](testing.md#running-the-tests); [traceability matrix](traceability_matrix.md) |

## Version Acceptance Criteria

### v0.1.0-design — User Account, Authentication & RBAC design

**Main Question:** How do UC01 and UC02 support basic authentication and administrator-only role management with the simplified domain model?

**Tools:** PlantUML, Mermaid CLI for `.mmd` sources, Git/GitHub, Markdown.

**Acceptance Criteria:**

- The Increment 1 class diagram contains only `AuthController`, `AdminUserController`, `User`, and `UserRole` with the specified operations and role enum.
- `AuthController` registration validates input, stores a salted one-way password hash, and assigns `VOLUNTEER` by default; public signup cannot select a privileged role.
- `AdminUserController.assignRole()` is restricted to administrators and accepts only `ADMINISTRATOR`, `EVENT_ORGANIZER`, or `VOLUNTEER`.
- UC01/UC02 sequence and activity diagrams agree with the class/use-case diagrams; the ERD contains only the agreed Increment 1 user persistence fields.
- Design links and FR-01–FR-04/FR-20 traceability are reviewed; diagrams render without PlantUML syntax errors.

### v0.1.0 — User Account, Authentication & RBAC implementation

**Main Question:** Can users register and authenticate safely while only administrators can view accounts and assign roles?

**Tools:** Python WSGI, MySQL, static browser client, Git/GitHub, Python standard-library `unittest` runner.

**Acceptance Criteria:**

- Registration, login, and logout are implemented through `AuthController`; users have one valid `UserRole`.
- Passwords are salted and hashed; duplicate/invalid email and invalid credentials are rejected with safe messages.
- New public accounts always receive `VOLUNTEER`; the backend ignores/rejects submitted privileged roles.
- Administrator provisioning is a guarded manual setup; role assignment is administrator-only and validated server-side.
- `test_registration_service.py`, `test_login_service.py`, `test_rbac.py`, `test_user_management_service.py`, and `test_bootstrap_admin.py` cover registration, hash verification, login/logout, forced default role, authorization, role updates, and provisioning safeguards.
- A demo shows UC01 and UC02; no later-increment workflow is included.

### v0.2.0-design — Event Management & Exploration design

**Main Question:** How can organizers manage events and volunteers discover and apply without exceeding event capacity?

**Tools:** PlantUML, Mermaid CLI, Git/GitHub, Markdown.

**Acceptance Criteria:**

- Increment 2 diagrams define UC03/UC04 and the required event/application persistence.
- FR-05–FR-10 trace to diagrams, domain relationships, and capacity/duplicate checks.
- Diagram sources are grouped by type under [uml](../uml/), including activity and sequence diagrams for each event workflow.
- Increment 2 diagrams define UC03/UC04, `EventController`, `EventExplorationController`, `EventService`, `ApplicationService`, `Event`, and `EventApplication`.
- FR-05–FR-10 trace to diagrams, domain relationships, and capacity/duplicate checks.
- `EventStatus` is `Open` or `Cancelled`; `ApplicationStatus` is `Pending`.
- NFR-04, NFR-05, NFR-09, NFR-12, NFR-13, NFR-19, and NFR-21 are addressed in the design and planned verification.
- Increment 2 diagram sources remain under their existing categorized `uml/` directories and do not alter the v0.1.0 implementation scope.

### v0.2.0 — Event Management & Exploration implementation

**Main Question:** Can organizers publish events and volunteers find and apply to eligible events?

**Tools:** Python WSGI, MySQL Connector/Python, MySQL, Git/GitHub and `unittest`.

**Acceptance Criteria:**

- Event creation/edit/cancel and event browse/search/details/application flows implement FR-05–FR-10.
- Capacity, event status, and duplicate-application rules are checked by the backend.
- [Backend tests](testing.md#increment-2-verification) cover successful operations, invalid input, ownership, duplicates, rollback and concurrent reservations. Each Pending application consumes one place.
- Integrate and demonstrate UC03/UC04 through `events.html`, `events.css`, and `events.js`, navigated from `index.html` and served by `app.py`; organizer and volunteer browser journeys are verified locally.

### v0.3.0-design — Applications, Tasks & Attendance design

**Main Question:** How do application decisions control task assignment and attendance/hour records?

**Tools:** PlantUML, Mermaid CLI, Git/GitHub, Markdown.

**Acceptance Criteria:**

- Planned Increment 3 UML and ERD cover UC05/UC06 and FR-11–FR-18.
- Approval capacity, approved-volunteer task eligibility, attendance ownership, and hour calculation are explicit.
- Planned diagrams are stored by diagram type under `uml/` with `Increment 3` in their names; earlier increments remain traceable.

### v0.3.0 — Applications, Tasks & Attendance implementation

**Main Question:** Can organizers process applications, assign eligible volunteers, and record participation accurately?

**Tools:** HTML/CSS/JavaScript browser client, Python WSGI, MySQL Connector/Python, MySQL and Python standard-library `unittest` runner.

**Acceptance Criteria:**

- Application decisions/status, task assignment/views, attendance and hours implement FR-11–FR-18 across MySQL, the WSGI API and browser UI.
- `tests/test_application_service.py`, `test_task_service.py`, `test_attendance_service.py`, `test_api_routes.py` and `test_increment2_mysql.py` cover authorization, capacity, eligibility and hour calculations.
- Browser workflows cover the Volunteer Workspace and Organizer Volunteer Coordination, including validation and API error responses. `GET /api/organizer/events` loads saved events across sessions.

### v0.4.0-design — Statistics & Analytics design

**Main Question:** Which event and platform metrics must be calculated, and who may view them?

**Tools:** PlantUML, Mermaid CLI, Git/GitHub, Markdown.

**Acceptance Criteria:**

- The Increment 4 use case diagram represents UC07, FR-19, and FR-21 with Event Organizer and Administrator associations.
- Organizer event metrics and administrator platform metrics have distinct authorization and data scope.
- The overall use case diagram preserves Increments 1–3 and adds both Increment 4 statistics use cases.
- The UCD, C3, CD, ERD, activity and sequence PlantUML sources and rendered PNGs are linked from the roadmap and README. The design milestone is complete and separate from the working Increment 4 backend/database release.

### v0.4.0 — Statistics & Analytics implementation

**Main Question:** Can authorized organizers and administrators view accurate scoped statistics, and can the UI integrate with those APIs?

**Tools:** Python WSGI, MySQL, static browser client, Git/GitHub, Python standard-library `unittest` runner.

**Acceptance Criteria:**

- `src/database/operations.sql` contains parameterized FR-19 and FR-21 aggregates; `increment_4_smoke.sql` provides read-only smoke queries and requires existing event fixtures.
- `AnalyticsService` and `AnalyticsController` enforce roles, organizer ownership, date validation and report serialization.
- `test_analytics_service.py`, `test_api_routes.py`, and opt-in `test_increment2_mysql.py` cover aggregation, validation and authorization.
- Increment 4 backend verification is recorded, and both organizer and administrator statistics screens call their protected API endpoints.
- Final browser verification and live database execution are required before claiming complete v1.0.0 acceptance.

### v1.0.0 — Final Integration

**Main Question:** Do all increments work together as a secure, usable, and traceable system?

**Tools:** Python WSGI, MySQL, static browser client, Git/GitHub, Python standard-library `unittest` runner.

**Acceptance Criteria:**

- UC01–UC07 and FR-01–FR-21 work across integrated frontend, API, and database layers.
- The unit, service, route, and opt-in MySQL integration suites pass. `tests/test_increment2_mysql.py` covers the primary role journeys through the API and MySQL. Browser end-to-end journeys are verified manually; there is no automated browser suite.
- Release demo, deployment/configuration instructions, final diagrams, and requirement traceability are reviewed.
- Security and performance NFR evidence is recorded; no requirement is marked satisfied without verification.

## Confirmed Increment 1 Role Policy

Public registration always assigns `VOLUNTEER`. The first Administrator is created through guarded manual provisioning. After that bootstrap, only Administrators may assign or change roles. The current simplified Increment 1 class diagram is limited to `AuthController`, `AdminUserController`, `User`, and `UserRole`.

