# Design: Habit CLI

_Created: 2026-11-28 — MethodSeeker design_

## Goals

- Solve this problem: Habit apps are slow and full of ads; people stop using them.
- Deliver this outcome: A user can log a habit in under 10 seconds and see a weekly streak.
- Ship a tested, documented, working tool — not a demo.

## Non-Goals

- No cloud sync
- no mobile app

## Users

Solo developers who want a fast daily check-in

## Problem

Habit apps are slow and full of ads; people stop using them.

## Success Criteria

A user can log a habit in under 10 seconds and see a weekly streak.

## Constraints

- Python stdlib only, offline

## Architecture

### Components

- CLI entrypoint
- Core logic
- Local storage
- Tests

### Data Flow

User runs a CLI command -> core logic validates input -> local JSON/Markdown state is read or updated -> a human-readable report or file is produced.

### Files

- CLI entrypoint (argument parsing, exit codes)
- Core module (pure logic, no I/O, unit-testable)
- State file (JSON) + generated Markdown docs
- Test suite (unit + end-to-end CLI tests)

## Decisions

| Decision | Rationale | Alternatives considered |
|---|---|---|
| Build offline-first with only the standard library where possible | No install friction, no API keys, works anywhere. | Add third-party dependencies later only if a real gap appears. |
| Store all project state in local JSON + Markdown files | State is inspectable, versionable and survives any crash. | SQLite database (heavier, harder to inspect by hand). |
| Follow test-driven development: failing test first, then minimal code | Catches regressions early and proves each task is really done. | Write tests after the code (risks untested paths). |
| Keep tasks bite-sized (roughly 15–60 minutes each) | Small tasks are reviewable and easy to resume after a break. | Large tasks spanning a whole feature (hard to review). |

## Risks

| Risk | Mitigation |
|---|---|
| Users forget to open the terminal | Name it in the plan, add a test or a checklist item for it. |

## Testing Strategy

pytest passes; sample habit log runs end to end

## Sign-off

- [ ] Design reviewed and approved — plan may now be written.
