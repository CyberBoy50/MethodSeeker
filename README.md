# MethodSeeker

A dev-methodology skill-pack runner CLI — brainstorm, design, plan, execute, review — as a guided, deterministic workflow on a local project.

**Offline. No LLM. No API keys. Python standard library only.**

MethodSeeker turns a vague idea into a finished project without jumping straight to code: it asks what you actually want, writes it down as a brief, turns the brief into a design doc, breaks the design into bite-sized tasks, tracks each task to done, and gates finishing behind a security / tests / docs checklist.

## Credit — original inspiration

MethodSeeker is inspired by the *concept* of **[superpowers](https://github.com/obra/superpowers)** by **Jesse Vincent (obra)** — a complete software-development methodology for coding agents, built as composable skills: brainstorming before any code, design docs, writing plans as bite-sized tasks, subagent-driven execution, test-driven development, and code review before finishing.

Superpowers is licensed under the **MIT License** (Copyright © 2025 Jesse Vincent), verified live from its repo on 2026-11-28. MethodSeeker is an independent, original implementation of that *workflow idea* as a standalone offline Python CLI: **no skill text, prompts, or code were copied from the original** — all templates, questions and checklists here were written fresh for this tool. If you use an AI coding agent, install superpowers for it; if you want the same methodology as a plain CLI that works with no agent at all, use MethodSeeker.

## Install

Requires Python 3.9+ and nothing else.

```bash
git clone https://github.com/CyberBoy50/MethodSeeker.git
cd MethodSeeker
pip install -e .
# or run without installing:
python3 -m methodseeker --help
```

## The workflow

```
idea ──► brainstorm ──► design ──► plan ──► execute ──► review ──► finish
         (brief)       (design)   (tasks)   (todo→done)  (checklist)
```

| Step | Command | Produces |
|---|---|---|
| 1. Brainstorm | `methodseeker brainstorm` | `BRIEF.md` — questions + your answers, saved |
| 2. Design | `methodseeker design` | `DESIGN.md` — goals, non-goals, architecture, risks, decisions |
| 3. Plan | `methodseeker plan` | `PLAN.md` — 8 bite-sized tasks with dependencies + estimates |
| 4. Execute | `methodseeker execute start/done T-01` | `PROGRESS.md` — status + progress report |
| 5. Review | `methodseeker review check SEC-01 --result pass` | `REVIEW.md` — 12-item checklist verdict |
| Finish | `methodseeker finish` | Only when all tasks are done **and** review is PASS |

All state lives in the project itself: `.methodseeker/state.json` plus the Markdown docs above — plain files you can read, diff and version-control.

## Usage

```bash
# 1. Start a project
cd my-project
methodseeker init --name "Habit CLI"

# 2. Brainstorm — interactive question flow (8 questions)
methodseeker brainstorm
# ...or non-interactive, from a JSON file or --answer flags:
methodseeker brainstorm --answers answers.json
methodseeker brainstorm --non-interactive \
  --answer idea="A CLI that tracks daily habits" \
  --answer users="Solo developers" \
  --answer problem="Habit apps are slow and full of ads" \
  --answer success="Log a habit in under 10 seconds"

# 3. Design doc from the brief
methodseeker design

# 4. Bite-sized plan (330 min total across 8 tasks by default)
methodseeker plan
methodseeker plan list
methodseeker plan add --title "Polish the help text" --estimate 15 --depends-on T-08

# 5. Execute — tasks move todo -> doing -> done, in dependency order
methodseeker execute list
methodseeker execute start T-01
methodseeker execute done T-01 --note "scaffolding verified"
methodseeker execute report     # also writes PROGRESS.md

# 6. Review — 12 checks: Security (4), Tests (3), Docs (2), Quality (3)
methodseeker review                          # show the checklist
methodseeker review check SEC-01 --result pass --note "no secrets found"
methodseeker review check TEST-01 --result pass
methodseeker review report                   # verdict; exit 2 unless PASS

# 7. Finish — blocked until every task is done AND review is PASS
methodseeker finish

# Any time:
methodseeker status
```

Use `-p / --project <dir>` to run any command against a different project directory, e.g. `methodseeker -p ./my-project status`.

### Brainstorm questions

1. What are you building, in one or two sentences?
2. Who is it for?
3. What problem does it solve? What happens today without it?
4. What does success look like? How will you know it worked?
5. What must it explicitly NOT do? (scope limits)
6. What tech, platform or other constraints apply?
7. What are the biggest risks or unknowns?
8. How will you test it? What is the acceptance check?

Questions 1–4 are required; the rest may be left blank (sensible defaults are used in the design).

### Plan tasks

The generated plan is always the same deterministic shape, customised with your project summary:

| ID | Task | Depends on | Estimate |
|---|---|---|---|
| T-01 | Project scaffolding | — | 30 min |
| T-02 | Core data model and state handling | T-01 | 45 min |
| T-03 | Main feature implementation | T-02 | 60 min |
| T-04 | CLI commands and user-facing output | T-03 | 45 min |
| T-05 | Error handling and input validation | T-04 | 30 min |
| T-06 | Test suite (unit + end-to-end) | T-04 | 60 min |
| T-07 | Documentation and examples | T-05, T-06 | 30 min |
| T-08 | Review pass and release check | T-07 | 30 min |

Starting a task whose dependencies are not done is refused, and a task cannot jump from `todo` straight to `done` — the order is enforced, not suggested.

### Review checklist

| ID | Category | Check |
|---|---|---|
| SEC-01 | Security | No secrets, tokens or passwords in code, docs or state files |
| SEC-02 | Security | All user input is validated; errors are clear and never leak internals |
| SEC-03 | Security | Dependencies are known and pinned; no untrusted code is executed |
| SEC-04 | Security | File and network access is limited to what the feature needs |
| TEST-01 | Tests | Full test suite passes |
| TEST-02 | Tests | Happy path and edge cases are covered |
| TEST-03 | Tests | No test is skipped or commented out without a recorded reason |
| DOC-01 | Docs | README covers install, usage and at least one worked example |
| DOC-02 | Docs | Brief, design and plan docs exist and match what was built |
| QUAL-01 | Quality | No leftover TODO/FIXME, debug prints or dead code |
| QUAL-02 | Quality | Code follows the design decisions |
| QUAL-03 | Quality | Sample project / fixture runs end to end |

Verdict is **PASS only when all 12 items are marked pass**. Any fail, skip or unmarked item blocks `finish`.

## Example — sample project

`fixtures/sample-todo-cli/` is a real MethodSeeker project (a habit-tracker CLI idea) run through the tool: brief, design and plan generated, T-01 done, T-02 in progress, 2/12 review checks passed. Inspect it, or re-run it yourself:

```bash
methodseeker -p fixtures/sample-todo-cli status
methodseeker -p fixtures/sample-todo-cli execute report
cat fixtures/sample-todo-cli/DESIGN.md
```

## Project layout

```
methodseeker/
  methodseeker/
    __init__.py    # version
    __main__.py    # `python -m methodseeker`
    cli.py         # argparse CLI, file I/O, exit codes
    core.py        # pure logic: brainstorm/design/plan/execute/review
    store.py       # local JSON + Markdown state in the project dir
  tests/
    test_methodseeker.py   # 75 tests, stdlib unittest only
  fixtures/
    sample-todo-cli/       # worked example project (brief → plan → in progress)
  pyproject.toml
  README.md
  LICENSE            # MIT
```

## Tests

```bash
python3 -m unittest discover -s tests -v
# 75 tests, all passing (stdlib unittest — no extra dependencies)
```

Tests cover the brainstorm validator and brief rendering, design generation, plan validation (unknown deps, duplicates, cycles, bad estimates), task transitions and dependency blocking, progress maths, the review gate, state save/load, and full end-to-end CLI runs in temp directories (init → brainstorm → design → plan → execute → review → finish).

## Exit codes

| Code | Meaning |
|---|---|
| 0 | OK |
| 1 | Usage / state error (e.g. design before brainstorm, unknown task, blocked task) |
| 2 | Review gate failed, or `finish` blocked (tasks unfinished or review not PASS) |
| 130 | Brainstorm cancelled with Ctrl-C (nothing saved) |

## Philosophy

Borrowed from the methodology that inspired this tool:

- **Ask before building.** A written brief you can correct beats code you have to rewrite.
- **Bite-sized tasks.** If a task takes more than an hour, it is two tasks.
- **Evidence over claims.** A task is done when its test passes, and a project is finished when the checklist says so — not before.
- **Simplicity as a goal.** Stdlib only, local files only, no accounts, no network.

## License

MIT — see [LICENSE](LICENSE). Copyright © 2026 Jahanzaib Yousaf (CyberBoy50).
