# Increment 2 Cumulative ERD: Prompt Record

## Metadata

- **Project / Increment:** Event & Volunteer Management System — Increment 2: Event Management and Exploration
- **Version:** v0.2.0-design
- **Coding agent:** Codex
- **Goal:** Update the cumulative database ERD through Increment 2 while preserving the Increment 1 relational model and adding event and application persistence.
- **Requirements:** FR-05 through FR-10; relevant Increment 1 constraints from FR-01 through FR-04.
- **References:** `docs/requirements.md`; `docs/incremental_development_plan.md`; `docs/use_case_descriptions.md`; `docs/architecture.md`; `docs/traceability_matrix.md`; `src/database/schema.sql`; `src/database/operations.sql`; `src/database/seed.sql`; `src/database/README.md`; `uml/entity relationship diagrams/ERD Increment 1.puml`; `uml/class diagrams/CD Increment 1.puml`; Increment 2 activity diagrams under `uml/activity diagrams/`.
- **Expected outputs:** `uml/entity relationship diagrams/ERD Increment 2.puml`; `uml/entity relationship diagrams/rendered/ERD Increment 2.png`; this prompt record.

## Task and design instructions

Create a cumulative PlantUML Entity Relationship Diagram using entity notation and Crow's Foot cardinalities. The diagram contains exactly five entities: `Role`, `User`, `UserSession`, `Event`, and `EventApplication`. Preserve the existing Increment 1 tables' attributes, keys, constraints, security fields, and relationships using `src/database/schema.sql` as the authority. Include `users.created_at` and `users.updated_at`, which are in SQL but absent from the original Increment 1 diagram. Do not edit that historical diagram.

Add `Event` for FR-05 through FR-09 and `EventApplication` for FR-10. Event ownership and volunteer application references point to `User`; do not create role-specific user tables. Each event has exactly one organizer; each application has exactly one volunteer and one event. A user/event pair can have at most one application, enforced by a composite unique constraint. New applications default to `Pending`; do not add approval/rejection workflow states from Increment 3. Event capacity is a positive integer. Event status distinguishes `Open` from `Cancelled`.

Use data types compatible with MySQL conventions in the existing schema. Show PKs, FKs, nullability, defaults, unique and check constraints. Use a date-only event field because FR-05 and FR-09 request a date and do not specify event time. Application submission time uses `DATETIME DEFAULT CURRENT_TIMESTAMP`, consistent with existing database timestamp fields. Label implementation choices not specified by requirements as assumptions.

Document that organizer/volunteer role validation depends on role-based authorization: a foreign key to `users` cannot enforce a specific role. Each Pending application reserves exactly one place, so available capacity equals required capacity minus the number of Pending applications for the event. Applications require an Open event, remaining capacity, and no existing application by that volunteer; the composite unique constraint prevents duplicates. Full or Cancelled event checks are application-level rules, and capacity validation plus insertion must be transaction-safe against concurrent overbooking. Distinguish these business rules from database-enforced constraints. Do not add a stored capacity counter, entities, or workflows for Increment 3 or Increment 4.

## Acceptance criteria

- The source shows all five entities, preserving the three Increment 1 entities and their relationships and reflecting the current SQL schema.
- The new event and application relationships have the required Crow's Foot optionality and cardinality.
- `EventApplication` represents the volunteer/event association, has a `Pending` default, and prevents duplicate pairs with a composite unique constraint.
- Positive capacity, event status, keys, nullability, and relevant integrity rules are visible.
- The source renders to the requested PNG and the result is visually inspected for readability and layout.
- The Increment 1 ERD, SQL files, application source, class diagram, activity diagrams, requirements, and unrelated prompts remain unchanged.
- No later-increment entities or approval/rejection workflow is included.

## Documentation observations

- The Increment 1 ERD omits `created_at` and `updated_at` from `User`; the SQL schema defines both, so the cumulative diagram includes them.
- FR-05/FR-09 specify an event date but no event time. `DATE` is used and no time or timezone field is invented, although NFR-25 calls for a consistent time-zone strategy and displays event times where applicable.
- Each Pending application reserves one place. Available capacity is required capacity minus the event's Pending application count; capacity/eligibility checks are application-level and must be transaction-safe when applying.
- The database README says the existing implementation is Increment 1 only and documents a conflict with architecture/traceability about persisted sessions versus stateless JWT. This ERD follows the SQL for the preserved session entity; it does not resolve that broader authentication conflict.
- The existing activity diagram directory uses descriptive filenames that differ from several paths listed in older planning documentation. The repository's actual files are used as references.

## Validation record

- PlantUML source: `uml/entity relationship diagrams/ERD Increment 2.puml`
- PNG: `uml/entity relationship diagrams/rendered/ERD Increment 2.png`
- PlantUML rendered the source successfully to PNG through the configured PlantUML server using the installed Python PlantUML client. The local PlantUML JAR was present in the VS Code extension, but Java was not installed/on PATH, so the documented `java -jar` local command was unavailable.
- The generated PNG was opened and visually inspected. Entities, constraints, notes, and Crow's Foot connections are readable, with a compact top-to-bottom arrangement and no overlapping entities or relationship lines.
