# Testing

# Increment 1 Test Plan

The repository includes a dependency-free Python backend test suite. The frontend is a static HTML/CSS/JavaScript page and has no package manifest, build command, or frontend test runner. The frontend changes in the redesign were not covered by automated browser tests. See the dated evidence below; planned cases remain specifications until a test runner is added.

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
| API integration against live backend/database | Not run | No configured DB-API connection factory or selected MySQL driver is provided in this checkout. Existing backend route tests use injected services/connections. |
| Responsive/browser and console checks | Pending | Source includes responsive breakpoints and keyboard/focus states, but no browser session or viewport test was available. |
| Manual frontend/API flows | Pending | Requires serving the WSGI app with a configured MySQL-compatible connection. |

NFR-01 login latency, NFR-11 transport/storage protection, NFR-14 audit coverage, and NFR-20 secret-free logs require integration/deployment verification in addition to unit tests.
