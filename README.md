# GP-08-event_and_volunteer_management_system

# Event & Volunteer Management System

**Live Application:** https://gp08-event-and-volunteer-management.onrender.com/

*(Note: Hosted on Render's free tier; initial page loads may take 30–50 seconds if the server has spun down due to inactivity.)*

## 10.1 Group Information
Group Number: 8
Case-Study Title: Event & Volunteer Management System
Course & Instructor: Software Engineering (CS13477) - Samer ElKababji
Name: Layan Alquardahji          StudentId: 20241109
Name: Layan Sanabrah             StudentId: 20230638
Name: Leen Qasem                 StudentId: 20230105
Name: Layan Abusalah             StudentId: 20241108

## 10.2 Project Overview
* **System Purpose:** Centralizes event organization and volunteer coordination into one web platform, replacing fragmented tools like spreadsheets, online forms, and messaging apps.
* **Expected Final Outcome:** A functional web application supporting Administrators, Event Organizers, and Volunteers from event creation and registration through task assignment, attendance tracking, and volunteer hour reporting.
* **Main Technologies & Tools:** HTML, CSS, JavaScript, Python, MySQL, Git & GitHub, PlantUML. The frontend uses vanilla HTML, CSS and JavaScript, not React.

---

## 10.3 Architecture and Diagrams
* **System Architecture Diagrams:** [C1 System Context (Final)](uml/C4%20diagrams/C1%20Final.puml) ([PNG](uml/C4%20diagrams/rendered/C1%20Final.png)), [C2 Container (Final)](uml/C4%20diagrams/C2%20Final.puml) ([PNG](uml/C4%20diagrams/rendered/C2%20Final.png)), [C3 Component Increment 1](uml/C4%20diagrams/C3%20Increment%201.puml), [C3 Component Increment 2](uml/C4%20diagrams/C3%20Increment%202.puml), [C3 Component Increment 3](uml/C4%20diagrams/C3%20Increment%203.puml), and [C3 Component Increment 4](uml/C4%20diagrams/C3%20Increment%204.puml) document the system context, container design, and backend component evolution through UC07.
* **Use Case Diagrams:** [UCD Increment 1](uml/use%20case%20diagrams/UCD%20Increment%201.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%201.png)), [UCD Increment 2](uml/use%20case%20diagrams/UCD%20Increment%202.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%202.png)), [UCD Increment 3](uml/use%20case%20diagrams/UCD%20Increment%203.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%203.png)), [UCD Increment 4](uml/use%20case%20diagrams/UCD%20Increment%204.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%204.png)), and [UCD Overall Increment 4](uml/use%20case%20diagrams/UCD%20Overall%20Increment%204.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Overall%20Increment%204.png)) map the system's role interactions through Increment 4.
* **Class Diagrams:** CD Increment 1-4 document the evolving account, event, participation and report model; see [CD Increment 4](uml/class%20diagrams/CD%20Increment%204.puml).
* **Sequence Diagrams:** [`uml/sequence diagrams/`](uml/sequence%20diagrams/) contains high- and low-level workflows through Increment 4 statistics.
* **Activity Diagrams:** [`uml/activity diagrams/`](uml/activity%20diagrams/) covers authentication, events, applications, tasks and attendance, plus [Increment 4 participation statistics](uml/activity%20diagrams/AD%20Increment%204%20%28Participation%20Statistics%29.puml) and [platform statistics](uml/activity%20diagrams/AD%20Increment%204%20%28Platform%20Statistics%29.puml).
* **Entity-Relationship (ER) Diagrams:** [`uml/entity relationship diagrams/`](uml/entity%20relationship%20diagrams/) includes cumulative ERDs through Increment 4; reports add no physical tables.

---

## 10.4 Repository Structure
* `/docs` - Requirements, [installation guide](docs/installation.md), system architecture, incremental development plan, traceability matrix, AI development log, and [Use Case Descriptions](docs/use_case_descriptions.md), including the v0.2.0-design scope.
* `/uml` - Editable PlantUML sources and rendered PNGs for Increments 1-4, including UCD, C3, class, sequence, activity, ERD and deployment diagrams.
* `/prompts` - Mandatory task prompt records for AI-assisted increments.
* `/src/frontend` - Static HTML/CSS/JavaScript account, administration, event, participation and statistics workflows. FR-19 organizer statistics and FR-21 administrator statistics use same-origin backend API requests.
* `/src/backend` - Python WSGI API, authentication, event and participation services, and Increment 4 analytics service/controller/routes. Automated tests are in [`/tests`](tests/).
* `/src/database` - MySQL schema, role seed, parameterized operations through Increment 4, migrations and smoke checks.

### Previewing the frontend

For a visual-only frontend preview, run from the repository root:

```powershell
python -m http.server 5500 --directory src/frontend
```

Open <http://localhost:5500/> for the static preview. Sign-in, administration, event and statistics API requests require the WSGI server below.

### Running the backend locally

Use Python 3.11 (the recommended and Docker-aligned version). Use a running local MySQL 8 server and PowerShell at the repository root. Python 3.11 matches the Docker image and is required by `enum.StrEnum` in the backend. See the [installation guide](docs/installation.md) and follow the [database setup](src/database/README.md#setup) first to create the tables and seed roles. For an existing Increment 2 installation, follow the [upgrade sequence](docs/testing.md#database-initialization-and-migration) before running the API. Install the pinned connector and start the server in a dedicated shell.

```powershell
python -B -m pip install -r requirements.txt
if ($LASTEXITCODE) { throw "Dependency installation failed" }
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "3306"
$env:DB_NAME = "event_volunteer_management"
$env:DB_USER = Read-Host "Local database user"
$secret = Read-Host "Database password" -AsSecureString
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new("", $secret).Password
try {
    python -B src/backend/run_server.py
} finally {
    Remove-Item Env:DB_PASSWORD
    Remove-Variable secret
}
```

[database.py](src/backend/database.py) reads these five settings from the environment, falling back to `src/database/.env` for missing keys. Keep local overrides out of version control. The password is available to the process while it runs. Use a local account with only the application privileges it needs.

Public signup only creates Volunteers. To use the administrator and organizer features on a new database, first [create the first administrator](docs/installation.md#create-the-first-administrator).

Open <http://127.0.0.1:8000/> for the account and administration interface, <http://127.0.0.1:8000/events.html> for event and participation workspaces, or <http://127.0.0.1:8000/api/events> for the public event list. Organizer and administrator statistics require the corresponding authenticated role. Stop the server with Ctrl+C. See [API contracts](docs/architecture.md#increment-2-api), [Increment 3 APIs](docs/architecture.md#increment-3-api), [Increment 4 APIs](docs/architecture.md#increment-4-api-and-reporting), and [test instructions](docs/testing.md#running-the-tests).

### Running with Docker Compose (3 Containers) & Cloud Deployment

The repository-root Compose file starts three containers: MySQL 8.0 (`db`), the Python WSGI API (`backend`), and Nginx static frontend/reverse proxy (`frontend`). It creates the schema and role seed on the database volume's first initialization, waits for MySQL health before starting the API, and serves the app at <http://localhost:8080/>. Nginx forwards same-origin `/api/` requests to the backend.

```powershell
docker compose up --build
```

The Compose-only defaults (`evms_user`, `evms_pass`, and `evms_root_pass`) are for local development. Set `DB_PASSWORD` and `MYSQL_ROOT_PASSWORD` in the shell or a local, untracked root `.env` before using the stack beyond a disposable workstation. The database container is not published on the host, so it does not compete with an XAMPP MySQL port. Its named `mysql_data` volume persists data across restarts; initialization scripts run only when that volume is first created. Stop the stack with Ctrl+C, or use `docker compose down` to stop and remove containers while retaining the volume.

For a cloud deployment, build `Dockerfile` as the backend web service and `Dockerfile.frontend` as the public Nginx web service; use the provider's private backend hostname and listening port as the frontend's `BACKEND_HOST` value (`hostname:port`). The backend reads `HOST`, `PORT`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` from the environment. Set `HOST=0.0.0.0`; the service's assigned `PORT` is used by both images. Keep secrets in the host's secret settings, not in the image or repository. If the managed MySQL service requires certificate verification, set `DB_SSL_MODE=VERIFY_IDENTITY` and `DB_SSL_CA` to the mounted CA certificate path. Apply `src/database/schema.sql` and `src/database/seed.sql` once to the managed database with an initialization account, then configure the app account with only the required database privileges.

On [Render](https://render.com/docs/multi-service-architecture), deploy the backend as a private service and the frontend as a Docker web service in the same region, set `BACKEND_HOST` to the backend's private address and port, and let each service bind the platform-provided `PORT`. On [Railway](https://docs.railway.com/networking/private-networking), use the backend service's private DNS name and listening port for `BACKEND_HOST`. Keep MySQL as a separately managed MySQL 8-compatible service and configure its endpoint and credentials through secrets. Free host plans can sleep or impose resource limits and are suitable for demos rather than production guarantees. Aiven Free MySQL is no longer a current option: Aiven retired its MySQL free tier on December 21, 2026; see [Aiven's migration notice](https://aiven.io/docs/products/mysql/howto/mysql-free-tier-migration-options). Use an available managed MySQL plan/provider and check the provider's current cost, networking and certificate requirements.

The cloud endpoints terminate public TLS at the hosting provider or its edge proxy. Local Compose serves HTTP for development; it does not configure production TLS, external email, backup providers, managed-database backups, or a production operations plan.

---

## 10.5 Incremental Development

Increment 2 implements FR-05–FR-10 in the backend and database. Organizers create, edit and cancel events. Anyone can browse, search and view details. Authenticated Volunteers can apply once per event. Each Pending application reserves one place. Increment 2 (v0.2.0) is implemented and verified end-to-end across MySQL, the backend API, and the browser UI (events.html, events.css, events.js). See the [development plan](docs/incremental_development_plan.md) and [requirements matrix](docs/traceability_matrix.md).

**Increment 3 (`v0.3.0`).** UC05 Application Management (FR-11–FR-13) provides organizer decisions and personal status. UC06 Participation Management (FR-14–FR-18) provides task assignment/views, attendance and hours. The MySQL migration, Python WSGI API and browser workflows are integrated and verified. Pending and Approved applications each occupy one place. Rejection frees the place, but the same volunteer cannot apply again. See the [Increment 3 API contracts](docs/architecture.md#increment-3-api), [verification results](docs/testing.md#increment-3-backend-verification) and [UC05/UC06 API demo](docs/testing.md#uc05-and-uc06-api-demo).

Current unittest discovery finds 264 tests: 236 offline unit/service/route tests pass and 28 opt-in MySQL tests are skipped by default. The 28 opt-in tests also pass against MySQL 8.0.46; see the [live MySQL results](docs/testing.md#live-mysql-verification-31-december-2026). Manual local browser end-to-end verification for FR-01–FR-21 is complete against the WSGI API at `http://127.0.0.1:8000/` and XAMPP MySQL database `event_volunteer_management`, including both statistics views; see [final integration verification](docs/testing.md#final-integration-verification). Production hosting with HTTPS/TLS is live on Render at https://gp08-event-and-volunteer-management.onrender.com/. React migration, automated backups, and recovery verification remain future work.

---

### Version History and Releases

The repository's version-numbered tags record these design and implementation milestones:

- **v0.1.0-design** — Account, authentication, and role-based access design.
- **v0.1.0** — Account registration, authentication, and role-management implementation.
- **v0.2.0-design** — Event management and event exploration design.
- **v0.2.0** — Event management, exploration, and applications implementation.
- **v0.3.0-design** — Application management, tasks, and attendance design.
- **v0.3.0** — Application decisions, task workflows, attendance, and volunteer-hours implementation.
- **v0.4.0-design** — Statistics and analytics design.
- **v0.4.0** — Statistics and analytics implementation milestone.
- **v1.0.0** — Final integration milestone for the four increments.

`v1.0.1` is a planned maintenance release for repository and documentation finalization. It has not been tagged; the tag is planned only after the required pull requests are merged and final tests pass.

## 10.6 Contributions

- **Layan Abusalah (53 non-merge commits):** Contributed account and event frontend work, Increment 3 participation and Increment 4 statistics interfaces, UML activity and use-case diagrams, and integration, test-relocation, and release documentation.
- **Layan Alquardahji (64 non-merge commits):** Contributed the initial system architecture and class/component diagrams, backend authentication and controller work, organizer event persistence, Increment 4 statistics backend work, and Docker Compose deployment configuration.
- **Layan Sanabrah (40 non-merge commits):** Implemented MySQL-backed event management, event exploration and applications, then application decisions, task assignment, attendance and volunteer-hours services with associated tests; also contributed sequence diagrams and API documentation.
- **Leen Qasem (44 non-merge commits):** Implemented registration, login and user-management services, database connection configuration, and Increment 3 schema migrations and smoke checks; contributed requirements, use-case, and ERD documentation.

Commit counts are non-merge commits in the `main` history as of 31 December 2026, including the final documentation and fix branches. Git author-name variants were consolidated by matching author email addresses, including the `Leen Qasem` GitHub noreply identity.

---

See the [architecture](docs/architecture.md), [AI development log](docs/ai_development_log.md) and [final deployment diagram](uml/deployment%20diagram/deployment%20Final.puml) ([PNG](uml/deployment%20diagram/rendered/deployment%20Final.png)). The application is hosted on Render; external email notifications and automated backups are not implemented.
