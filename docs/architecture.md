# System Architecture — Increment 1 (v0.1.0)

## Scope and technology

Increment 1 (`v0.1.0`) implements the account, authentication, and administrator role-management slice as a Python backend, a browser demo at `src/frontend/index.html`, and MySQL-oriented persistence services. Automated tests are provided under `src/backend/test_*.py`. The WSGI app is wired around injected DB-API services; this repository has no configured MySQL driver or connection factory.

Increment 1 covers **UC01 User Account & Authentication**, **UC02 User Management & RBAC**, and the persistence entities in the Increment 1 ERD: `Role`, `User`, and `UserSession`. Each user has one role; a user may have zero or more persisted sessions. UC03–UC07 remain deferred across Increments 2–4 (`v0.2.0`–`v0.4.0`): Events & Exploration; Applications, Tasks & Attendance; and Statistics & Analytics. The implemented backend modules are `src/backend/app.py`, `controllers.py`, `registration_service.py`, `login_service.py`, `user_management_service.py`, `rbac.py`, `bootstrap_admin.py`, and `models.py`.

## Simplified architectural structure

1. **Presentation / Boundary:** `src/frontend/index.html` provides the Increment 1 registration, login/logout, and administrator user-management demo UI. It communicates with the WSGI API using JSON requests.
2. **Control Layer:** `AuthController` handles `register()`, `login()`, and `logout()`. `AdminUserController` handles administrator-only `viewUsers()` and `assignRole()` operations.
3. **Domain / Entity Layer:** `User` holds `id`, `name`, `email`, `passwordHash`, and one role reference; its helper methods are `verifyPassword()` and `hasRole()`. `Role` defines the three supported roles. `UserSession` represents a user's persisted authentication session.
4. **Persistence (MySQL):** Stores `roles`, `users`, and `user_sessions`. The user table has a unique email and salted one-way `password_hash`; each user references exactly one role. Session rows store a unique token hash and creation, expiry, and revocation timestamps.

## Registration, roles, and persisted sessions

Public registration accepts a name, email, and password. The backend validates and sanitizes the input, enforces valid unique email, hashes the password using a salted one-way algorithm (NFR-10), and always assigns `VOLUNTEER`. It ignores or rejects any client-supplied role. Plaintext passwords are never stored.

`AuthController.login()` verifies the password hash and establishes a persisted `UserSession`. The database stores the token hash rather than the bearer token, together with creation, expiry, and revocation timestamps. Requests are authenticated against a non-revoked, unexpired session. `AuthController.logout()` revokes the active session. The implementation stores a SHA-256 digest of the bearer token rather than the token itself.

The first Administrator is created manually through a guarded one-time setup, never through public registration. Setup requires protected one-time authorization, refuses to run if an Administrator already exists, serializes concurrent attempts, and consumes the authorization. Thereafter, only an authenticated Administrator may call `AdminUserController.assignRole()`. The backend validates the requested value against `UserRole` and uses `User.hasRole()` for RBAC checks (FR-04, NFR-12). Public registration cannot grant Administrator or Event Organizer privileges.

## Persistence and security

The `roles` table contains the three supported roles. The `users` table has a primary key, unique `email`, required `password_hash`, required role foreign key, and creation/update timestamps. The `user_sessions` table belongs to one user and stores a unique token hash with creation, expiry, and optional revocation timestamps. MySQL access is limited to the backend and uses parameterized statements. HTTPS/TLS protects data in transit; appropriate encryption or access controls protect data at rest (NFR-11).

Use safe user-facing errors without exposing internal details (NFR-05), validate and sanitize inputs (NFR-13), record security-relevant events without passwords or authentication secrets (NFR-14, NFR-20), and collect only necessary account data (NFR-15). Responsive UI, consistent navigation, and field-level validation feedback are required (NFR-16–NFR-18). Automated auth, model, API-route, and RBAC tests are implemented under `src/backend/test_*.py` (NFR-21). The login performance target (NFR-01) still requires measurement. Backup and recovery constraints (NFR-02, NFR-03) are operational requirements and do not add tables to the Increment 1 account model.

Email Service notifications, including registration verification and application status messages, are deferred to later increments; email is not part of Increment 1 account registration. Provider selection and configuration remain future integration decisions.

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

