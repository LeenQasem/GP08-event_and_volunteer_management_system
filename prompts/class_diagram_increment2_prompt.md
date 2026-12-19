# Increment 2 Cumulative Class Diagram Prompt Record

## Metadata

- **Project / Increment:** Event & Volunteer Management System — Increment 2: Event Management and Exploration
- **Version:** v0.2.0-design
- **Agent / tool:** Codex; PlantUML
- **Objective:** Create a cumulative UML class diagram extending Increment 1 through UC03–UC04, consistent with approved requirements and the Increment 2 ERD.
- **Requirements covered:** FR-01–FR-10, with primary Increment 2 coverage of FR-05–FR-10 and UC03–UC04.
- **References reviewed:** `docs/requirements.md`; `docs/incremental_development_plan.md`; `docs/use_case_descriptions.md`; `docs/architecture.md`; `uml/class diagrams/CD Increment 1.puml` and its rendered PNG; `uml/entity relationship diagrams/ERD Increment 2.puml`; Increment 1 authentication and user-management sequence diagrams; Increment 2 event-creation, event-editing/cancellation, event-browsing, event-search, event-viewing, and event-application activity diagrams; existing records in `prompts/`.
- **Expected outputs:** `uml/class diagrams/CD Increment 2.puml`; `uml/class diagrams/rendered/CD Increment 2.png`; this prompt record.

## Scope and modeling instructions

Retain the Increment 1 `User`, `UserRole`, `AuthController`, and `AdminUserController`, including their existing attributes, responsibilities, and operations. Add `Event`, `EventApplication`, `EventStatus`, `ApplicationStatus`, `EventController`, and `EventExplorationController` for UC03 and UC04 only. Do not include Increment 3 or 4 functionality, including application approval/rejection, tasks, attendance, hours, or reporting.

Model each Event as owned by exactly one existing User acting as an Event Organizer; a User may own zero or more events. Model each EventApplication as belonging to exactly one Volunteer User and one Event; each may have zero or more applications. Do not create Organizer or Volunteer subclasses. Show each User's exactly one `UserRole`, with each role usable by zero or more Users.

Event persistent attributes correspond to the approved ERD: event ID, title, description, date, location, positive required capacity, and status. Application persistent attributes correspond to its ID, Pending status, and submission timestamp; its volunteer and event references are associations. Reflect the composite volunteer/event uniqueness constraint. Use only `Open` and `Cancelled` event states and only `Pending` application status.

Show controller dependencies on the User and event/application classes they use. Event creation/edit/cancellation requires an authenticated Event Organizer; edits and cancellation also verify event ownership. Exploration browse/search results exclude cancelled and fully staffed events; search covers titles, descriptions, dates, and locations. Event detail retrieval uses an event ID. Do not assume browsing, searching, or viewing requires authentication. Applying requires an authenticated Volunteer, an eligible event, and a duplicate check before saving a Pending application.

Each Pending application reserves exactly one place; available capacity is required capacity minus Pending applications for the event. Application validation requires an Open event, at least one remaining place, and no existing volunteer/event application. Capacity validation and insertion must be transaction-safe against concurrent overbooking. Preserve the Increment 1 design's class responsibilities and operations while aligning persistent identifiers with the approved ERD where needed. Use appropriate visibility, types, associations, dependencies, and multiplicities. Do not add repositories, services, interfaces, or unrelated classes.

## Acceptance criteria

- The cumulative model retains all four relevant Increment 1 classes and introduces the required Increment 2 event/application/controller types.
- Persistent Event and EventApplication data matches the Increment 2 ERD; role references remain on one User class.
- Relationships and multiplicities express one role per User, one organizer per Event, and one Volunteer and Event per application.
- Role checks and event ownership verification are represented; browse/search availability, details retrieval, and application behavior are clear.
- Duplicate applications and the Pending-capacity rule are documented.
- No Increment 3/4 classes or operations are introduced.
- PlantUML compiles, the required PNG is rendered from the final source, and visual inspection confirms readability and correct relationships.
- Increment 1 diagrams, ERD, requirements, use-case documentation, activity/sequence diagrams, application code, and SQL remain unchanged.

## Design decision

The Increment 1 class diagram types `User.id` and the administrator role-assignment `userId` as UUID, while the approved Increment 2 ERD defines `User.user_id` as `BIGINT UNSIGNED`. This cumulative diagram aligns these persistent identifiers with the approved ERD; the existing user fields, role relationship, class responsibilities, and operations are otherwise retained. Event identifiers use the same ERD type.

The ERD specifies the existence of role-specific organizer and volunteer references but role enforcement remains an authorization responsibility. `Event.hasAvailableCapacity()` counts Pending applications as one place each; the controller eligibility check requires an Open event, available capacity, and no duplicate application, with transaction-safe capacity validation and insertion.

## Validation

- PlantUML source: `uml/class diagrams/CD Increment 2.puml`
- PNG: `uml/class diagrams/rendered/CD Increment 2.png`
- Compilation: successful with the configured PlantUML server after removing the invalid layout-only 	ogether block.
- Visual inspection: rendered PNG checked for clipped text, overlap, and relationship readability; all classes and relationships are legible.
