# Installation and Local Development

This guide describes the repository's current local setup. The revised ZIP mentioned in the v1.0.1 request was not present in the workspace, so this guide was written from the checked-in configuration and implementation rather than copied from that archive.

## Prerequisites

- Git and a shell. The commands below use Windows PowerShell from the repository root.
- Python 3.11 for local backend parity with the `python:3.11-slim` image in `Dockerfile`. The backend uses `enum.StrEnum` (Python 3.11+). The pinned [Connector/Python 26.10.0](https://pypi.org/project/mysql-connector-python/26.10.0/) metadata lists Python 3.10 through 3.14; [Waitress 3.0.2](https://pypi.org/project/waitress/3.0.2/) requires Python 3.9+. Python 3.12 was used in a historical MySQL verification and Python 3.14 ran the current unittest suite in this workspace.
- MySQL 8.0.16 or later for a local database. The schema relies on enforced `CHECK` constraints. Docker Engine or Docker Desktop with Docker Compose v2 is needed only for the container workflow.
- No Node.js installation is needed for the static frontend. The repository has no frontend package manifest or build step.

## Preview the frontend by itself

From the repository root, serve the static files with Python's built-in HTTP server:

```powershell
python -m http.server 5500 --directory src/frontend
```

Open <http://localhost:5500/>. This is a static preview; account, event, participation, and statistics API requests need the backend. The HTML, CSS, and JavaScript are in `src/frontend/`.

## Install and run the backend locally

Create and activate a virtual environment, then install the pinned dependencies:

```powershell
python -m venv "$env:LOCALAPPDATA\evms-venv"
& "$env:LOCALAPPDATA\evms-venv\Scripts\Activate.ps1"
python -m pip install -r requirements.txt
```

Prepare MySQL as described in [Database setup](../src/database/README.md#setup). The setup scripts create `event_volunteer_management`, its tables, and the three role rows. For an existing Increment 2 database, follow the [migration instructions](../src/database/README.md#setup). Use a local application account with the privileges required by the backend; do not run the application as the MySQL root account.

Configure the backend's database connection using `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`. Environment values take precedence over matching settings in `src/database/.env`. That file is local configuration and should not be committed. Example for a local PowerShell session:

```powershell
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "3306"
$env:DB_NAME = "event_volunteer_management"
$env:DB_USER = Read-Host "Local database user"
$secret = Read-Host "Database password" -AsSecureString
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
try {
    python src/backend/run_server.py
} finally {
    Remove-Item Env:DB_PASSWORD -ErrorAction SilentlyContinue
    Remove-Variable secret -ErrorAction SilentlyContinue
}
```

The server listens at <http://127.0.0.1:8000/> by default. `HOST` and `PORT` can override the bind address and port. For TLS-verified MySQL connections, the implementation also accepts `DB_SSL_MODE` (`VERIFY_CA` or `VERIFY_IDENTITY`) and `DB_SSL_CA` (path to the CA file). Do not put credentials in source control or paste them into shared logs.

## Create the first administrator

Public signup always creates a Volunteer, so a new database has no administrator. Create the first one once, after the schema and role seed are applied.

For a local backend, set the same `DB_*` variables as above and run this from the repository root:

```powershell
python src/backend/bootstrap_admin.py
```

For Docker Compose, run it inside the backend container while the stack is up:

```powershell
docker compose exec backend python src/backend/bootstrap_admin.py
```

The command asks for a name, email, and password (at most 1,024 characters, the same limit as login). The password is not displayed and is stored only as a salted hash. If an administrator already exists, the command changes nothing.

Then sign in at the application's home page. To create an organizer, register a normal account and have the administrator change its role to Event Organizer. That user should then sign in again to see the organizer screens.

## Run the complete application with Docker Compose

Docker Compose starts MySQL 8.0, the Python backend, and the Nginx frontend/reverse proxy. The database initialization scripts run when the named database volume is first created. The app is served at <http://localhost:8080/>.

Set local secrets in the PowerShell process before starting the stack. Compose also reads a root `.env` file if you prefer an untracked local file:

```powershell
$env:DB_PASSWORD = Read-Host "Compose database password"
$env:MYSQL_ROOT_PASSWORD = Read-Host "Compose MySQL root password"
docker compose up --build
```

The Compose defaults are for disposable local development only. The database is not published on a host port. Stop with Ctrl+C. `docker compose down` removes the containers and keeps the `mysql_data` volume. The schema and seed scripts will not rerun for an already initialized volume.

## Deployment configuration

The application is hosted on [Render](https://gp08-event-and-volunteer-management.onrender.com/). On 31 December 2026 the site answered over HTTPS and redirected HTTP requests to HTTPS. The repository has no provider-specific manifest (such as a Render Blueprint), so the services are created by hand. The hosted site uses one public service built from the backend, which serves both the pages and the API, and a separate MySQL service. A second public service built from `Dockerfile.frontend` is optional.

Configure the backend with `HOST=0.0.0.0`, the platform-provided `PORT`, and `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`. If you use the separate frontend, configure it with `BACKEND_HOST` set to the backend's reachable `hostname:port`; its `PORT` is also configurable. Keep credentials in the provider's secret settings. Where the managed database requires certificate validation, configure `DB_SSL_MODE=VERIFY_IDENTITY` and `DB_SSL_CA` to the mounted CA certificate path. Initialize the managed database with `src/database/schema.sql` and `src/database/seed.sql` before the application connects. Give the application account only the database privileges it needs.

For a database created before 31 December 2026, also run `src/database/attendance_status_migration.sql` once. See the [database guide](../src/database/README.md#files).

On [Render](https://render.com/docs/multi-service-architecture), put a separate backend and frontend in the same region and set `BACKEND_HOST` to the backend's private address and port. On [Railway](https://docs.railway.com/networking/private-networking), use the backend's private DNS name and port. The provider ends public TLS at its edge; local Compose serves plain HTTP. Free plans can sleep and have resource limits, so they suit demos. Check the database provider's current cost, networking and certificate requirements.

## Tests

Install the dependencies above, then run the full suite from the repository root in PowerShell:

```powershell
$env:PYTHONPATH = "src/backend"
python -m unittest discover -s tests -t . -p "test_*.py"
```

Optional MySQL checks are controlled by environment variables documented in [Testing](testing.md#running-the-tests). They require a separate test database setup.
