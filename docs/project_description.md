# Project Description

## 1. Project Overview & Purpose

The **Event & Volunteer Management System** is a web platform developed to organize community and institutional events and coordinate volunteer participation. Increments 1-3 support account, event and participation workflows; Increment 4 adds backend event/platform statistics and an Administrator frontend panel structure with optional date filters. The frontend request connection remains pending.

The system is intended to address coordination problems that arise when event information and volunteer records are managed manually or across separate channels. Centralized event and application records help organizers track applications and decisions, enforce capacity limits, and avoid duplicate or over-capacity participation. Recorded attendance and hours provide a consistent basis for verifying participation and summarizing volunteer contributions.

## 2. Target Users & Roles

The system defines three roles, represented in its requirements and UML model by `UserRole` values `ADMINISTRATOR`, `EVENT_ORGANIZER`, and `VOLUNTEER`. Role-based access control limits each user to the operations permitted for that role.

- **Volunteer:** Browses and searches available events, submits applications, checks application decisions, views assigned tasks, and reviews attendance records and recorded participation hours.
- **Event Organizer:** Creates, edits, and cancels events; sets required volunteer capacity; reviews and approves or rejects applications; assigns tasks to approved volunteers; records attendance and hours; and views participation statistics for events they organize.
- **Administrator:** Manages user accounts and roles, oversees platform activity, and views platform-wide statistics and reports.

## 3. Core System Capabilities (Scope)

The four-increment system scope covers FR-01-FR-21 through UC01-UC07:

- **Authentication and role-based access control:** Account registration, login, and logout are associated with the `User` model and `UserRole`. Passwords are to be stored as salted, one-way password hashes rather than plain text. Authorization is enforced for protected operations.
- **Event creation, discovery, and capacity management:** Event Organizers manage `Event` records, including their details, capacity, and `EventStatus`. Volunteers browse or search events that remain open and have capacity. Application and approval workflows enforce the event's volunteer limit.
- **Volunteer application and approval workflow:** A volunteer submits an `EventApplication` for an event. Its `ApplicationStatus` progresses among `PENDING`, `APPROVED`, and `REJECTED` according to organizer decisions and capacity constraints. Email Service notifications, including application status updates, are deferred to later increments and are not part of Increment 1 account registration.
- **Task assignment and viewing:** Organizers assign a `Task` to a volunteer approved for the relevant event, and volunteers can view assignments. `TaskStatus` appears in the class model, but the current `task_assignments` table and API do not persist or update task progress.
- **Attendance recording and volunteer hours:** Organizers record `Attendance` for their events. Attendance records include presence and logged hours, which support the calculation of volunteer participation totals and the volunteer's attendance history.
- **Statistics and reporting:** The `Report` model and `ReportType` support event participation statistics and platform statistics. Organizers access statistics for their events, while Administrators access platform-wide summaries. The Administrator frontend panel structure is present; its API request is not connected in this frontend-only change.

The domain includes `User`, `Event`, `EventApplication`, `Task`, `Attendance`, and on-demand `Report` models. Increments 1-3 are implemented across SQL, backend and existing browser workflows. Increment 4 reporting SQL and backend are implemented and tested; the Administrator statistics panel structure is present in `src/frontend/index.html`, while its API request and browser verification remain pending. Deployment and operational NFRs need separate evidence.

## 4. Technical Architecture & Technology Stack

The system is designed as a three-tier web application:

1. **Frontend:** The current client is a standalone HTML/CSS/JavaScript interface for account, event and participation workflows. Increment 4 adds the Administrator statistics panel structure and optional date filters; the API request is intentionally not connected in this frontend-only task. React remains a planned target, not the current implementation.
2. **Backend:** A Python backend handles requests, authentication, role authorization, validation, and business rules. No Python web framework has been selected. Increment 1 (`v0.1.0-design` / `v0.1.0`) implements the core authentication and RBAC slice using `AuthController`, `AdminUserController`, `User`, and `UserRole`. Its broader planned logical components include API Routes; Authentication & Authorization; User Management; Event Management; Application Management; Task Assignment; Attendance & Hours; Statistics & Reporting; Data Access; Email Notifications; and Scheduled Backup & Recovery. The remaining modules are added across Increments 2–4 (`v0.2.0`–`v0.4.0`). The backend is the integration boundary for persistence and external services.
3. **Database and security:** MySQL stores users and roles, events, applications, assignments and attendance/hours. Statistics are read-only on-demand aggregates; reports are not persisted. SQL access is intended to be restricted to the backend. Production TLS and data-at-rest controls require deployment evidence.

Email Service notifications, including account registration/verification and application decision messages, are deferred to later increments and are not part of Increment 1 account registration. When introduced, the backend is designed to send them over SMTP/TLS or HTTPS. A scheduled process creates automated daily MySQL backups and uploads them over HTTPS to offsite **Cloud Backup Storage**. The intended backup configuration retains data for at least 30 days and supports a four-hour restoration objective following a declared incident. Email and backup providers have not been selected in the design sources.

## 5. Development Methodology & Project Goals

The project is developed incrementally across UC01-UC07: account/access (Increment 1), event workflows (Increment 2), applications/tasks/attendance (Increment 3), and on-demand statistics (Increment 4). Increments 1-3 are integrated across the current browser, backend and database; Increment 4 backend/database is implemented and its Administrator frontend panel structure is present, while API connection and browser verification remain pending. The roadmap leads to final integration in `v1.0.0`.

| Increment | Scope | Current state |
|---|---|---|
| 1 | UC01-UC02 accounts, authentication and RBAC | Backend, database and account interface implemented |
| 2 | UC03-UC04 event management and exploration | Backend, database and event workflows implemented and verified |
| 3 | UC05-UC06 application, task, attendance and hours workflows | Backend/database and existing browser workflows implemented; historical integration evidence recorded |
| 4 | UC07 event and platform statistics | SQL/backend and automated tests implemented; FR-21 Administrator panel structure added, API connection and browser verification pending |

The overall goal is to deliver a maintainable and secure platform that makes event coordination, volunteer application management, capacity enforcement, task assignment, attendance recording, and participation reporting more consistent and transparent for all three user roles.
