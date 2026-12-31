# Increment 4 End-to-End Audit Prompt

**Agent:** Codex

## Objective

Audit and synchronize project documentation and verify UML, database and Python backend consistency across Increments 1-4, FR-01-FR-21 and UC01-UC07.

## Constraints

- Do not modify anything inside `src/frontend/`.
- Do not modify `docs/requirements.md`.
- Report actual test and integration evidence; do not claim unrun database/UI checks.

## Scope

- Check Increment 4 UML, SQL aggregations and smoke queries, report models, analytics service/controller/routes and tests against the existing Increment 1-3 architecture and schema.
- Document all increments consistently in architecture, roadmap, project description, traceability, use-case descriptions, testing, report, README and AI development log.
- Record verified test totals and note that Increment 4 statistics UI integration is pending teammate work.

## Verification

Run `python -m unittest discover -s src/backend -p "test_*.py" -v`. Inspect UML source and existing renders, SQL/schema names and route/service/test alignment. Record any live database or rendering tool limits accurately.
