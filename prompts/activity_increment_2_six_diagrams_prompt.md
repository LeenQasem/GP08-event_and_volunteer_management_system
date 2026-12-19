# Task: Create Increment 2 UML Activity Diagrams from Scratch

You are working on the Event & Volunteer Management System.

Your task is to design and create the UML Activity Diagrams for **Increment 2: Event Management & Exploration**.

This is a fresh diagram-design task. Do not continue, repair, or reuse the structure of previous Increment 2 Activity Diagram attempts. Start the modeling process from the finalized project documentation and requirements.

The final deliverable must contain **exactly six separate Activity Diagrams, one for each Increment 2 use case**.

---

## 1. Repository Inspection and Source Documents

Before creating anything, inspect the repository and identify:

- `docs/requirements.md`
- `docs/incremental_development_plan.md`
- The finalized Use Case Descriptions document.
- The existing Increment 1 Activity Diagram.
- Existing UML folder organization and naming conventions.
- Existing PlantUML rendering configuration.
- The `prompts/` directory.

### Source of truth

Use the following priority:

1. Finalized Use Case Descriptions: primary source for the individual workflows.
2. Requirements document: authoritative source for functional rules and constraints.
3. Incremental Development Plan: authoritative source for Increment 2 scope.
4. Existing Increment 1 Activity Diagram: reference for visual conventions and general modeling style.

Do not invent workflows, business rules, or requirements.

If you find contradictions between the documents, report them rather than silently resolving them.

For Increment 2 capacity checks, each Pending application reserves one place. Available capacity equals the event's required capacity minus its number of Pending applications. Browse and search exclude full or cancelled events, and submission rejects full or cancelled events.

## 2. Required Activity Diagrams

Create exactly six diagrams.

### Diagram 1: Create Event

- Use Case: UC03 – Create Events
- Requirement: FR-05
- Actor: Event Organizer

Represent the documented workflow, including:

- Organizer initiates event creation.
- Authorization check.
- Organizer enters event information:
  - Title
  - Description
  - Date
  - Location
  - Required volunteer capacity
- System validates the information.
- Required capacity must be a positive whole number.
- Invalid information produces validation errors and allows correction.
- Valid information is saved.
- System displays successful creation confirmation.

Include the appropriate success and failure paths.

### Diagram 2: Edit and Cancel Event

- Use Case: UC03 – Edit and Cancel Events
- Requirement: FR-06
- Actor: Event Organizer

Represent:

- Organizer selects an event.
- System verifies authorization.
- System verifies event ownership.
- Organizer chooses between editing and cancelling.

Editing workflow:
- Display existing information.
- Organizer modifies event information.
- System validates changes.
- Invalid changes produce errors and allow correction.
- Valid changes are saved.
- Display confirmation.

Cancellation workflow:
- Organizer initiates cancellation.
- Organizer confirms cancellation.
- System updates the event status to cancelled.
- Display confirmation.

Ensure ownership and authorization failure paths are represented.

A cancelled event cannot accept new applications.

### Diagram 3: Browse Events

- Use Case: UC04 – Browse Events
- Requirement: FR-07
- Actor: Volunteer

Represent:

- Volunteer opens event browsing.
- System retrieves available events.
- System excludes cancelled events.
- System excludes events that have reached capacity.
- System displays available events.
- If no events are available, display an appropriate message.

Browsing criteria may be optional.

### Diagram 4: Search Events

- Use Case: UC04 – Search Events
- Requirement: FR-08
- Actor: Volunteer

Represent:

- Volunteer initiates a search.
- Volunteer enters search criteria.
- Criteria may include title, description, date, and location.
- System processes the search.
- System excludes cancelled and full events.
- System displays matching results.
- If no results exist, display an appropriate message.
- Volunteer may modify the criteria and search again.

### Diagram 5: View Event Details

- Use Case: UC04 – View Event Details
- Requirement: FR-09
- Actor: Volunteer

Represent:

- Volunteer selects an event.
- System receives the event identifier.
- System checks whether the event exists.
- If it exists, system retrieves and displays:
  - Title
  - Description
  - Date
  - Location
  - Required volunteer capacity
  - Event status
- If the event identifier is invalid or the event does not exist, display an appropriate error.

### Diagram 6: Apply for Event

- Use Case: UC04 – Apply for Events
- Requirement: FR-10
- Actor: Volunteer

Represent the complete documented workflow:

- Volunteer initiates an application.
- System verifies Volunteer authorization.
- System retrieves the selected event.
- System checks event existence.
- System checks that the event is not cancelled.
- System checks that the event has not reached capacity.
- System checks whether the volunteer has already applied.
- If a check fails, display the appropriate error and stop the process.
- If all checks succeed, create and save the application.
- Set initial application status to `Pending`.
- Display application submission confirmation.

Clearly distinguish each failure condition.

Do not include application approval/rejection, task assignment, attendance recording, or volunteer-hour calculation. These belong to Increment 3.

---

## 3. Modeling and Notation Requirements

Every diagram must:

- Use correct UML Activity Diagram notation.
- Be written in PlantUML.
- Include initial and final nodes.
- Include appropriate actions and decision nodes.
- Use merge nodes where appropriate.
- Label decision branches with meaningful guard conditions.
- Use swimlanes to distinguish actor actions from System actions.
- Keep each use case's workflow self-contained.
- Represent alternative and exception flows where documented.
- Distinguish user actions from system processing.

Use the following swimlanes:

| Activity Diagram | Swimlanes |
|---|---|
| Create Event | Event Organizer, System |
| Edit and Cancel Event | Event Organizer, System |
| Browse Events | Volunteer, System |
| Search Events | Volunteer, System |
| View Event Details | Volunteer, System |
| Apply for Event | Volunteer, System |

Do not introduce unnecessary technical implementation details.

## 4. Visual Design and Readability

Use the existing Increment 1 Activity Diagram as a visual reference.

The six diagrams must be:

- Clean and professional.
- Easy to read.
- Consistent with one another.
- Visually balanced.
- Reasonably sized.
- Organized with a logical flow direction.
- Free of overlapping elements and unnecessary crossing arrows.

Use concise activity labels without losing the meaning of the workflow.

Do not combine multiple use cases into one diagram.

Do not shrink text excessively to fit the content.

Do not omit required decisions or alternative flows just to make a diagram smaller.

The objective is six focused diagrams that are easy to understand and explain.

## 5. File Organization

Follow the existing repository structure.

Create exactly these six PlantUML source files in the UML directory, adapting names only if the repository uses an established naming convention:

1. `activity_increment_2_create_event.puml`
2. `activity_increment_2_edit_cancel_event.puml`
3. `activity_increment_2_browse_events.puml`
4. `activity_increment_2_search_events.puml`
5. `activity_increment_2_view_event_details.puml`
6. `activity_increment_2_apply_for_event.puml`

Create six matching PNG previews in the existing rendered directory.

## 6. Rendering and Quality Assurance

Render all six PlantUML files.

For each diagram:

1. Verify that the source compiles.
2. Verify that the PNG is generated.
3. Open and visually inspect the PNG.
4. Check text readability.
5. Check for overlapping elements.
6. Check arrow directions and decision branches.
7. Check the overall size and layout.
8. Compare the diagram with its corresponding Use Case Description.

If a diagram has a syntax or visual problem, fix it and render it again.

A successful compilation alone does not count as completed validation.

## 7. Cleanup of Previous Attempts

This is a fresh final implementation of the Increment 2 Activity Diagram deliverables.

First identify all obsolete files from previous Increment 2 Activity Diagram attempts.

### Previous diagram files

Remove obsolete Increment 2 Activity Diagram source files and rendered images, including previous combined diagrams and previous two-diagram or three-diagram attempts.

Only remove files that clearly belong to previous Increment 2 Activity Diagram attempts.

Do not remove:
- Increment 1 Activity Diagrams.
- Other Increment 2 UML diagrams.
- Requirements documents.
- Use Case Descriptions.
- Unrelated rendered images.
- Other project documentation.

### Previous prompt files

Inspect the `prompts/` directory and identify all previous prompt Markdown files specifically created for Increment 2 Activity Diagram generation, debugging, splitting, or refactoring.

Delete those obsolete prompt files.

Do not delete:
- Increment 1 prompt files.
- Increment 2 prompts for other UML diagram types.
- Implementation prompts.
- Unrelated documentation prompts.

Create one new, clean Markdown prompt file for this task, following the repository's naming conventions.

Do not leave obsolete Increment 2 Activity Diagram prompts alongside the new prompt.

## 8. Documentation References

Inspect documentation and diagram indexes for references to obsolete Increment 2 Activity Diagram filenames.

Update only references that need to point to the six final diagrams.

Do not unnecessarily rewrite documentation.

## 9. Final Verification

Before finishing, verify that:

- Exactly six final Increment 2 Activity Diagram `.puml` files exist.
- Exactly six corresponding PNG previews exist.
- All six diagrams correspond to the correct use cases.
- All six are consistent with FR-05 through FR-10.
- All six are based on their finalized Use Case Descriptions.
- All six rendered images have been visually inspected.
- No Increment 3 functionality has been introduced.
- Increment 1 files remain unchanged.
- Obsolete Increment 2 Activity Diagram prompts and files have been removed.
- The new prompt Markdown file exists.
- No unrelated repository files have been modified or deleted.

## 10. Final Summary

Provide:

1. The six final PlantUML file paths.
2. The six final PNG paths.
3. The new prompt Markdown file path.
4. A list of obsolete diagram and prompt files deleted.
5. A list of documentation references updated.
6. Confirmation that all six diagrams compiled and rendered.
7. Confirmation that all six PNGs were visually inspected.
8. Any inconsistencies or assumptions discovered.
9. A complete list of created, modified, and deleted files.

Do not commit or push anything. Leave all changes ready for review.
