# Increment 4 Database Implementation Prompt

## Objective

Implement the Increment 4 database layer for UC07, FR-19, and FR-21 using on-demand aggregates over the existing `users`, `events`, `event_applications`, and `attendance` tables. Do not add physical tables.

## Sources

- `docs/requirements.md`
- `src/database/schema.sql`, `seed.sql`, `operations.sql`, and `increment_3_smoke.sql`
- Existing database documentation and prompt records

## Scope and constraints

- Add a clearly labeled Increment 4 section to `src/database/operations.sql` with parameterized FR-19 event participation metrics scoped to an event owned by the organizer, and FR-21 administrator platform metrics with optional inclusive event-date bounds.
- Count application statuses and attendance statuses, sum recorded hours, and return numeric zeroes when an event has no applications or attendance.
- Use actual project table and column names, role values, and parameter conventions. Keep role authorization in backend service logic where the SQL conventions do so.
- Create `src/database/increment_4_smoke.sql` with read-only checks for active event metrics, zero-activity fallback, unfiltered platform totals, and explicit date bounds.
- Document the smoke script in `src/database/README.md` and preserve the repository prompt-log convention.
- Do not add tables or modify approved requirements/diagrams.

## Verification and reporting

Inspect the resulting SQL and documentation. Run a database smoke script only when a local MySQL instance and appropriate fixture data are available; report actual results and limitations without claiming unexecuted checks passed.
