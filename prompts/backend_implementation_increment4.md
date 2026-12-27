# Increment 4 Backend Implementation Prompt

## Objective

Implement the Increment 4 Python backend for UC07, FR-19, and FR-21, matching the existing backend architecture and `uml/class diagrams/CD Increment 4.puml`.

## Sources

- `src/backend/app.py`, `controllers.py`, `models.py`, `rbac.py`, `database.py`, and `attendance_service.py`
- `src/database/operations.sql`
- `uml/class diagrams/CD Increment 4.puml`
- Existing service, API route, and opt-in MySQL tests

## Scope and constraints

- Add the ReportType, Report, EventStatisticsReport, and PlatformStatisticsReport domain models with decimal hours serialized consistently with existing attendance summaries.
- Add AnalyticsService operations for organizer-owned event participation metrics and administrator platform summaries with optional ISO date bounds.
- Enforce role, authentication, event existence, and ownership rules with the existing status/error conventions.
- Add AnalyticsController and `GET /api/organizer/events/<event_id>/statistics` and `GET /api/admin/statistics` routes.
- Add unit, service, route, and opt-in MySQL integration coverage for authorization, aggregation, zero-activity defaults, and date validation.
- Keep reports on-demand; do not add report tables.
- Save this prompt record under `prompts/` using the existing naming convention.

## Verification

Run `python -m unittest discover -s src/backend -p "test_*.py" -v`. Report any database integration skips or environmental limits accurately.
