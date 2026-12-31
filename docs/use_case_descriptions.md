# Use Case Descriptions

## 1. Purpose

These descriptions document the system use cases against [the requirements](requirements.md), [the incremental development plan](incremental_development_plan.md), and the UML files under `uml/use case diagrams/`. Use Case IDs follow the plan's increment-level capabilities; individual action names map to their functional requirements. Where requirements do not specify behavior, the gap is identified rather than filled by assumption.

## 2. Use Case Index

| Use Case ID | Capability | Included descriptions | Functional requirements |
|---|---|---|---|
| UC01 | User Account and Authentication | Create a User Account; User Login and Logout | FR-01, FR-02 |
| UC02 | User Management and RBAC | User Roles Management; Role-Based Access Control; Manage User Accounts | FR-03, FR-04, FR-20 |
| UC03 | Event Management | Create Events; Edit and Cancel Events | FR-05, FR-06 |
| UC04 | Event Exploration | Browse Events; Search Events; View Event Details; Apply for Events | FR-07 to FR-10 |
| UC05 | Applications | View Event Applications; Approve or Reject Applications; View Application Status | FR-11 to FR-13 |
| UC06 | Tasks, Attendance, and Hours | Assign Tasks to Volunteers; View Assigned Tasks; Record Volunteer Attendance; Calculate Volunteer Hours; View Attendance Records and Total Hours | FR-14 to FR-18 |
| UC07 | Statistics and Analytics | View Event Participation Statistics; View Overall Platform Statistics | FR-19, FR-21 |

Automated backup and recovery are operational requirements described separately as OPS-01 and OPS-02; they are not functional use cases assigned by the incremental development plan.

## 3. Detailed Use Case Descriptions

### UC01 — Create a User Account

| Field | Description |
|---|---|
| Use Case ID | UC01 |
| Use Case Name | Create a User Account |
| Primary Actor | User |
| Secondary Actors | Email Service (design only). Registration and verification emails are **not implemented in v1.0.0/v1.0.1**. |
| Description | Allows a user to register an account with a name, email address, and password. |
| Preconditions | The user is not currently registered with the supplied email address. |
| Postconditions | On success, a new account is saved and account creation is confirmed. |
| Main Success Scenario | 1. **User:** Provides a name, email address, and password. <br>2. **System:** Validates the information and checks whether the email address is already registered. <br>3. **System:** Saves the new account. <br>4. **System:** Confirms account creation. |
| Alternative Flows | None specified. |
| Exception Flows | **At step 2:** If the email is invalid or already registered, the system does not create the account. The exact response is unspecified. |
| Related Functional Requirements | FR-01 |

### UC01 — User Login and Logout

| Field | Description |
|---|---|
| Use Case ID | UC01 |
| Use Case Name | User Login and Logout |
| Primary Actor | User |
| Secondary Actors | None specified |
| Description | Allows a registered user to start or end an authenticated session. |
| Preconditions | For login, the user has a registered account. For logout, the user has an active session. |
| Postconditions | Successful login creates a session; successful logout ends it. |
| Main Success Scenario | 1. **User:** Provides an email address and password to log in. <br>2. **System:** Verifies the credentials. <br>3. **System:** Creates a session and confirms login. <br>4. **User:** Selects the logout action. <br>5. **System:** Ends the session and confirms logout. |
| Alternative Flows | Login and logout may occur as separate interactions; the requirements do not prescribe a combined sequence. |
| Exception Flows | **At step 2:** If credentials are invalid or the user is not registered, login is refused. The exact response is unspecified. |
| Related Functional Requirements | FR-02 |

### UC02 — User Roles Management

| Field | Description |
|---|---|
| Use Case ID | UC02 |
| Use Case Name | User Roles Management |
| Primary Actor | Administrator |
| Secondary Actors | None specified |
| Description | Assigns and stores one of the system's defined roles for a user account. |
| Preconditions | The account exists. The role assignment mechanism and timing are unspecified. |
| Postconditions | The account has one of the defined roles: Administrator, Event Organizer, or Volunteer. |
| Main Success Scenario | 1. **Administrator:** Supplies role information for a user account. <br>2. **System:** Checks that the role is one of the three defined roles. <br>3. **System:** Assigns and stores the role. <br>4. **System:** Confirms the role assignment. |
| Alternative Flows | None specified. |
| Exception Flows | **At step 2:** If the role is not one of the three defined roles, the assignment cannot be completed. Exact response unspecified. |
| Related Functional Requirements | FR-03 |

### UC02 — Role-Based Access Control

| Field | Description |
|---|---|
| Use Case ID | UC02 |
| Use Case Name | Role-Based Access Control |
| Primary Actor | User |
| Secondary Actors | None specified |
| Description | Checks whether an authenticated user's role permits access to a requested protected feature, as required by FR-04. |
| Preconditions | The user is authenticated, has an assigned role, and requests a protected feature. |
| Postconditions | Access is granted or denied according to the user's role. |
| Main Success Scenario | 1. **User:** Requests a protected feature. <br>2. **System:** Checks the user's role against permissions for the feature. <br>3. **System:** Grants access if the role is permitted. |
| Alternative Flows | **At step 3:** If the role is not permitted, the system denies access. |
| Exception Flows | Behavior when authentication or role information is unavailable is unspecified. |
| Related Functional Requirements | FR-04 |

### UC02 — Manage User Accounts

| Field | Description |
|---|---|
| Use Case ID | UC02 |
| Use Case Name | Manage User Accounts |
| Primary Actor | Administrator |
| Secondary Actors | None specified |
| Description | Allows an Administrator to view accounts, edit a name or email, and delete an account. |
| Preconditions | The actor is authenticated and has the Administrator role. The selected account exists. |
| Postconditions | The account is updated or deleted, and confirmation is provided. |
| Main Success Scenario | 1. **Administrator:** Opens the account list and selects an account. <br>2. **System:** Verifies administrator authorization. <br>3. **Administrator:** Changes the name or email, or chooses to delete the account and confirms. <br>4. **System:** Updates or deletes the account. <br>5. **System:** Confirms the result. |
| Alternative Flows | Role changes are described in User Roles Management. |
| Exception Flows | **At step 2:** If the actor is not authorized, account management is denied. <br>**At step 4:** If the email is already in use, nothing is changed. If the account is the administrator's own, or has events or participation records, it is not deleted. |
| Related Functional Requirements | FR-20; FR-04 applies as a protected operation. NFR-15 covers deletion of personal data. |

### UC03 - Event Management

#### Create Events

| Field | Description |
|---|---|
| Use Case ID | UC03 |
| Use Case Name | Create Events |
| Brief Description / Goal | Allow an authorized Event Organizer to create an event record. |
| Primary Actor | Event Organizer |
| Supporting Actors | None specified. |
| Trigger | The Event Organizer chooses to create an event. |
| Preconditions | The actor is authenticated, has the Event Organizer role, and is authorized to use event management. |
| Postconditions | On success, the event information is saved and creation is confirmed. |
| Business Rules / Constraints | The organizer supplies the event title, description, date, location, and required volunteer capacity. The system validates the supplied information. Capacity must be a positive whole number. |
| Related Functional Requirement IDs | FR-05; FR-04 applies to this protected operation. |
| Related Use Cases / Dependencies | Depends on Increment 1 authentication and RBAC. No other Increment 2 use case is required first. |

**Main Success Scenario**

1. The Event Organizer chooses to create an event.
2. The system requests the title, description, date, location, and required volunteer capacity.
3. The Event Organizer supplies the requested information.
4. The system validates the information, including that capacity is a positive whole number.
5. The system saves the event.
6. The system confirms event creation.

**Alternative Flows**

- At step 3, the organizer corrects the supplied information before submitting it; validation proceeds at step 4.

**Exception Flows**

- At step 4, required information is missing or invalid, or capacity is not a positive whole number. The system does not save the event. The exact error message is unspecified.
- If the actor is unauthenticated or lacks the Event Organizer role, access is denied and no event is saved, in accordance with FR-04.
- If saving fails, the system does not confirm successful creation. Recovery behavior is unspecified.

#### Edit and Cancel Events

| Field | Description |
|---|---|
| Use Case ID | UC03 |
| Use Case Name | Edit and Cancel Events |
| Brief Description / Goal | Allow an Event Organizer to update or cancel an event they own. |
| Primary Actor | Event Organizer |
| Supporting Actors | None specified. |
| Trigger | The Event Organizer selects an event and requests an edit or cancellation. |
| Preconditions | The actor is authenticated, has the Event Organizer role, and the selected event exists and belongs to that organizer. |
| Postconditions | On edit, valid changes are saved. On cancellation, the event is marked cancelled and cancellation is confirmed. |
| Business Rules / Constraints | Organizers may modify only their own events. The system validates requested changes. A cancelled event cannot accept new applications. |
| Related Functional Requirement IDs | FR-06; FR-04 applies to this protected operation. |
| Related Use Cases / Dependencies | Depends on Increment 1 authentication and RBAC. The event must already exist, ordinarily through Create Events or prior event data. |

**Main Success Scenario**

1. The Event Organizer selects an event they own.
2. The system verifies event ownership.
3. The organizer chooses to edit or cancel the event.
4. For an edit, the organizer submits changes and the system validates them. For cancellation, the organizer confirms the cancellation request.
5. The system saves valid changes or marks the event cancelled.
6. The system confirms the update or cancellation.

**Alternative Flows**

- At step 3, the organizer chooses either supported action; the system follows the corresponding branch at step 4.

**Exception Flows**

- At step 2, the event does not exist or is not owned by the organizer. The system does not permit the modification; the exact response is unspecified.
- At step 4, submitted changes are invalid. The system does not save those changes; the exact validation response is unspecified.
- If the actor is unauthenticated or lacks the Event Organizer role, access is denied under FR-04.
- If saving fails, the system does not report success. Recovery behavior is unspecified.

### UC04 - Event Exploration

#### Browse Events

| Field | Description |
|---|---|
| Use Case ID | UC04 |
| Use Case Name | Browse Events |
| Brief Description / Goal | Let Volunteers discover events that are open for applications and have available volunteer capacity. |
| Primary Actor | Volunteer |
| Supporting Actors | None specified. |
| Trigger | The Volunteer requests the available event list. |
| Preconditions | The primary actor is a Volunteer. FR-07 does not specify whether browsing requires an authenticated session. |
| Postconditions | A list of available events is displayed; cancelled and fully staffed events are excluded. |
| Business Rules / Constraints | Results are open for applications and have available capacity. Optional browsing criteria may be supplied. |
| Related Functional Requirement IDs | FR-07. FR-04 applies if browsing is protected. |
| Related Use Cases / Dependencies | Events must exist, ordinarily through Create Events or prior event data. No preceding Search Events or View Event Details action is required. |

**Main Success Scenario**

1. The Volunteer requests to browse events and may provide browsing criteria.
2. The system retrieves events open for applications with available capacity.
3. The system displays the available events.

**Alternative Flows**

- At step 1, the Volunteer omits optional criteria; the system lists all events meeting the availability rules.
- At step 3, no events meet the availability rules; the result list is empty. Additional empty-state wording is unspecified.

**Exception Flows**

- If the event list cannot be retrieved, the system cannot display the requested results. The exact error response is unspecified.
- If browsing is protected and the request is unauthenticated or the user lacks the Volunteer role, access is denied under FR-04.

#### Search Events

| Field | Description |
|---|---|
| Use Case ID | UC04 |
| Use Case Name | Search Events |
| Brief Description / Goal | Let Volunteers find matching events with search text and optional date or location filters. |
| Primary Actor | Volunteer |
| Supporting Actors | None specified. |
| Trigger | The Volunteer submits search text, optionally with a date or location filter. |
| Preconditions | The primary actor is a Volunteer. FR-08 does not specify whether searching requires an authenticated session. |
| Postconditions | Matching events are displayed, excluding cancelled and fully staffed events. |
| Business Rules / Constraints | Search covers event titles, descriptions, dates, and locations according to the entered criteria. Cancelled and fully staffed events are excluded. |
| Related Functional Requirement IDs | FR-08. FR-04 applies if searching is protected. |
| Related Use Cases / Dependencies | Events must exist. FR-08 does not require a preceding Browse Events action. |

**Main Success Scenario**

1. The Volunteer enters search text and may add a date or location filter.
2. The system searches event titles, descriptions, dates, and locations using the supplied criteria.
3. The system excludes cancelled and fully staffed events.
4. The system displays matching events.

**Alternative Flows**

- At step 1, the Volunteer omits either or both optional filters; the system searches using the criteria provided.
- At step 4, no events match; the result list is empty. Additional empty-state wording is unspecified.

**Exception Flows**

- If the search cannot be completed, the system cannot display matching results. The exact error response is unspecified.
- If searching is protected and the request is unauthenticated or the user lacks the Volunteer role, access is denied under FR-04.

#### View Event Details

| Field | Description |
|---|---|
| Use Case ID | UC04 |
| Use Case Name | View Event Details |
| Brief Description / Goal | Show a Volunteer the specified details for a selected event. |
| Primary Actor | Volunteer |
| Supporting Actors | None specified. |
| Trigger | The Volunteer requests event details using an event ID. |
| Preconditions | The primary actor is a Volunteer and supplies an event ID. FR-09 does not specify whether viewing details requires an authenticated session. |
| Postconditions | For a valid event ID, the event details are displayed. |
| Business Rules / Constraints | Display the event title, description, date, location, required volunteer capacity, and event status. Only valid event IDs return details. |
| Related Functional Requirement IDs | FR-09. FR-04 applies if viewing details is protected. |
| Related Use Cases / Dependencies | The event must exist. The requirements do not require it to have been selected through Browse Events or Search Events. |

**Main Success Scenario**

1. The Volunteer selects an event and requests its details using the event ID.
2. The system retrieves the event associated with that ID.
3. The system displays its title, description, date, location, required volunteer capacity, and status.

**Alternative Flows**

- The Volunteer may request an event ID obtained outside a preceding browse or search interaction; the same validation and display steps apply.

**Exception Flows**

- At step 2, the event ID is invalid or does not identify an event. The system returns no details; the exact response is unspecified.
- If viewing details is protected and the request is unauthenticated or the user lacks the Volunteer role, access is denied under FR-04.

#### Apply for Events

| Field | Description |
|---|---|
| Use Case ID | UC04 |
| Use Case Name | Apply for Events |
| Brief Description / Goal | Allow an authenticated Volunteer to apply for an eligible event. |
| Primary Actor | Volunteer |
| Supporting Actors | None specified. |
| Trigger | The Volunteer submits an application for an event. |
| Preconditions | The Volunteer has an account, is authenticated, and has the Volunteer role. The event exists and is open for applications. |
| Postconditions | On success, one application is saved for the Volunteer and event with Pending status, and confirmation is provided. |
| Business Rules / Constraints | Only Volunteers may apply. Cancelled or full events are ineligible. Duplicate applications are not allowed. Availability and duplicate checks must pass before saving. |
| Related Functional Requirement IDs | FR-10; FR-02 requires authentication for protected features, and FR-04 applies to role authorization. |
| Related Use Cases / Dependencies | Depends on Increment 1 authentication and Volunteer role assignment. The event must already exist; discovery through browsing, searching, or details is not a required preceding action. |

**Main Success Scenario**

1. The authenticated Volunteer selects an event and submits an application.
2. The system verifies the actor has the Volunteer role.
3. The system checks that the event is not cancelled and has available capacity.
4. The system checks that the Volunteer has not already applied to the event.
5. The system saves the application with Pending status.
6. The system confirms the application.

**Alternative Flows**

- At step 1, the Volunteer may begin from an event found through browsing, search, or event details; the same validation and save steps apply.

**Exception Flows**

- At step 2, the user is unauthenticated or does not have the Volunteer role. The system denies the application and saves nothing.
- At step 3, the event is cancelled, full, or otherwise unavailable. The system denies the application and saves nothing.
- At step 4, an application for this Volunteer and event already exists. The system prevents a duplicate and saves nothing new.
- If the event ID is invalid or the application cannot be saved, no successful confirmation is produced. The precise error behavior is unspecified.

### UC05 — View Event Applications

| Field | Description |
|---|---|
| Use Case ID | UC05 |
| Use Case Name | View Event Applications |
| Primary Actor | Event Organizer |
| Secondary Actors | None specified |
| Description | Displays applications and their statuses for an event owned by the Event Organizer. |
| Preconditions | The actor is authenticated, has the Event Organizer role, and the event exists. |
| Postconditions | Applications and statuses for the organizer's event are displayed. |
| Main Success Scenario | 1. **Event Organizer:** Selects an event. <br>2. **System:** Verifies event ownership. <br>3. **System:** Retrieves applications and statuses for the event. <br>4. **System:** Displays the applications. |
| Alternative Flows | None specified. |
| Exception Flows | **At step 2:** If the event does not belong to the organizer, access is denied. Exact response unspecified. |
| Related Functional Requirements | FR-11; FR-04 applies as a protected operation. |

### UC05 — Approve or Reject Applications

| Field | Description |
|---|---|
| Use Case ID | UC05 |
| Use Case Name | Approve or Reject Applications |
| Primary Actor | Event Organizer |
| Secondary Actors | Email Service (design only). Application status emails are **not implemented in v1.0.0/v1.0.1**. |
| Description | Allows an Event Organizer to decide an application for an event they own, subject to application status and event capacity. |
| Preconditions | The actor is authenticated, has the Event Organizer role, and the application belongs to an event they own. |
| Postconditions | The application status is updated to Approved or Rejected. |
| Main Success Scenario | 1. **Event Organizer:** Selects an application and submits an approval or rejection decision. <br>2. **System:** Verifies event ownership and checks application status and available capacity. <br>3. **System:** Updates the status according to the decision, ensuring approved volunteers do not exceed capacity. <br>4. **System:** Confirms the updated status. |
| Alternative Flows | **At step 1:** The organizer approves or rejects the application. |
| Exception Flows | **At step 2:** If the event is not owned by the organizer, the status does not change. If capacity is insufficient, approval cannot be completed. Behavior for other invalid statuses is unspecified. |
| Related Functional Requirements | FR-12; FR-04 applies as a protected operation. |

**Email Service clarification:** The system saves the approval or rejection and confirms the updated status to the organizer. Volunteers can view their status in the application. The system sends no email. FR-12 does not specify message content or how to handle delivery failures.

### UC05 — View Application Status

| Field | Description |
|---|---|
| Use Case ID | UC05 |
| Use Case Name | View Application Status |
| Primary Actor | Volunteer |
| Secondary Actors | None specified |
| Description | Displays the current statuses of applications submitted by the Volunteer. |
| Preconditions | The actor is authenticated and has the Volunteer role. |
| Postconditions | The volunteer's applications and Pending, Approved, or Rejected statuses are displayed. |
| Main Success Scenario | 1. **Volunteer:** Requests application status. <br>2. **System:** Retrieves applications submitted by that volunteer and their statuses. <br>3. **System:** Displays the applications and statuses. |
| Alternative Flows | None specified. |
| Exception Flows | Behavior if the volunteer has no applications or the data is unavailable is unspecified. |
| Related Functional Requirements | FR-13; FR-04 applies as a protected operation. |

### UC06 — Assign Tasks to Volunteers

| Field | Description |
|---|---|
| Use Case ID | UC06 |
| Use Case Name | Assign Tasks to Volunteers |
| Primary Actor | Event Organizer |
| Secondary Actors | None specified |
| Description | Allows an Event Organizer to assign a task to a volunteer approved for the relevant event. |
| Preconditions | The actor is authenticated, has the Event Organizer role, and the volunteer is approved for the event. |
| Postconditions | The task assignment is saved and confirmation and task details are provided. |
| Main Success Scenario | 1. **Event Organizer:** Provides event ID, volunteer ID, task name, and description. <br>2. **System:** Verifies the volunteer is approved for the event. <br>3. **System:** Saves the task assignment. <br>4. **System:** Confirms the assignment and its details. |
| Alternative Flows | None specified. |
| Exception Flows | **At step 2:** If the volunteer is not approved for the event, the task is not assigned. Exact response unspecified. |
| Related Functional Requirements | FR-14; FR-04 applies as a protected operation. |

### UC06 — View Assigned Tasks

| Field | Description |
|---|---|
| Use Case ID | UC06 |
| Use Case Name | View Assigned Tasks |
| Primary Actor | Volunteer |
| Secondary Actors | None specified |
| Description | Displays tasks assigned to the Volunteer. |
| Preconditions | The actor is authenticated and has the Volunteer role. |
| Postconditions | The volunteer's assigned tasks and details are displayed. |
| Main Success Scenario | 1. **Volunteer:** Requests assigned tasks. <br>2. **System:** Retrieves tasks assigned to that volunteer. <br>3. **System:** Displays the tasks and details. |
| Alternative Flows | None specified. |
| Exception Flows | Behavior if the volunteer has no assigned tasks or the data is unavailable is unspecified. |
| Related Functional Requirements | FR-15; FR-04 applies as a protected operation. |

### UC06 — Record Volunteer Attendance

| Field | Description |
|---|---|
| Use Case ID | UC06 |
| Use Case Name | Record Volunteer Attendance |
| Primary Actor | Event Organizer |
| Secondary Actors | None specified |
| Description | Allows an authorized Event Organizer to manually record a volunteer's attendance for their event. |
| Preconditions | The actor is authenticated and authorized for the event. Event and volunteer information is valid. |
| Postconditions | The attendance record is saved and confirmation is provided. |
| Main Success Scenario | 1. **Event Organizer:** Provides event ID, volunteer ID, and attendance status. <br>2. **System:** Verifies the event and volunteer information and the organizer's authority. <br>3. **System:** Saves the attendance record. <br>4. **System:** Confirms the record was saved. |
| Alternative Flows | None specified. |
| Exception Flows | **At step 2:** If information is invalid or the organizer is not authorized for the event, the record is not saved. Exact response unspecified. |
| Related Functional Requirements | FR-16; FR-04 applies as a protected operation. |

### UC06 — Calculate Volunteer Hours

| Field | Description |
|---|---|
| Use Case ID | UC06 |
| Use Case Name | Calculate Volunteer Hours |
| Primary Actor | Event Organizer |
| Secondary Actors | None specified |
| Description | Stores hours entered by the organizer and calculates a volunteer's total across events. The diagram shows this use case included by Record Volunteer Attendance. |
| Preconditions | Attendance information exists and the organizer has entered hours for the relevant participation. |
| Postconditions | Valid recorded hours are included in the volunteer's updated total. |
| Main Success Scenario | 1. **Event Organizer:** Enters volunteer hours associated with attendance records. <br>2. **System:** Checks that entered hours are non-negative. <br>3. **System:** Stores entered hours and calculates the volunteer's total across events using valid recorded hours. <br>4. **System:** Makes the updated total available. |
| Alternative Flows | The diagram links this use case to attendance recording with `<<include>>`; whether hours are entered at attendance-recording time is unspecified. |
| Exception Flows | **At step 2:** Negative hours are invalid and are not included. Exact response unspecified. |
| Related Functional Requirements | FR-17; included by FR-16 in the diagram. |

### UC06 — View Attendance Records and Total Hours

| Field | Description |
|---|---|
| Use Case ID | UC06 |
| Use Case Name | View Attendance Records and Total Hours |
| Primary Actor | Volunteer |
| Secondary Actors | None specified |
| Description | Displays the Volunteer's attendance history and total recorded volunteer hours. |
| Preconditions | The actor is authenticated and has the Volunteer role. |
| Postconditions | The volunteer's attendance records and total hours are displayed. |
| Main Success Scenario | 1. **Volunteer:** Requests attendance records and total hours. <br>2. **System:** Retrieves that volunteer's records and total recorded hours. <br>3. **System:** Displays the records and total. |
| Alternative Flows | None specified. |
| Exception Flows | Behavior if the volunteer has no records or the data is unavailable is unspecified. |
| Related Functional Requirements | FR-18; FR-04 applies as a protected operation. |

### UC07 — View Event Participation Statistics

| Field | Description |
|---|---|
| Use Case ID | UC07 |
| Use Case Name | View Event Participation Statistics |
| Primary Actor | Event Organizer |
| Secondary Actors | None specified |
| Description | Displays participation statistics for an event owned by the Event Organizer. |
| Preconditions | The actor is authenticated, has the Event Organizer role, and the event exists. |
| Postconditions | Application counts, attendance counts, and volunteer hours for the event are displayed. |
| Main Success Scenario | 1. **Event Organizer:** Selects an event for statistics. <br>2. **System:** Verifies event ownership. <br>3. **System:** Calculates statistics using application and attendance records. <br>4. **System:** Displays the statistics. |
| Alternative Flows | None specified. |
| Exception Flows | **At step 2:** If the event is not owned by the organizer, its statistics are not made available. Exact response unspecified. |
| Related Functional Requirements | FR-19; FR-04 applies as a protected operation. See the [event participation activity diagram](../uml/activity%20diagrams/AD%20Increment%204%20%28Participation%20Statistics%29.puml). |

**Implemented API behavior:** `GET /api/organizer/events/{event_id}/statistics` requires an authenticated Event Organizer and ownership of the event. A missing event returns 404; another organizer receives 403. The response contains total, Pending, Approved and Rejected applications; Present and Absent attendance counts; and total recorded hours. Events with no child rows return numeric zeroes.

### UC07 — View Overall Platform Statistics

| Field | Description |
|---|---|
| Use Case ID | UC07 |
| Use Case Name | View Overall Platform Statistics |
| Primary Actor | Administrator |
| Secondary Actors | None specified |
| Description | Displays platform-wide summaries derived from user, event, application, and volunteer-hours data. |
| Preconditions | The actor is authenticated and has the Administrator role. |
| Postconditions | Overall platform statistics and summaries are displayed. |
| Main Success Scenario | 1. **Administrator:** Requests platform statistics and may provide date filters. <br>2. **System:** Aggregates user, event, application, and volunteer-hours data. <br>3. **System:** Displays statistics and summaries. |
| Alternative Flows | **At step 1:** Date filters may be provided or omitted. |
| Exception Flows | Behavior if platform data is unavailable or a filter is invalid is unspecified. |
| Related Functional Requirements | FR-21; FR-04 applies as a protected operation. See the [overall platform statistics activity diagram](../uml/activity%20diagrams/AD%20Increment%204%20%28Platform%20Statistics%29.puml). |

**Implemented API behavior:** `GET /api/admin/statistics` requires an authenticated Administrator. Optional inclusive `start_date` and `end_date` query parameters use exact `YYYY-MM-DD`; malformed dates and reversed ranges return 400. Date bounds scope events, applications and attendance through `events.event_date`; user totals remain platform-wide. Reports are calculated on demand from existing tables. The Administrator frontend sends the optional bounds and renders returned metrics. Current live browser/database verification is documented in [testing](testing.md#final-integration-verification).

### OPS-01 — Perform Automated Daily Backup

| Field | Description |
|---|---|
| Use Case ID | OPS-01 |
| Use Case Name | Perform Automated Daily Backup |
| Primary Actor | Not specified; the diagram shows no initiating human actor. |
| Secondary Actors | Cloud Backup Storage |
| Description | Automated daily offsite backup is **not implemented in v1.0.0/v1.0.1**. The steps below describe the intended design. |
| Preconditions | Application data is available for backup and Cloud Backup Storage can be reached. The initiating mechanism is unspecified. |
| Postconditions | On success, a backup is stored offsite. The stated retention target is at least 30 days. |
| Main Success Scenario | 1. **System:** Initiates the automated daily backup. <br>2. **System:** Transfers the backup to Cloud Backup Storage over HTTPS, as stated in the external interfaces section. <br>3. **Cloud Backup Storage:** Stores the backup. |
| Alternative Flows | None specified. |
| Exception Flows | Retry, alerting, or recovery behavior if backup or storage fails is unspecified. |
| Related Functional Requirements | None. Related non-functional requirement: NFR-02. |

### OPS-02 — Recover Service and Restore Data

| Field | Description |
|---|---|
| Use Case ID | OPS-02 |
| Use Case Name | Recover Service and Restore Data |
| Primary Actor | Not specified; the diagram shows no initiating human actor. |
| Secondary Actors | Cloud Backup Storage |
| Description | Restoration from Cloud Backup Storage is **not implemented in v1.0.0/v1.0.1**. The steps below describe the intended recovery process. The four-hour target is unverified. |
| Preconditions | A service failure has occurred and a usable backup is available. Who declares an incident or initiates recovery is unspecified. |
| Postconditions | Service is restored to normal operation within the stated four-hour objective after a declared incident. |
| Main Success Scenario | 1. **Unspecified operations role/system:** Initiates recovery after an incident is declared. <br>2. **System:** Retrieves backup data from Cloud Backup Storage. <br>3. **System:** Restores data and service. <br>4. **System:** Resumes normal operation within the recovery objective. |
| Alternative Flows | None specified. |
| Exception Flows | Behavior if a backup is unavailable or restoration fails is unspecified. |
| Related Functional Requirements | None. Related non-functional requirement: NFR-03. |

## 4. Traceability Table

| Use Case ID | Use Case Name | Related Functional Requirement IDs |
|---|---|---|
| UC01 | Create a User Account | FR-01 |
| UC01 | User Login and Logout | FR-02 |
| UC02 | User Roles Management | FR-03 |
| UC02 | Role-Based Access Control | FR-04 |
| UC03 | Create Events | FR-05; FR-04 applies |
| UC03 | Edit and Cancel Events | FR-06; FR-04 applies |
| UC04 | Browse Events | FR-07 |
| UC04 | Search Events | FR-08 |
| UC04 | View Event Details | FR-09 |
| UC04 | Apply for Events | FR-10; FR-04 applies |
| UC05 | View Event Applications | FR-11; FR-04 applies |
| UC05 | Approve or Reject Applications | FR-12; FR-04 applies |
| UC05 | View Application Status | FR-13; FR-04 applies |
| UC06 | Assign Tasks to Volunteers | FR-14; FR-04 applies |
| UC06 | View Assigned Tasks | FR-15; FR-04 applies |
| UC06 | Record Volunteer Attendance | FR-16; FR-04 applies |
| UC06 | Calculate Volunteer Hours | FR-17; included by FR-16 in the diagram |
| UC06 | View Attendance Records and Total Hours | FR-18; FR-04 applies |
| UC07 | View Event Participation Statistics | FR-19; FR-04 applies |
| UC02 | Manage User Accounts | FR-20; FR-04 applies |
| UC07 | View Overall Platform Statistics | FR-21; FR-04 applies |
| OPS-01 | Perform Automated Daily Backup | None specified; related NFR-02 |
| OPS-02 | Recover Service and Restore Data | None specified; related NFR-03 |

## 5. Validation Findings and Missing Information

- Functional Use Case IDs follow `docs/incremental_development_plan.md`: UC01/UC02 are Increment 1; UC03/UC04 cover Increment 2; UC05/UC06 cover Increment 3; and UC07 covers Increment 4.
- The six Increment 2 descriptions are grouped under UC03 (Event Management) and UC04 (Event Exploration), with FR-05 through FR-10 traced individually in the table above.
- The Increment 2 actors match `uml/use case diagrams/UCD Increment 2.puml`: Event Organizer for UC03 actions and Volunteer for UC04 actions. Increment 1 role and authentication policies are dependencies for protected actions.
- FR-04 applies to protected operations. Browsing, searching, and viewing event details do not explicitly state whether login is required; this document leaves that behavior open.
- The requirements do not specify exact validation messages, empty-result messages, or persistence-failure recovery behavior. These gaps are recorded without adding behavior.
- FR-11 through FR-18 and FR-19/FR-21 remain within their later-increment groups. Backup and recovery map to NFR-02 and NFR-03 and are labeled OPS-01/OPS-02 rather than treated as roadmap functional use cases.
