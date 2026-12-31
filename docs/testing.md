# Testing

## Audit corrections verification (31 December 2026)

These results cover the corrections made after the final project audit. They replace the older test counts below.

| Test level | Check | Result |
|---|---|---|
| Unit, service and route | Full discovery | 276 found; 246 passed; 30 opt-in tests skipped; no failures |
| Integration (API and MySQL 8.0.40) | `tests/test_increment2_mysql.py` | 29 of 29 passed |
| Database (MySQL 8.0.40) | `tests.test_database`, including `MySQLCheck` | 6 of 6 passed |
| Database | `attendance_status_migration.sql` on the previous schema | Ran without errors; the Present/Absent check was added |
| JavaScript syntax | `node --check` on `events.js` and the script in `index.html` | Passed |
| Browser (headless Chrome, scripted) | Administrator: load more than 100 users, edit and delete an account, refuse to delete an account with records | Passed |
| Browser (headless Chrome, scripted) | Organizer: assign a task, record attendance and hours, see statistics update, reload and see saved records | Passed |
| Browser (headless Chrome, scripted) | Sign-in, administrator, organizer and volunteer pages at 320px width | No content wider than the screen |

New tests cover account editing and deletion, saved tasks and attendance, paging, the password length limit, and access by the wrong role or a different organizer.

**Not checked:** the Docker images were not rebuilt, and these changes were not tested on the hosted site. The browser script was a one-time check and is not part of the repository. Firefox, Safari, Edge, load, backups and recovery were not tested.

## Increment 4 frontend implementation (v0.4.0)

| Check | Result | Evidence / limitation |
|---|---|---|
| JavaScript syntax | Passed | Extracted the page's inline script and checked it with `node --check`. |
| HTML parsing | Passed | Python standard-library `html.parser` parsed `src/frontend/index.html` without errors. |
| Existing backend regression suite | Not rerun for this frontend change | The recorded Increment 4 backend discovery remains 259 tests: 231 passed, 28 opt-in MySQL tests skipped, zero failures/errors. |
| Frontend automated tests/build | Not available | No frontend package manifest, build script, or browser test runner is configured. |
| Browser/responsive/console verification | Not run | No browser automation or interactive browser session was available. |
| Statistics API integration | Source integration completed | At the v0.4.0 checkpoint, Administrator and Organizer pages called the existing endpoints. Final local browser/MySQL verification is recorded under v1.0.0 below. |

At the v0.4.0 frontend checkpoint, the Administrator panel had optional date filters, response-shaped metric cards, and loading, empty, invalid-range, and integration-error states; its request was not yet connected. Later integration connected it and added the Organizer FR-19 view. The v1.0.0 verification below supersedes this checkpoint's pending status.

## Increment 4 backend verification

The requested command `python -m unittest discover -s src/backend -p "test_*.py" -v` discovered **259 tests: 231 offline unit/service/route tests passed, 28 opt-in MySQL integration tests skipped, zero failures or errors**. Coverage includes report model serialization, event and platform aggregates, zero-activity defaults, role/ownership checks, date validation, route validation, and the prior Increment 1-3 tests. The automated Increment 4 MySQL integration case was skipped in this run. Manual local browser end-to-end verification against XAMPP MySQL is recorded below as a separate verification activity.

| Run | Passed | Skipped | Coverage / result |
|---|---:|---:|---|
| Full unittest discovery at the v0.4.0 checkpoint | 231 | 28 | 259 discovered; zero failures/errors. FR-19/FR-21 service, route and offline aggregation tests included. |
| Increment 4 live MySQL integration | Not run at this checkpoint; [passed later](#live-mysql-verification-31-december-2026) | Opt-in | `test_increment2_mysql.py::test_increment4_event_and_platform_statistics`; requires `RUN_INCREMENT2_MYSQL=1` and disposable MySQL credentials. |
| Increment 4 SQL smoke | Not run at this checkpoint; [run later](#live-mysql-verification-31-december-2026) | ? | `increment_4_smoke.sql` is read-only. `seed.sql` creates roles only; event and participation fixture rows are needed for FR-19 rows. |

The Increment 4 backend provides `GET /api/organizer/events/{event_id}/statistics` and `GET /api/admin/statistics`. Reports aggregate existing `users`, `events`, `event_applications`, and `attendance` rows; no report table is created. Date-bounded FR-21 application/attendance metrics follow the related event date, while user counts remain platform-wide. Both browser pages call the corresponding endpoints and render returned values.

<a id="final-integration-verification"></a>

## Final integration verification (`v1.0.0`)

Manual local browser end-to-end verification is complete for all four increments and functional requirements FR-01–FR-21. The browser used the Python WSGI API at `http://127.0.0.1:8000/` with the XAMPP MySQL database `event_volunteer_management`.

| Verification | Result | Scope / notes |
|---|---|---|
| Manual local browser end-to-end | Completed | All four increments and FR-01–FR-21 against the local WSGI API and XAMPP MySQL database. |
| Event Organizer participation statistics (FR-19) | Completed | `events.html` loaded and rendered event application, attendance and volunteer-hour metrics from `GET /api/organizer/events/{event_id}/statistics`. |
| Administrator platform statistics (FR-21) | Completed | `index.html` loaded and rendered platform metrics from `GET /api/admin/statistics`, including optional date filters. |
| Backend unittest discovery | 259 discovered; 231 passed; 28 skipped | 231 offline unit/service/route tests passed with zero failures/errors. The 28 opt-in MySQL integration tests were skipped. |

This manual local end-to-end verification is separate from automated opt-in MySQL test execution: the 28 MySQL integration cases were skipped by unittest discovery. Local browser/MySQL verification establishes the tested workflows in this development environment. It does not establish production hosting, TLS, React migration, external email or backup-provider readiness, or broader cross-browser, load, recovery and security properties.

## Live MySQL verification (31 December 2026)

The opt-in tests ran against a disposable MySQL 8.0.46 server.

| Test level | Check | Result |
|---|---|---|
| Unit, service and route | Full discovery | 264 found; 236 passed; 28 opt-in tests skipped |
| Integration (API and MySQL) | `tests/test_increment2_mysql.py` | 27 of 27 passed |
| Database | `tests.test_database.MySQLCheck` | 1 of 1 passed |
| Database | SQL smoke scripts for Increments 1-4 | Ran without errors. The Increment 4 script ran on a seeded database with no events, so its totals were zero. |

**Failure found and corrected:** the first run passed 26 of 27 integration tests. `test_increment4_event_and_platform_statistics` counted every event on 2032-05-12, a date that other tests in the shared schema also use. The test now uses its own date. The application code was correct.

**Concurrency:** the 27 passing integration tests include nine race tests and one snapshot test on separate MySQL connections. They cover the last available place, capacity reduction, cancellation, approvals, task assignment, attendance and volunteer hours (NFR-04, NFR-9). They do not measure load.

**After the PR #35 review:** the administrator setup command gained a 1,024-character password limit, the same as login, and two regression tests. This raised the offline total from 262 to 264. The offline suite was rerun after this change; the live MySQL tests were not.

### Time zone verification

MySQL sessions use UTC, and `formatTimestamp` in `events.js` converts API timestamps to the browser's local time (NFR-25). A scripted Node.js check of this function showed 13:59 UTC as 4:59 PM in Asia/Amman. This check is not part of the automated suite, and the display was not checked in a browser.

The repository has no automated browser suite.

<a id="increment-3-backend-verification"></a>

## Previous Increment 3 backend verification

At the recorded Increment 3 checkpoint, backend unittest discovery found 249 tests: **222 passed, 27 opt-in MySQL tests skipped, zero failures or errors**. `pytest` was also attempted, but pytest is not installed in the current Python environment (`No module named pytest`).

| Run | Passed | Time | Coverage |
|---|---:|---:|---|
| Recorded Increment 3 offline discovery | 222 | 1.449 s | 249 discovered, 27 opt-in skips. Includes organizer event listing, role and owner filtering, Volunteer Workspace routes, identity overrides, Decimal validation and sanitized database failures. |
| `pytest -q src/backend` | Not available | — | Attempted; pytest is not installed. |

An earlier run for commit `0b39d56` used Python 3.12 and isolated MySQL 8.0.46. That historical verification passed 218 offline tests, 26 WSGI/MySQL tests and one `MySQLCheck` (245 distinct passing tests). It is separate from the current discovery count above.

The earlier separate-connection integration run tested last-place submissions, capacity reductions, cancellation, competing approvals, conflicting decisions and approval racing task assignment. Concurrent attendance writes left one record. Racing status and hours updates preserved both changes. The two-organizer regression stored 2.25 and 3.50 hours for the same volunteer on different events and returned a final total of 5.75. Injected commit failures rolled back attendance and hours changes.

The earlier FR-18 snapshot test committed 7.25 hours through another connection after the first history read. The first response showed 0.00 for both record and total. The next showed 7.25 for both. These checks exercise the WSGI API and MySQL. Increment 3 browser integration was completed for the Volunteer Workspace and Organizer Volunteer Coordination workflows; production deployment, cross-browser support and production load remain unverified.


### Database initialization and migration

Use a disposable MySQL server for verification. The [database scripts](../src/database/) select `event_volunteer_management` explicitly. The migration and smoke runs below are separate from the automated test counts.

| Starting point | Verified sequence | Smoke scripts passed |
|---|---|---|
| Fresh Increment 3 | Run `schema.sql`, then `seed.sql` as in [setup](../src/database/README.md#setup). Verify seven tables and three roles. | Increments 1, 2 and 3 |
| Historical Increment 2 | Initialize with `schema.sql` from `ef570da`, seed roles and create accounts, sessions, an event and a Pending application. Save row snapshots. | Increments 1 and 2 |
| Upgrade from Increment 2 | Apply current `schema.sql` to add missing tables, then run [increment_3_migration.sql](../src/database/increment_3_migration.sql) once to replace the Pending-only check. Compare complete rows. | Increments 1, 2 and 3 |

All **eight** [smoke-script executions](../src/database/README.md#running-the-smoke-checks) passed and fixture rollback was verified. The upgrade preserved 3 roles, 3 users, 3 sessions, 1 event and 1 application exactly. Existing organizer and volunteer sessions then approved and retrieved the migrated application. Checks covered application and attendance uniqueness, foreign keys, event and application status constraints and non-negative hours. At that time only the backend validated Present and Absent. The current schema also checks them; existing databases need [attendance_status_migration.sql](../src/database/attendance_status_migration.sql).

## Running the tests

Install [dependencies](../requirements.txt) with `python -B -m pip install -r requirements.txt` at the repository root. Tests now live in the root `tests/` package. Run these PowerShell examples from the repository root in a dedicated terminal.

```powershell
$env:PYTHONPATH = "src/backend"
$env:RUN_MYSQL_CHECK = "0"
$env:RUN_INCREMENT2_MYSQL = "0"
python -m unittest discover -s tests -t . -p "test_*.py"
```

The latest full discovery run found 276 tests, passed 246 and skipped 30 opt-in checks. The current environment does not include pytest. To run the single read-only MySQL check, configure the five [DB settings](../README.md#running-the-backend-locally) for a seeded local database in this shell.

```powershell
$env:RUN_MYSQL_CHECK = "1"
try {
    python -m unittest -v tests.test_database.MySQLCheck
} finally {
    $env:RUN_MYSQL_CHECK = "0"
}
```

For the 29 integration tests, use a dedicated local MySQL account allowed to create a database, tables, indexes and foreign keys and read/write fixture rows. The suite connects to `127.0.0.1` with separate test settings. Each run creates and retains a new `gp08_i2_test_<random ID>` schema. It skips the project database selection statements, seeds roles and creates fresh accounts. No running WSGI server or existing project schema is required.

```powershell
$env:RUN_INCREMENT2_MYSQL = "1"
$env:MYSQL_TEST_PORT = "3306"
$env:MYSQL_TEST_USER = Read-Host "Local MySQL test user"
$secret = Read-Host "Test database password" -AsSecureString
$env:MYSQL_TEST_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
try {
    python -m unittest -v tests.test_increment2_mysql
} finally {
    $env:RUN_INCREMENT2_MYSQL = "0"
    Remove-Item Env:MYSQL_TEST_PASSWORD
    Remove-Variable secret
}
```

### UC05 and UC06 API demo

Use the isolated integration setup above. To run just the demo, replace the full integration command inside its `try` block with the following command. The test creates fixtures and checks responses directly through WSGI.

```powershell
python -m unittest -v tests.test_increment2_mysql.Increment2MySQL.test_increment3_application_to_participation
```

To walk through the same [API contracts](architecture.md#increment-3-api) on a disposable [local server](../README.md#running-the-backend-locally), use separate bearer tokens for each account.

1. Register users, promote an organizer through the administrator API and sign in again. Create a two-place event, edit its location and submit one application from each of two Volunteers using `POST /api/events/{event_id}/applications` with `{}`.
2. **UC05.** List applications as the owner. Another organizer should receive 403. Use the returned application IDs to approve one and reject the other. Check each personal status and one available place. A second decision should return 409.
3. **UC06.** Use the approved volunteer ID to assign a task. Verify the personal task list. Record Present attendance, PATCH 2.75 hours and check that the personal history and total both show `"2.75"`. The rejected volunteer should have empty lists and `"0.00"` total. Assigning them a task should return 409.

## Increment 2 verification

The later Increment 2 compatibility run used Python `unittest` and isolated MySQL 8.0.46 instances. The [AI development log](ai_development_log.md#increment-log) also records the earlier 136-test baseline. Counts below are distinct tests across separate runs.

| Suite | Passed | Evidence |
|---|---:|---|
| Offline | 127 | 54 original tests, 1 [role tuple regression](../tests/test_user_management_service.py), 5 connector tests, 14 event model, 18 organizer, 15 exploration and 20 submission tests |
| Existing live check | 1 | [Prepared read and seeded Volunteer role](../tests/test_database.py) |
| Increment 2 live | 11 | [MySQL integration suite](../tests/test_increment2_mysql.py), including promotion through both administrator endpoints and unauthorized attempts |
| **Total** | **139** | Repeated executions counted once |

The offline suite includes in-memory SQLite exploration fixtures and a simulated contention test. The 11 integration tests call the WSGI application and actual services using MySQL. They cover schema and role checks, registration, login, logout, ownership, all seven event routes, generated IDs and timestamps, persistence, duplicate protection, cancellation and rollback. A duplicate submission also verifies rollback of an uncommitted change before connection cleanup.

The isolated suite creates its first administrator with the bootstrap helper. Organizer fixtures start as registered Volunteers. Both `PATCH /api/admin/users/{user_id}/role` and `POST /api/admin/users/role` returned 200 with the requested role. A separate connection confirmed persistence. Each promoted user signed in and created an event (201) with the correct owner. Missing or invalid sessions returned 401 and non-administrators received 403 on both routes. The target remained a Volunteer after denied attempts.

Three races use separate InnoDB connections and a barrier to align requests. MySQL enforces locking. Two applicants for one place produce one 201 and one 409. A reduction competing with submission must leave the count within capacity. Cancellation must leave the event cancelled and retain any submission that committed first. The tests check final database state with bounded connection, lock and worker waits.

These results cover backend behavior. Browser integration, network-level HTTP, production load, comprehensive security testing, backups and recovery still need separate verification. See [requirements coverage](traceability_matrix.md).

## Increment 1 Test Plan

The following table records planned expectations. Some operational checks, including audit logging, require additional evidence. The static frontend has no automated browser test runner.

| Test | Expected result |
|---|---|
| Valid public registration | Creates one user with unique email, `VOLUNTEER` role, active status, and salted password hash; plaintext password is absent from persistence/logs. |
| Client submits `ADMINISTRATOR` or `EVENT_ORGANIZER` during public signup | Role field is ignored or rejected; persisted role is always `VOLUNTEER`. |
| Invalid name/email/password or duplicate email | Registration is rejected with safe field-level feedback; no user/session row is created. |
| Valid login | Correct hash verification creates a persisted session with token hash and expiry; identity and role are returned. |
| Invalid password, unknown email, inactive account, expired/revoked session | Authentication is rejected without revealing whether an account exists or exposing internal errors. |
| Logout | Session is revoked; subsequent validation fails. |
| Protected operation without valid session | Backend denies access. |
| Non-administrator attempts list/view/update/role assignment | Backend denies access and writes an audit event. |
| Administrator updates permitted account fields or role | Valid data and one of the three roles are persisted; audit event is written. |
| Initial administrator setup with valid one-time secret and no administrator | Creates exactly one administrator transactionally and consumes authorization. |
| Initial administrator setup with invalid/reused secret or existing administrator | Fails without creating another privileged account; concurrent attempts cannot create multiple administrators. |
| Input injection / malformed payload checks | Inputs are validated/sanitized; database operations remain parameterized. |

## Frontend redesign verification (Increment 1, v0.1.0)

| Check | Result | Evidence / limitation |
|---|---|---|
| Frontend build | Not applicable | Static `src/frontend/index.html`; no frontend package manifest or build script exists. |
| Frontend automated tests | Not run | No frontend test framework or browser automation setup exists. |
| Backend regression suite | Passed (54 tests) | `python -m unittest discover -s src/backend -p "test_*.py" -v`; completed 2026-12-10 with `OK` (1.700s). |
| API integration against live backend/database | Not run during the redesign | The later Increment 2 suite exercised WSGI with MySQL directly. Browser integration remains pending. |
| Responsive/browser and console checks | Pending | Source includes responsive breakpoints and keyboard/focus states, but no browser session or viewport test was available. |
| Manual frontend/API flows | Pending | Requires serving the WSGI app with a configured MySQL-compatible connection. |

NFR-01 login latency, NFR-11 transport/storage protection, NFR-14 audit coverage, and NFR-20 secret-free logs require integration/deployment verification in addition to unit tests.
