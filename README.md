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
* **System Architecture Diagram:** Illustrates the high-level client-server structure, routing, and database interaction layers.
* **Use Case Diagram:** Maps the functional interactions between Administrators, Event Organizers, and Volunteers across core system modules.
* **Class Diagram:** The [Increment 2 design](uml/class%20diagrams/CD%20Increment%202.puml) adds `Event` and `EventApplication` to the account and role model.
* **Sequence Diagrams:** Increment 1 (`v0.1.0-design`) covers UC01–UC02 interactions for `User`, `UserRole`, `AuthController`, and `AdminUserController`; later workflows are introduced across Increments 2–4.
* **Activity Diagram:** Illustrates step-by-step user and system swimlane workflows for authentication and role management.
* **Entity-Relationship (ER) Diagram:** Models the relational database schema, primary/foreign keys, and data integrity constraints.

---

## 10.4 Repository Structure
* `/docs` - Requirements, system architecture, incremental development plan, traceability matrix, AI development log, and [Use Case Descriptions](docs/use_case_descriptions.md), including the v0.2.0-design scope.
* `/uml` - Editable PlantUML (`.puml`) sources and rendered PNGs in the relevant diagram folders; use case diagrams are under `/uml/use case diagrams/`, with renders in its `rendered/` subfolder. The overall and Increment 2 use case diagrams document the planned design through `v0.2.0-design`; they do not claim those features are implemented.
* `/prompts` - Mandatory task prompt records for AI-assisted increments.
* `/src/frontend` - Increment 1 static HTML/CSS/JavaScript authentication and administrator user-management interface.
* `/src/backend` - Python WSGI API, authentication, event management, public exploration, volunteer submissions and automated tests.
* `/src/database` - MySQL schema, role seeds, parameterized SQL examples and transactional smoke checks.

### Previewing the frontend

For a visual-only frontend preview, run from the repository root:

```powershell
python -m http.server 5500 --directory src/frontend
```

Open <http://localhost:5500/> for the static preview. Use the WSGI server below for same-origin API calls.

### Running the backend locally

Use Python 3.12, a running local MySQL 8 server and PowerShell at the repository root. Follow the [database setup](src/database/README.md#setup) first to create the tables and seed roles. Install the pinned connector and start the server in a dedicated shell.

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

Open <http://127.0.0.1:8000/> for the Increment 1 interface or <http://127.0.0.1:8000/api/events> for the public event list. Stop with Ctrl+C. The launcher's “Increment 1” banner also applies to the current server. See the [event API](docs/architecture.md#increment-2-api) and [test instructions](docs/testing.md#increment-2-verification).

---

## 10.5 Incremental Development

Increment 2 implements FR-05–FR-10 in the backend and database. Organizers create, edit and cancel events. Anyone can browse, search and view details. Authenticated Volunteers can apply once per event. Each Pending application reserves one place; available capacity is required capacity minus the number of Pending applications. Full or cancelled events cannot receive applications. The event frontend and browser integration remain pending. See the [development plan](docs/incremental_development_plan.md) and [requirements matrix](docs/traceability_matrix.md).

---

## 10.6 Contributions

 Layan ALqardahji: Responsible for identifying and designing the system architecture and the class diagram.
 Leen Qasem: Responsible for defining and documenting the non-functional requirements, as well as creating the Use Case Diagram .
 Layan Sanabrah: Responsible for gathering and documenting the functional requirements, as well as creating the Sequence Diagram.
 Layan Abu Salah: The Activity Diagram and Database Diagram.

---

See the [architecture](docs/architecture.md), [AI development log](docs/ai_development_log.md) and [logical deployment diagram](uml/deployment%20diagram/deployment.puml). Hosting, notification and backup integrations remain outside the verified backend scope.
