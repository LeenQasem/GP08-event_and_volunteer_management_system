# Increment 2 Sequence Diagrams: Prompt Record

## Metadata

- **Project / increment:** Event & Volunteer Management System - Increment 2: Event Management and Exploration
- **Version:** v0.2.0-design
- **Agent / tool:** Codex; PlantUML Python client with the PlantUML rendering server
- **Objective:** Create high-level and low-level UML sequence diagrams for all six Increment 2 event use cases, aligned with the finalized repository artifacts and Increment 1 visual conventions.
- **Requirements covered:** FR-05 through FR-10; UC03 (Create Events; Edit and Cancel Events) and UC04 (Browse Events; Search Events; View Event Details; Apply for Events).
- **References inspected:** `docs/requirements.md`; `docs/incremental_development_plan.md`; `docs/use_case_descriptions.md`; `docs/architecture.md`; all four Increment 1 sequence diagram sources and their PNG renders; `uml/class diagrams/CD Increment 1.puml`; `uml/class diagrams/CD Increment 2.puml`; `uml/entity relationship diagrams/ERD Increment 2.puml`; all six Increment 2 activity diagram sources and PNG renders under `uml/activity diagrams/`; existing sequence-related prompt records under `prompts/`.
- **Expected outputs:** Twelve `.puml` sources in `uml/sequence diagrams/`; matching PNGs in `uml/sequence diagrams/rendered/`; this prompt record.

## Modeling instructions

Create one high-level and one low-level sequence diagram for each FR-05 through FR-10 action. High-level diagrams show the actor, system-level interaction, major alternatives, and outcome. Low-level diagrams use `EventController`, `EventExplorationController`, `User`, `Event`, and `EventApplication` only where relevant, with method names from `CD Increment 2.puml`, validation/authorization checks, returned values, and persistence interactions justified by the documented MySQL architecture. Do not add repositories, services, or new class lifelines. Represent browsing, searching, and viewing without assuming authentication. Show authenticated `EVENT_ORGANIZER` checks for create/edit/cancel and authenticated `VOLUNTEER` checks for apply. Event cancellation sets `Cancelled`; cancelled events cannot accept applications. Show event capacity and duplicate checks before application creation and set new application status to `Pending`. Do not include application approval or rejection, which belong to Increment 3.

Use UML sequence notation, `alt` fragments for decision outcomes, `opt` for optional search filters, and `loop` only for candidate-event eligibility filtering. Keep the Increment 1 style and keep high-level diagrams simpler than low-level diagrams. The six activity diagrams are supporting behavior references; the class diagram is the authority for named operations and class participants.

## Design observations and unresolved rules

- The Increment 2 class diagram does not model a persistence class or persistence operations, although `docs/architecture.md` specifies MySQL persistence. Low-level diagrams therefore use a generic `MySQL persistence` database lifeline for reads/writes and do not imply a new application class.
- `Event` and `EventApplication` creation are represented as object creation messages, but the class diagram does not list constructors for either class. No constructor signatures were added to the class diagram.
- Each Pending application reserves one place. Availability is required capacity minus the event's Pending application count. Applying requires an Open event, available capacity, and no duplicate; capacity validation and insertion must be transaction-safe against concurrent overbooking.
- The repository's actual diagram paths and finalized activity filenames were used rather than obsolete paths in older planning text.

## Acceptance criteria

- Exactly twelve Increment 2 `.puml` files exist, two per use case, with matching rendered PNG files.
- The six use cases align with FR-05 through FR-10 and the corresponding descriptions/activity diagrams.
- Low-level participants and named operations agree with the Increment 2 class diagram; no Increment 3 behavior or invented service/repository class is introduced.
- Authorization, validation, ownership, eligibility, duplicate, and missing-event outcomes appear where applicable; optional search filters remain optional.
- All twelve sources compile through the PlantUML server and all corresponding PNGs are visually inspected for readable labels, correct fragment boundaries, and sensible ordering.
- Increment 1 sequence diagrams, activity diagrams, class diagrams, ERDs, requirements, use case descriptions, application code, and SQL are unchanged.

## Outputs and validation

- **Sources:** `uml/sequence diagrams/SD Increment 2 - {Create Event, Edit and Cancel Event, Browse Events, Search Events, View Event Details, Apply for Event} - {High Level, Low Level}.puml`
- **Renders:** Same basenames under `uml/sequence diagrams/rendered/` with `.png` extensions.
- **Compilation and rendering:** Each of the twelve final sources was processed successfully by the PlantUML Python client against `https://www.plantuml.com/plantuml/png/`; each produced a PNG.
- **Visual review:** Every PNG was opened and inspected for readability, layout, lifelines, message order, and alternatives. The final Apply for Event and View Event Details renders were reviewed after source corrections and re-rendering.
