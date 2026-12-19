# Testing

## Increment 2 verification

The recorded runs used Python `unittest` and isolated MySQL 8.0.46 instances. Counts below are distinct tests across separate runs.

| Suite | Passed | Evidence |
|---|---:|---|
| Offline | 127 | 54 original tests, 1 [role tuple regression](../src/backend/test_user_management_service.py), 5 connector tests, 14 event model, 18 organizer, 15 exploration and 20 submission tests |
| Existing live check | 1 | [Prepared read and seeded Volunteer role](../src/backend/test_database.py) |
| Increment 2 live | 11 | [MySQL integration suite](../src/backend/test_increment2_mysql.py), including promotion through both administrator endpoints and unauthorized attempts |
| **Total** | **139** | Repeated executions counted once |

The offline suite includes in-memory SQLite exploration fixtures and a simulated contention test. It verifies that Pending applications reduce available capacity, full events are excluded from browse/search, and capacity cannot be reduced below existing Pending reservations. The 11 integration tests call the WSGI application and actual services using MySQL. They cover schema and role checks, registration, login, logout, ownership, all seven event routes, generated IDs and timestamps, persistence, duplicate protection, cancellation and rollback. A duplicate submission also verifies rollback of an uncommitted change before connection cleanup.

The isolated suite creates its first administrator with the bootstrap helper. Organizer fixtures start as registered Volunteers. Both `PATCH /api/admin/users/{user_id}/role` and `POST /api/admin/users/role` returned 200 with the requested role. A separate connection confirmed persistence. Each promoted user signed in and created an event (201) with the correct owner. Missing or invalid sessions returned 401 and non-administrators received 403 on both routes. The target remained a Volunteer after denied attempts.

Three races use separate InnoDB connections and a barrier to align requests. MySQL enforces locking. Two applicants for one place produce one 201 and one 409. A reduction competing with submission must leave the count within capacity. Cancellation must leave the event cancelled and retain any submission that committed first. The tests check final database state with bounded connection, lock and worker waits.

These results cover backend behavior. Browser integration, network-level HTTP, production load, comprehensive security testing, backups and recovery still need separate verification. See [requirements coverage](traceability_matrix.md).

### Running the tests

Install [dependencies](../requirements.txt) with `python -B -m pip install -r requirements.txt` at the repository root. Run these PowerShell examples in a dedicated terminal. The first block changes into the directory used by the remaining examples.

```powershell
Set-Location src/backend
$env:RUN_MYSQL_CHECK = "0"
$env:RUN_INCREMENT2_MYSQL = "0"
python -B -m unittest discover -v
```

Offline discovery includes 139 tests and skips the 12 opt-in checks. To run the single read-only check, configure the five [DB settings](../README.md#running-the-backend-locally) for a seeded local database in this shell.

```powershell
$env:RUN_MYSQL_CHECK = "1"
try {
    python -B -m unittest -v test_database.MySQLCheck
} finally {
    $env:RUN_MYSQL_CHECK = "0"
}
```

For the 11 integration tests, use a dedicated local MySQL account allowed to create a database, tables, indexes and foreign keys and read/write fixture rows. The suite connects to `127.0.0.1` with separate test settings. Each run creates and retains a new `gp08_i2_test_<random ID>` schema. It skips the project database selection statements, seeds roles and creates fresh accounts. No running WSGI server or existing project schema is required.

```powershell
$env:RUN_INCREMENT2_MYSQL = "1"
$env:MYSQL_TEST_PORT = "3306"
$env:MYSQL_TEST_USER = Read-Host "Local MySQL test user"
$secret = Read-Host "Test database password" -AsSecureString
$env:MYSQL_TEST_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
try {
    python -B -m unittest -v test_increment2_mysql
} finally {
    $env:RUN_INCREMENT2_MYSQL = "0"
    Remove-Item Env:MYSQL_TEST_PASSWORD
    Remove-Variable secret
}
```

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
