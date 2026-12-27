# Requirements Traceability Matrix — Event & Volunteer Management System

This matrix follows the four-increment roadmap in [the development plan](incremental_development_plan.md). Increments 1–3 are integrated across the browser, Python WSGI API and MySQL. Increment 3 covers UC05–UC06 and persistent organizer event loading; Increment 4 statistics remain planned.

## Functional Requirements (FR-01–FR-21)

| Requirement ID | Use Case / Design Element | Increment / Version | Implementation Module(s) | Test(s) | Status |
|---|---|---|---|---|---|
| FR-01 | UC01; `AuthController`, `User`, `UserRole`; [SD01](../uml/sequence-diagrams/SD01_High_Level_UC01_Auth.puml), [SD03](../uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml), [combined activity](../uml/activity-diagrams/AD_Increment1_Combined.puml), [ERD](../uml/erd_increment1.puml) | Increment 1 (`v0.1.0`) | `src/frontend/index.html`, `src/backend/controllers.py`, `src/backend/registration_service.py`, `src/backend/models.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_registration_service.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-02 | UC01; `AuthController`, `User`; [SD01](../uml/sequence-diagrams/SD01_High_Level_UC01_Auth.puml), [SD03](../uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml) | Increment 1 (`v0.1.0`) | `src/frontend/index.html`, `src/backend/controllers.py`, `src/backend/login_service.py`, `src/backend/models.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_login_service.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-03 | UC01, UC02; `User`, `UserRole`, `AdminUserController`; [SD02](../uml/sequence-diagrams/SD02_High_Level_UC02_UserManagement.puml), [SD04](../uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml) | Increment 1 (`v0.1.0`) | `src/frontend/index.html`, `src/backend/controllers.py`, `src/backend/user_management_service.py`, `src/backend/rbac.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_user_management_service.py`, `src/backend/test_rbac.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-04 | UC01, UC02; `User.hasRole()`, `AuthController`, `AdminUserController`; [SD03](../uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml), [SD04](../uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml) | Increment 1 (`v0.1.0`) | `src/frontend/index.html`, `src/backend/controllers.py`, `src/backend/rbac.py`, `src/backend/login_service.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_rbac.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-05 | UC03; `EventController`, `EventService`, `Event`, `EventStatus`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [event creation sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Creation%29%20HL.puml) | Increment 2 (`v0.2.0`) and Increment 3 support (`v0.3.0`) | `src/frontend/events.html`, `src/frontend/events.css`, `src/frontend/events.js`, `src/backend/event_service.py` (`list_organizer_events`), `src/backend/controllers.py`, `src/backend/app.py`, `src/database/schema.sql` | `src/backend/test_event_management.py`, `src/backend/test_increment2_mysql.py`; manual browser E2E | Implemented and verified across MySQL, Python backend API and browser UI; saved organizer events load through `GET /api/organizer/events` |
| FR-06 | UC03; `EventController`, `EventService`, `Event`, `EventStatus`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [editing & cancellation sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Editing%20%26%20Cancellation%29%20HL.puml) | Increment 2 (`v0.2.0`) and Increment 3 support (`v0.3.0`) | `src/frontend/events.html`, `src/frontend/events.css`, `src/frontend/events.js`, `src/backend/event_service.py`, `src/backend/controllers.py`, `src/backend/app.py`, `src/database/schema.sql` | `src/backend/test_event_management.py`, `src/backend/test_increment2_mysql.py`; manual browser E2E | Implemented and verified across MySQL, Python backend API and browser UI; saved organizer events load through `GET /api/organizer/events` |
| FR-07 | UC04; `EventExplorationController`, `EventService`, `Event`, `EventStatus`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [browsing sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Browsing%29%20HL.puml) | Increment 2 (`v0.2.0`) | `src/frontend/events.html`, `src/frontend/events.css`, `src/frontend/events.js`, `src/backend/event_exploration_service.py`, `src/backend/app.py`, `src/database/schema.sql` | `src/backend/test_event_exploration.py`, `src/backend/test_increment2_mysql.py`; manual browser E2E | Implemented and verified across MySQL, Python backend API, and browser UI (`events.html`) |
| FR-08 | UC04; `EventExplorationController`, `EventService`, `Event`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [search sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Search%29%20HL.puml) | Increment 2 (`v0.2.0`) | `src/frontend/events.html`, `src/frontend/events.css`, `src/frontend/events.js`, `src/backend/event_exploration_service.py`, `src/backend/app.py`, `src/database/schema.sql` | `src/backend/test_event_exploration.py`, `src/backend/test_increment2_mysql.py`; manual browser E2E | Implemented and verified across MySQL, Python backend API, and browser UI (`events.html`) |
| FR-09 | UC04; `EventExplorationController`, `EventService`, `Event`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [viewing sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Viewing%29%20HL.puml) | Increment 2 (`v0.2.0`) | `src/frontend/events.html`, `src/frontend/events.css`, `src/frontend/events.js`, `src/backend/event_exploration_service.py`, `src/backend/app.py`, `src/database/schema.sql` | `src/backend/test_event_exploration.py`, `src/backend/test_increment2_mysql.py`; manual browser E2E | Implemented and verified across MySQL, Python backend API, and browser UI (`events.html`) |
| FR-10 | UC04; `EventExplorationController`, `ApplicationService`, `Event`, `EventApplication`, `ApplicationStatus`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [application sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28App%29%20HL.puml) | Increment 2 (`v0.2.0`) | `src/frontend/events.html`, `src/frontend/events.css`, `src/frontend/events.js`, `src/backend/event_exploration_service.py`, `src/backend/application_service.py`, `src/backend/app.py`, `src/database/schema.sql` | `src/backend/test_application_service.py`, `src/backend/test_increment2_mysql.py`; manual browser E2E | Implemented and verified across MySQL, Python backend API, and browser UI (`events.html`) |
| FR-11 | UC05 · Application Management | Increment 3 (`v0.3.0`) | [Organizer UI](../src/frontend/events.html), [browser logic](../src/frontend/events.js), [`view_event_applications`](../src/backend/application_service.py), `ApplicationController`, WSGI route, Increment 3 schema | `test_application_service.py`, `test_api_routes.py`, `test_increment2_mysql.py`; browser workflow verification | Implemented and verified full-stack |
| FR-12 | UC05 · Application Management | Increment 3 (`v0.3.0`) | [Organizer UI](../src/frontend/events.html), [browser logic](../src/frontend/events.js), [`decide_application`](../src/backend/application_service.py), `ApplicationController`, WSGI route, Increment 3 schema | `test_application_service.py`, `test_increment2_mysql.py`; browser workflow verification | Implemented and verified full-stack |
| FR-13 | UC05 · Application Status | Increment 3 (`v0.3.0`) | [Volunteer UI](../src/frontend/events.html), [browser logic](../src/frontend/events.js), [`view_application_statuses`](../src/backend/application_service.py), `ApplicationController`, WSGI route, Increment 3 schema | `test_application_service.py`, `test_api_routes.py`, `test_increment2_mysql.py`; browser workflow verification | Implemented and verified full-stack |
| FR-14 | UC06 · Task Management | Increment 3 (`v0.3.0`) | [Organizer UI](../src/frontend/events.html), [browser logic](../src/frontend/events.js), [`assign_task`](../src/backend/task_service.py), `TaskController`, WSGI route, Increment 3 schema | `test_task_service.py`, `test_increment2_mysql.py`; browser workflow verification | Implemented and verified full-stack |
| FR-15 | UC06 · Task Management | Increment 3 (`v0.3.0`) | [Volunteer UI](../src/frontend/events.html), [browser logic](../src/frontend/events.js), [`view_assigned_tasks`](../src/backend/task_service.py), `TaskController`, WSGI route, Increment 3 schema | `test_task_service.py`, `test_api_routes.py`, `test_increment2_mysql.py`; browser workflow verification | Implemented and verified full-stack |
| FR-16 | UC06 · Attendance and Volunteer Hours | Increment 3 (`v0.3.0`) | [Organizer UI](../src/frontend/events.html), [browser logic](../src/frontend/events.js), [`record_attendance`](../src/backend/attendance_service.py), `AttendanceController`, WSGI route, Increment 3 schema | `test_attendance_service.py`, `test_increment2_mysql.py`; browser workflow verification | Implemented and verified full-stack |
| FR-17 | UC06 · Attendance and Volunteer Hours | Increment 3 (`v0.3.0`) | [Organizer UI](../src/frontend/events.html), [browser logic](../src/frontend/events.js), [`record_volunteer_hours`](../src/backend/attendance_service.py), `AttendanceController`, WSGI route, Increment 3 schema | `test_attendance_service.py`, `test_increment2_mysql.py`; browser workflow verification | Implemented and verified full-stack |
| FR-18 | UC06 · Attendance and Volunteer Hours | Increment 3 (`v0.3.0`) | [Volunteer UI](../src/frontend/events.html), [browser logic](../src/frontend/events.js), [`view_attendance_and_hours`](../src/backend/attendance_service.py), `AttendanceController`, WSGI route, Increment 3 schema | `test_attendance_service.py`, `test_api_routes.py`, `test_increment2_mysql.py`; browser workflow verification | Implemented and verified full-stack |
| FR-20 | UC02; `AdminUserController`, `User`, `UserRole`; [SD02](../uml/sequence-diagrams/SD02_High_Level_UC02_UserManagement.puml), [SD04](../uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml), [ERD](../uml/erd_increment1.puml) | Increment 1 (`v0.1.0`) | `src/frontend/index.html`, `src/backend/controllers.py`, `src/backend/user_management_service.py`, `src/backend/rbac.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_user_management_service.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-19 | UC07 — View Event Participation Statistics; [Increment 4 use case diagram](../uml/use%20case%20diagrams/UCD%20Increment%204.puml), [overall use case diagram through Increment 4](../uml/use%20case%20diagrams/UCD%20Overall%20Increment%204.puml), [activity diagram](../uml/activity%20diagrams/AD%20Increment%204%20-%20Event%20Participation%20Statistics.puml) ([PNG](../uml/activity%20diagrams/rendered/AD%20Increment%204%20-%20Event%20Participation%20Statistics.png)) | Increment 4 (`v0.4.0-design`) | Planned: Analytics module | Planned: `tests/analytics/` | Planned (design only; implementation deferred) |
| FR-21 | UC07 — View Overall Platform Statistics; [Increment 4 use case diagram](../uml/use%20case%20diagrams/UCD%20Increment%204.puml), [overall use case diagram through Increment 4](../uml/use%20case%20diagrams/UCD%20Overall%20Increment%204.puml), [activity diagram](../uml/activity%20diagrams/AD%20Increment%204%20-%20Overall%20Platform%20Statistics.puml) ([PNG](../uml/activity%20diagrams/rendered/AD%20Increment%204%20-%20Overall%20Platform%20Statistics.png)) | Increment 4 (`v0.4.0-design`) | Planned: Analytics module | Planned: `tests/analytics/` | Planned (design only; implementation deferred) |

FR-01 registration uses a salted one-way password hash and assigns `VOLUNTEER` server-side by default. Public registration cannot assign privileged roles. The first Administrator is provisioned manually through a guarded setup; subsequent role assignment is administrator-only.

FR-05–FR-10 share the [WSGI routes](../src/backend/app.py), [controllers](../src/backend/controllers.py), [models](../src/backend/models.py), [model tests](../src/backend/test_event_models.py), [schema](../src/database/schema.sql) and [SQL operations](../src/database/operations.sql). Protected writes also use [RBAC](../src/backend/rbac.py). See [API contracts](architecture.md#increment-2-api) and [recorded test results](testing.md#increment-2-verification).

### Increment 3 full-stack evidence

[UC05 Application Management and UC06 Participation Management](../uml/use%20case%20diagrams/UCD%20Increment%203.puml) follow the [use cases](use_case_descriptions.md) and [development plan](incremental_development_plan.md). The [class](../uml/class%20diagrams/CD%20Increment%203.puml), [component](../uml/C4%20diagrams/C3%20Increment%203.puml) and [data](../uml/entity%20relationship%20diagrams/ERD%20Increment%203.puml) diagrams define responsibilities. Workflow names above identify the corresponding [activity](../uml/activity%20diagrams/) and [sequence](../uml/sequence%20diagrams/) sources.

All eight participation operations share `app.py`, `controllers.py`, `rbac.py` and `models.py`; FR-17 and FR-18 share `calculate_total_hours`. The [integration suite](../src/backend/test_increment2_mysql.py) exercises all eight in `test_increment3_application_to_participation`. The browser modules above implement the Volunteer Workspace and Organizer Volunteer Coordination workflows. The additional persistent event-list route filters by the authenticated organizer and is covered by `test_event_management.py`. See [API contracts](architecture.md#increment-3-api) and [verification](testing.md#increment-3-backend-verification).

## Non-Functional Requirements (NFR-01–NFR-25)

| Requirement ID | Design mapping | Verification | Status |
|---|---|---|---|
| NFR-01 | UC01 login flow; `AuthController` | Login latency measurement against requirement target | Verify with implementation |
| NFR-02 | MySQL persistence and backup operations | Backup/retention configuration check | Operational; verify at deployment |
| NFR-03 | Persistence recovery documentation | Restore/recovery exercise | Operational; verify at deployment |
| NFR-04 | Event and participation concurrency | [MySQL races and snapshot test](../src/backend/test_increment2_mysql.py) | Tested through Increment 3 |
| NFR-05 | UC01/UC02 safe errors | Auth/admin error-response tests | Planned |
| NFR-6* | Platform capacity; source label is malformed | Load test when deployed | Verify; confirm source identifier |
| NFR-7 | System growth | Scale/data-volume tests | Planned for integration |
| NFR-8 | Layerable deployment design | Horizontal scaling test | Planned for deployment |
| NFR-9 | Pending and Approved occupancy | Submission, reduction, decision and last-place tests | Tested through Increment 3 |
| NFR-10 | `User.passwordHash`; `AuthController.register()` | Verify salted one-way hashing and no plaintext persistence | Planned: `tests/auth/test_register.py` |
| NFR-11 | HTTPS and protected database deployment | Transport/storage security review | Planned for deployment |
| NFR-12 | Session roles, ownership and personal records | Role, owner and isolation tests | Backend scenarios tested through Increment 3 |
| NFR-13 | Registration and account-update inputs | Invalid/malicious input tests | Planned: auth/admin test suites |
| NFR-14 | Account/login security events | Audit-event coverage tests | Planned |
| NFR-15 | Minimal `User` attributes and authorized account management | Data-minimization/access review | Planned |
| NFR-16 | Responsive frontend UI | Responsive viewport checks | Frontend implemented; viewport verification pending |
| NFR-17 | Shared role terminology and feedback | UI consistency review | Frontend implemented; review pending |
| NFR-18 | Registration/admin forms | Field-level validation tests | Client-side validation implemented; automated verification pending |
| NFR-19 | Controller-to-entity design separation | UML/code responsibility review | Designed; verify against implementation |
| NFR-20 | Secret-safe logging policy | Log inspection tests | Planned |
| NFR-21 | Critical workflow automation | [Offline and MySQL tests](testing.md) | Backend through FR-18 and FR-20, analytics pending |
| NFR-22 | This plan, architecture and UML artifacts | Documentation link/completeness review | Design documentation |
| NFR-23 | Supported browser requirement | Browser compatibility checks | Planned for frontend |
| NFR-24 | MySQL and data-access portability | Migration/restore portability exercise | Planned for deployment |
| NFR-25 | Event dates and submission timestamps | DATE and UTC session readback | Browser timezone behavior pending |

\* `docs/requirements.md` labels the 500-concurrent-user requirement `NFR-6: NFR-10`. This matrix preserves `NFR-6` as the visible source label and flags it for clarification; NFR-10 remains the separate password-hashing requirement.

## Increment 2 Non-Functional Requirement Traceability

| Requirement ID | Increment 2 design mapping | Planned verification |
|---|---|---|
| NFR-04 | `EventService` / `ApplicationService`; concurrent event application and capacity integrity | Concurrent application and capacity-boundary tests |
| NFR-05 | `EventController`, `EventExplorationController`, `EventService`, `ApplicationService`; safe errors across event workflows | Verify user-facing failures do not expose internal details |
| NFR-09 | `EventService`, `ApplicationService`, `Event`, `EventApplication`; event capacity enforcement | Capacity and concurrent-application tests |
| NFR-12 | Both Increment 2 controllers and services; organizer ownership and volunteer role checks | Role, ownership, and unauthorized-access tests |
| NFR-13 | `EventService` and `ApplicationService`; validate and sanitize event and application input | Invalid and malicious input tests |
| NFR-19 | Control, service, domain, and persistence layers in the [C3 diagram](../uml/C4%20diagrams/C3%20Increment%202.puml) | Architecture responsibility review |
| NFR-21 | Event creation, application, capacity, and critical workflow test coverage | Automated Increment 2 workflow tests |

## Design-to-Code Synchronization Rule

If implementation changes class responsibilities, interfaces, or workflows, the corresponding UML artifacts under `uml/` will be updated before tagging the working release.

## Increment 1 Diagram Index

- [Use Case Diagram](../uml/use_case.puml)
- [Class Diagram](../uml/class_diagram.puml)
- [SD01 — High-Level UC01 Authentication](../uml/sequence-diagrams/SD01_High_Level_UC01_Auth.puml)
- [SD02 — High-Level UC02 User Management](../uml/sequence-diagrams/SD02_High_Level_UC02_UserManagement.puml)
- [SD03 — Low-Level UC01 Authentication](../uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml)
- [SD04 — Low-Level UC02 User Management](../uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml)
- [Combined UC01/UC02 Activity Diagram](../uml/activity-diagrams/AD_Increment1_Combined.puml)
- [Increment 1 ERD](../uml/erd_increment1.puml)

