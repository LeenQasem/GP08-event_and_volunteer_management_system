# GP-08-event_and_volunteer_management_system

# Event & Volunteer Management System
## 10.1 Group Information
Group Number: 8
Case-Study Title: Event & Volunteer Management System
Course & Instructor: Software Engineer (13477) -Samer ElKababji
Name: Layan Alqardahji           StudentId: 20241109
Name: Layan Sanabrah             StudentId: 20230638
Name: Leen Qasem                 StudentId: 20230105
Name: Layan Abu Salah            StudentId: 20241108

## 10.2 Project Overview
* **System Purpose:** Centralizes event organization and volunteer coordination into one web platform, replacing fragmented tools like spreadsheets, online forms, and messaging apps.
* **Expected Final Outcome:** A functional web application supporting Administrators, Event Organizers, and Volunteers from event creation and registration through task assignment, attendance tracking, and volunteer hour reporting.
* **Main Technologies & Tools:** HTML, CSS, JavaScript, React (planned stack), Python, MySQL, Git & GitHub, PlantUML.

---

## 10.3 Architecture and Diagrams
* **System Architecture Diagrams:** C3 Increment 1, C3 Increment 2, and C3 Increment 3 cover the client-server structure across Increments 1–3.
* **Use Case Diagrams:** [UCD Increment 1](uml/use%20case%20diagrams/UCD%20Increment%201.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%201.png)), [UCD Increment 2](uml/use%20case%20diagrams/UCD%20Increment%202.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%202.png)), [UCD Increment 3](uml/use%20case%20diagrams/UCD%20Increment%203.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%203.png)), [UCD Increment 4](uml/use%20case%20diagrams/UCD%20Increment%204.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%204.png)), and [UCD Overall Increment 4](uml/use%20case%20diagrams/UCD%20Overall%20Increment%204.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Overall%20Increment%204.png)) map the system's role interactions through Increment 4.
* **Class Diagrams:** CD Increment 1, [CD Increment 2](uml/class%20diagrams/CD%20Increment%202.puml), and CD Increment 3 document the evolving account, role, event, and volunteer model.
* **Sequence Diagrams:** [`uml/sequence diagrams/`](uml/sequence%20diagrams/) contains high- and low-level workflows through Increment 3.
* **Activity Diagrams:** [`uml/activity diagrams/`](uml/activity%20diagrams/) covers authentication, events, applications, tasks and attendance, plus [Increment 4 event participation statistics](uml/activity%20diagrams/AD%20Increment%204%20-%20Event%20Participation%20Statistics.puml) ([PNG](uml/activity%20diagrams/rendered/AD%20Increment%204%20-%20Event%20Participation%20Statistics.png)) and [overall platform statistics](uml/activity%20diagrams/AD%20Increment%204%20-%20Overall%20Platform%20Statistics.puml) ([PNG](uml/activity%20diagrams/rendered/AD%20Increment%204%20-%20Overall%20Platform%20Statistics.png)).
* **Entity-Relationship (ER) Diagrams:** [`uml/entity relationship diagrams/`](uml/entity%20relationship%20diagrams/) includes the cumulative [Increment 3 ERD](uml/entity%20relationship%20diagrams/ERD%20Increment%203.puml).

---

## 10.4 Repository Structure
* `/docs` - Requirements, system architecture, incremental development plan, traceability matrix, AI development log, and [Use Case Descriptions](docs/use_case_descriptions.md), including the v0.2.0-design scope.
* `/uml` - Editable PlantUML (`.puml`) sources and rendered PNGs in the relevant diagram folders; use case diagrams are under `/uml/use case diagrams/`, with renders in its `rendered/` subfolder. The overall and Increment 2 use case diagrams document the planned design through `v0.2.0-design`; the Increment 3 diagrams document the planned design through `v0.3.0-design`. These are design artifacts and do not claim those features are implemented.
* `/prompts` - Mandatory task prompt records for AI-assisted increments.
* `/src/frontend` - Increment 1 authentication and administrator interface (`index.html`) and Increment 2–3 event, participation and coordination workflows (`events.html`, `events.css`, `events.js`).
* `/src/backend` - Python WSGI API, authentication, event management, public exploration, applications, tasks, attendance, hours and automated tests.
* `/src/database` - MySQL schema, role seeds, parameterized SQL examples and transactional smoke checks.

### Previewing the frontend

For a visual-only frontend preview, run from the repository root:

```powershell
python -m http.server 5500 --directory src/frontend
```

Open <http://localhost:5500/> for the static preview. Use the WSGI server below for same-origin API calls.

### Running the backend locally

Use Python 3.12, a running local MySQL 8 server and PowerShell at the repository root. Follow the [database setup](src/database/README.md#setup) first to create the tables and seed roles. For an existing Increment 2 installation, follow the [upgrade sequence](docs/testing.md#database-initialization-and-migration) before running the API. Install the pinned connector and start the server in a dedicated shell.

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

Open <http://127.0.0.1:8000/> for the account and administration interface, <http://127.0.0.1:8000/events.html> for the event and participation workspaces, or <http://127.0.0.1:8000/api/events> for the public event list. The organizer-only `GET /api/organizer/events` route loads saved Open and Cancelled events for the signed-in organizer. Stop the server with Ctrl+C. See the [event exploration APIs](docs/architecture.md#increment-2-api), [Increment 3 APIs](docs/architecture.md#increment-3-api) and [test instructions](docs/testing.md#running-the-tests).

---

## 10.5 Incremental Development

Increment 2 implements FR-05–FR-10 in the backend and database. Organizers create, edit and cancel events. Anyone can browse, search and view details. Authenticated Volunteers can apply once per event. Each Pending application reserves one place. Increment 2 (v0.2.0) is implemented and verified end-to-end across MySQL, the backend API, and the browser UI (events.html, events.css, events.js). See the [development plan](docs/incremental_development_plan.md) and [requirements matrix](docs/traceability_matrix.md).

**Increment 3 (`v0.3.0`).** UC05 Application Management (FR-11–FR-13) provides organizer decisions and personal status. UC06 Participation Management (FR-14–FR-18) provides task assignment/views, attendance and hours. The MySQL migration, Python WSGI API and browser workflows are integrated and verified. Pending and Approved applications each occupy one place. Rejection frees the place, but the same volunteer cannot apply again. See the [Increment 3 API contracts](docs/architecture.md#increment-3-api), [verification results](docs/testing.md#increment-3-backend-verification) and [UC05/UC06 API demo](docs/testing.md#uc05-and-uc06-api-demo).

The current offline test discovery found 249 tests: 222 passed and 27 opt-in MySQL tests were skipped. Increment 4 statistics (FR-19/FR-21), React migration and production hosting, TLS, backup and recovery verification remain future work.

---

## 10.6 Contributions

 Layan ALqardahji: Responsible for identifying and designing the system architecture and the class diagram.
 Leen Qasem: Responsible for defining and documenting the non-functional requirements, as well as creating the Use Case Diagram .
 Layan Sanabrah: Responsible for gathering and documenting the functional requirements, as well as creating the Sequence Diagram.
 Layan Abu Salah: The Activity Diagram and Database Diagram.

---

See the [architecture](docs/architecture.md), [AI development log](docs/ai_development_log.md) and [logical deployment diagram](uml/deployment%20diagram/deployment.puml). Hosting, notification and backup integrations remain outside the verified backend scope.
