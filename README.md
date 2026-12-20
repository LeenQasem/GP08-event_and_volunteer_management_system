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
* **Class Diagram:** Increment 1 (`v0.1.0-design`) models `User`, `UserRole`, `AuthController`, and `AdminUserController` for UC01–UC02; `Event`, `Application`, `Task`, and `Attendance` are introduced across Increments 2–4.
* **Sequence Diagrams:** Increment 1 (`v0.1.0-design`) covers UC01–UC02 interactions for `User`, `UserRole`, `AuthController`, and `AdminUserController`; later workflows are introduced across Increments 2–4.
* **Activity Diagram:** Illustrates step-by-step user and system swimlane workflows for authentication and role management.
* **Entity-Relationship (ER) Diagram:** Models the relational database schema, primary/foreign keys, and data integrity constraints.

---

## 10.4 Repository Structure
* `/docs` - Requirements, system architecture, incremental development plan, traceability matrix, AI development log, and [Use Case Descriptions](docs/use_case_descriptions.md), including the v0.2.0-design scope.
* `/uml` - Editable PlantUML (`.puml`) sources and rendered PNGs in the relevant diagram folders; use case diagrams are under `/uml/use case diagrams/`, with renders in its `rendered/` subfolder. The overall and Increment 2 use case diagrams document the planned design through `v0.2.0-design`; the Increment 3 diagrams document the planned design through `v0.3.0-design`. These are design artifacts and do not claim those features are implemented.
* `/prompts` - Mandatory task prompt records for AI-assisted increments.
* `/src/frontend` - Increment 1 static HTML/CSS/JavaScript authentication and administrator user-management interface.
* `/src/backend` - Python services and WSGI JSON API for registration, login/logout, and administrator user management.
* `/src/database` - Database setup notes; a DB-API connection factory and selected MySQL driver are not configured in this checkout.

### Previewing the frontend

For a visual-only frontend preview, run from the repository root:

```powershell
python -m http.server 5500 --directory src/frontend
```

Then open <http://localhost:5500/>. The authentication forms call same-origin `/api/...` routes, so API operations require the Python WSGI backend to be served at that origin with an injected MySQL-compatible DB-API connection. The repository does not currently select/install a MySQL driver or provide that connection factory; configure those deployment dependencies before using real registration, login, logout, or administrator operations. No credentials are shipped with the project.

The backend API is defined in `src/backend/app.py`. Its `serve(connection, host, port)` function starts the API and serves the frontend at `/`; a deployment must first construct and inject `connection` using its configured database adapter. The database setup notes are in `src/database/README.md`.

---

## 10.5 Incremental Development

See [the incremental development plan](docs/incremental_development_plan.md) for the four versioned increments, design and working checkpoints, acceptance criteria, and release process. Increment 1 implements account registration, authentication/session handling, and administrator user management only; later event workflows remain deferred.

---

## 10.6 Contributions

 Layan ALqardahji: Responsible for identifying and designing the system architecture and the class diagram.
 Leen Qasem: Responsible for defining and documenting the non-functional requirements, as well as creating the Use Case Diagram .
 Layan Sanabrah: Responsible for gathering and documenting the functional requirements, as well as creating the Sequence Diagram.
 Layan Abu Salah: The Activity Diagram and Database Diagram.

---

**Architecture update:** Increment 1 (`v0.1.0`) includes a static browser frontend and Python WSGI JSON API over the planned MySQL persistence layer. It covers UC01–UC02 only. Email Service notifications are deferred; email is not part of Increment 1 registration. Backup and recovery are operational requirements; Cloud Backup Storage is not modeled as an Increment 1 integration. See [the architecture](docs/architecture.md), [the incremental development plan](docs/incremental_development_plan.md), [the traceability matrix](docs/traceability_matrix.md), [the AI development log](docs/ai_development_log.md), and the C4 diagrams under `uml/`.
C4 Deployment View: see [uml/deployment.puml](uml/deployment.puml), rendered as [uml/rendered/deployment.png](uml/rendered/deployment.png), and documented in [docs/architecture.md](docs/architecture.md) (Section 5.1).
