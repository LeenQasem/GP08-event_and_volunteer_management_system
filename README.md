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
* **Main Technologies & Tools:** HTML, CSS, JavaScript, Python, MySQL, Git & GitHub, PlantUML. The frontend uses vanilla HTML, CSS and JavaScript.

---

## 10.3 Architecture and Diagrams
* **System Architecture Diagrams:** [C1 System Context (Final)](uml/C4%20diagrams/C1%20Final.puml) ([PNG](uml/C4%20diagrams/rendered/C1%20Final.png)), [C2 Container (Final)](uml/C4%20diagrams/C2%20Final.puml) ([PNG](uml/C4%20diagrams/rendered/C2%20Final.png)), [C3 Component Increment 1](uml/C4%20diagrams/C3%20Increment%201.puml), [C3 Component Increment 2](uml/C4%20diagrams/C3%20Increment%202.puml), [C3 Component Increment 3](uml/C4%20diagrams/C3%20Increment%203.puml), and [C3 Component Increment 4](uml/C4%20diagrams/C3%20Increment%204.puml) document the system context, container design, and backend component evolution through UC07.
* **Use Case Diagrams:** [UCD Increment 1](uml/use%20case%20diagrams/UCD%20Increment%201.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%201.png)), [UCD Increment 2](uml/use%20case%20diagrams/UCD%20Increment%202.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%202.png)), [UCD Increment 3](uml/use%20case%20diagrams/UCD%20Increment%203.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%203.png)), [UCD Increment 4](uml/use%20case%20diagrams/UCD%20Increment%204.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Increment%204.png)), overall diagrams for [Increment 2](uml/use%20case%20diagrams/rendered/UCD%20Overall%20Increment%202.png) and [Increment 3](uml/use%20case%20diagrams/rendered/UCD%20Overall%20Increment%203.png), and [UCD Overall Increment 4](uml/use%20case%20diagrams/UCD%20Overall%20Increment%204.puml) ([PNG](uml/use%20case%20diagrams/rendered/UCD%20Overall%20Increment%204.png)) map the system's role interactions through Increment 4.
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

You need Python 3.11 and a local MySQL 8 server.

1. Create the tables and roles with the [database setup](src/database/README.md#setup).
2. Install the dependencies, set the `DB_*` variables and start the server, as shown in the [installation guide](docs/installation.md#install-and-run-the-backend-locally).
3. [Create the first administrator](docs/installation.md#create-the-first-administrator). Public signup only creates Volunteers.
4. Open <http://127.0.0.1:8000/> for accounts and administration, or <http://127.0.0.1:8000/events.html> for events and participation.

The API is described in the [architecture document](docs/architecture.md#increment-2-api). Tests are run as described in [testing](docs/testing.md#running-the-tests).

### Running with Docker Compose

```powershell
docker compose up --build
```

This starts MySQL, the Python API and Nginx, and serves the app at <http://localhost:8080/>. The [installation guide](docs/installation.md#run-the-complete-application-with-docker-compose) covers passwords, data storage and [cloud deployment](docs/installation.md#deployment-configuration).

---

## 10.5 Incremental Development

Increment 2 implements FR-05–FR-10 in the backend and database. Organizers create, edit and cancel events. Anyone can browse, search and view details. Authenticated Volunteers can apply once per event. Each Pending or Approved application takes one place. Increment 2 (v0.2.0) is implemented and verified end-to-end across MySQL, the backend API, and the browser UI (events.html, events.css, events.js). See the [development plan](docs/incremental_development_plan.md) and [requirements matrix](docs/traceability_matrix.md).

**Increment 3 (`v0.3.0`).** UC05 Application Management (FR-11–FR-13) provides organizer decisions and personal status. UC06 Participation Management (FR-14–FR-18) provides task assignment/views, attendance and hours. The MySQL migration, Python WSGI API and browser workflows are integrated and verified. Pending and Approved applications each occupy one place. Rejection frees the place, but the same volunteer cannot apply again. See the [Increment 3 API contracts](docs/architecture.md#increment-3-api), [verification results](docs/testing.md#increment-3-backend-verification) and [UC05/UC06 API demo](docs/testing.md#uc05-and-uc06-api-demo).

The automated suite has 276 tests. 246 run offline and pass, and 30 need MySQL and are skipped by default. Those 30 also pass on MySQL 8.0.40; see the [latest results](docs/testing.md#audit-corrections-verification-31-december-2026). The team also checked FR-01–FR-21 by hand in a local browser for `v1.0.0`; see [final integration verification](docs/testing.md#final-integration-verification). The application is [hosted on Render](https://gp08-event-and-volunteer-management.onrender.com/) with HTTPS. Email notifications, automated backups and recovery are not implemented.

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
- **v1.0.1** — Maintenance release: account editing and deletion, saved organizer tasks and attendance, security event logging, audit corrections, and updated diagrams and documentation. The tag is created on `main` after the final pull request is reviewed and merged.

## 10.6 Contributions

- **Layan Abusalah (53 non-merge commits):** Contributed account and event frontend work, Increment 3 participation and Increment 4 statistics interfaces, UML activity and use-case diagrams, and integration, test-relocation, and release documentation.
- **Layan Alquardahji (64 non-merge commits):** Contributed the initial system architecture and class/component diagrams, backend authentication and controller work, organizer event persistence, Increment 4 statistics backend work, and Docker Compose deployment configuration.
- **Layan Sanabrah (40 non-merge commits):** Implemented MySQL-backed event management, event exploration and applications, then application decisions, task assignment, attendance and volunteer-hours services with associated tests; also contributed sequence diagrams and API documentation.
- **Leen Qasem (47 non-merge commits):** Implemented registration, login and user-management services, database connection configuration, and Increment 3 schema migrations and smoke checks; contributed requirements, use-case, and ERD documentation.

Commit counts are non-merge commits in the `main` history as of 31 December 2026, up to the merge of PR #35 (`f27f313`). Git author-name variants were consolidated by matching author email addresses, including the `Leen Qasem` GitHub noreply identity.

---

See the [architecture](docs/architecture.md), [AI development log](docs/ai_development_log.md) and [final deployment diagram](uml/deployment%20diagram/deployment%20Final.puml) ([PNG](uml/deployment%20diagram/rendered/deployment%20Final.png)). The application is hosted on Render; external email notifications and automated backups are not implemented.
