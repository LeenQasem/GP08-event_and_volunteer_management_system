# Requirements Traceability Matrix — Event & Volunteer Management System

This matrix follows the four-increment roadmap in [the development plan](incremental_development_plan.md). Increment 1 implementation and test paths and Increment 2 design mappings are recorded below; later increment paths remain planned. The Increment 1 ERD models the `User`, `Role`, and `UserSession` tables.

## Functional Requirements (FR-01–FR-21)

| Requirement ID | Use Case / Design Element | Increment / Version | Implementation Module(s) | Test(s) | Status |
|---|---|---|---|---|---|
| FR-01 | UC01; `AuthController`, `User`, `UserRole`; [SD01](../uml/sequence-diagrams/SD01_High_Level_UC01_Auth.puml), [SD03](../uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml), [combined activity](../uml/activity-diagrams/AD_Increment1_Combined.puml), [ERD](../uml/erd_increment1.puml) | Increment 1 (`v0.1.0`) | `src/backend/controllers.py`, `src/backend/registration_service.py`, `src/backend/models.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_registration_service.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-02 | UC01; `AuthController`, `User`; [SD01](../uml/sequence-diagrams/SD01_High_Level_UC01_Auth.puml), [SD03](../uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml) | Increment 1 (`v0.1.0`) | `src/backend/controllers.py`, `src/backend/login_service.py`, `src/backend/models.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_login_service.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-03 | UC01, UC02; `User`, `UserRole`, `AdminUserController`; [SD02](../uml/sequence-diagrams/SD02_High_Level_UC02_UserManagement.puml), [SD04](../uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml) | Increment 1 (`v0.1.0`) | `src/backend/controllers.py`, `src/backend/user_management_service.py`, `src/backend/rbac.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_user_management_service.py`, `src/backend/test_rbac.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-04 | UC01, UC02; `User.hasRole()`, `AuthController`, `AdminUserController`; [SD03](../uml/sequence-diagrams/SD03_Low_Level_UC01_Auth.puml), [SD04](../uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml) | Increment 1 (`v0.1.0`) | `src/backend/controllers.py`, `src/backend/rbac.py`, `src/backend/login_service.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_rbac.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-05 | UC03; `EventController`, `EventService`, `Event`, `EventStatus`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [event creation sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Creation%29%20HL.puml) | Increment 2 (`v0.2.0-design` / `v0.2.0`) | Planned: `EventController`, `EventService`, `Event` | Planned: event creation tests | Design complete; implementation deferred |
| FR-06 | UC03; `EventController`, `EventService`, `Event`, `EventStatus`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [editing & cancellation sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Editing%20%26%20Cancellation%29%20HL.puml) | Increment 2 (`v0.2.0-design` / `v0.2.0`) | Planned: `EventController`, `EventService`, `Event` | Planned: event ownership and status tests | Design complete; implementation deferred |
| FR-07 | UC04; `EventExplorationController`, `EventService`, `Event`, `EventStatus`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [browsing sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Browsing%29%20HL.puml) | Increment 2 (`v0.2.0-design` / `v0.2.0`) | Planned: `EventExplorationController`, `EventService`, `Event` | Planned: event browsing tests | Design complete; implementation deferred |
| FR-08 | UC04; `EventExplorationController`, `EventService`, `Event`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [search sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Search%29%20HL.puml) | Increment 2 (`v0.2.0-design` / `v0.2.0`) | Planned: `EventExplorationController`, `EventService`, `Event` | Planned: event search tests | Design complete; implementation deferred |
| FR-09 | UC04; `EventExplorationController`, `EventService`, `Event`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [viewing sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28Viewing%29%20HL.puml) | Increment 2 (`v0.2.0-design` / `v0.2.0`) | Planned: `EventExplorationController`, `EventService`, `Event` | Planned: event detail tests | Design complete; implementation deferred |
| FR-10 | UC04; `EventExplorationController`, `ApplicationService`, `Event`, `EventApplication`, `ApplicationStatus`; [C3](../uml/C4%20diagrams/C3%20Increment%202.puml), [class diagram](../uml/class%20diagrams/CD%20Increment%202.puml), [application sequence](../uml/sequence%20diagrams/SD%20Increment%202%20%28App%29%20HL.puml) | Increment 2 (`v0.2.0-design` / `v0.2.0`) | Planned: `EventExplorationController`, `ApplicationService`, `EventApplication` | Planned: application eligibility, capacity, and duplicate tests | Design complete; implementation deferred |
| FR-11, FR-12, FR-14 | UC05; planned Increment 3 UML under `uml/increment3/` | Increment 3 (`v0.3.0-design` / `v0.3.0`) | Planned: Application module | Planned: `tests/applications/` | Deferred to Increment 3 |
| FR-13, FR-15–FR-18 | UC06; planned Increment 3 UML under `uml/increment3/` | Increment 3 (`v0.3.0-design` / `v0.3.0`) | Planned: Attendance module | Planned: `tests/attendance/` | Deferred to Increment 3 |
| FR-20 | UC02; `AdminUserController`, `User`, `UserRole`; [SD02](../uml/sequence-diagrams/SD02_High_Level_UC02_UserManagement.puml), [SD04](../uml/sequence-diagrams/SD04_Low_Level_UC02_UserManagement.puml), [ERD](../uml/erd_increment1.puml) | Increment 1 (`v0.1.0`) | `src/frontend/index.html`, `src/backend/controllers.py`, `src/backend/user_management_service.py`, `src/backend/rbac.py`, `src/backend/app.py` | `src/backend/test_controllers.py`, `src/backend/test_user_management_service.py`, `src/backend/test_api_routes.py` | Implemented & Tested (v0.1.0) |
| FR-19, FR-21 | UC07; planned Increment 4 UML under `uml/increment4/` | Increment 4 (`v0.4.0-design` / `v0.4.0`) | Planned: Analytics module | Planned: `tests/analytics/` | Deferred to Increment 4 |

FR-01 registration uses a salted one-way password hash and assigns `VOLUNTEER` server-side by default. Public registration cannot assign privileged roles. The first Administrator is provisioned manually through a guarded setup; subsequent role assignment is administrator-only.

## Non-Functional Requirements (NFR-01–NFR-25)

| Requirement ID | Increment 1 design mapping | Planned verification | Status |
|---|---|---|---|
| NFR-01 | UC01 login flow; `AuthController` | Login latency measurement against requirement target | Verify with implementation |
| NFR-02 | MySQL persistence and backup operations | Backup/retention configuration check | Operational; verify at deployment |
| NFR-03 | Persistence recovery documentation | Restore/recovery exercise | Operational; verify at deployment |
| NFR-04 | Later event/application concurrency | Concurrency tests in later increments | Deferred with affected workflows |
| NFR-05 | UC01/UC02 safe errors | Auth/admin error-response tests | Planned |
| NFR-6* | Platform capacity; source label is malformed | Load test when deployed | Verify; confirm source identifier |
| NFR-7 | System growth | Scale/data-volume tests | Planned for integration |
| NFR-8 | Layerable deployment design | Horizontal scaling test | Planned for deployment |
| NFR-9 | Later event capacity | Event capacity tests | Deferred to Increment 2 |
| NFR-10 | `User.passwordHash`; `AuthController.register()` | Verify salted one-way hashing and no plaintext persistence | Planned: `tests/auth/test_register.py` |
| NFR-11 | HTTPS and protected database deployment | Transport/storage security review | Planned for deployment |
| NFR-12 | UC01/UC02 role checks; `User.hasRole()` | Reject unauthenticated/non-admin protected requests | Planned: `tests/auth/test_rbac.py` |
| NFR-13 | Registration and account-update inputs | Invalid/malicious input tests | Planned: auth/admin test suites |
| NFR-14 | Account/login security events | Audit-event coverage tests | Planned |
| NFR-15 | Minimal `User` attributes and authorized account management | Data-minimization/access review | Planned |
| NFR-16 | Responsive frontend UI | Responsive viewport checks | Frontend implemented; viewport verification pending |
| NFR-17 | Shared role terminology and feedback | UI consistency review | Frontend implemented; review pending |
| NFR-18 | Registration/admin forms | Field-level validation tests | Client-side validation implemented; automated verification pending |
| NFR-19 | Controller-to-entity design separation | UML/code responsibility review | Designed; verify against implementation |
| NFR-20 | Secret-safe logging policy | Log inspection tests | Planned |
| NFR-21 | Critical workflow automation | Auth/RBAC automated test suite | Planned: `tests/auth/`, `tests/admin/` |
| NFR-22 | This plan, architecture and UML artifacts | Documentation link/completeness review | Design documentation |
| NFR-23 | Supported browser requirement | Browser compatibility checks | Planned for frontend |
| NFR-24 | MySQL and data-access portability | Migration/restore portability exercise | Planned for deployment |
| NFR-25 | Event/user time-zone behavior | Date/time integration tests | Deferred with event features |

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

