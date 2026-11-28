"""Pure, deterministic core of MethodSeeker.

No file I/O and no user input here — only data in, data out — so every
function is trivially unit-testable. The CLI layer (cli.py) owns files,
prompts and exit codes.
"""

from __future__ import annotations

import re
from datetime import date

# ---------------------------------------------------------------------------
# Brainstorm
# ---------------------------------------------------------------------------

BRAINSTORM_QUESTIONS = [
    {
        "key": "idea",
        "question": "What are you building, in one or two sentences?",
        "hint": "e.g. A CLI that tracks habits from the terminal",
        "required": True,
    },
    {
        "key": "users",
        "question": "Who is it for?",
        "hint": "e.g. Solo developers who want a fast daily check-in",
        "required": True,
    },
    {
        "key": "problem",
        "question": "What problem does it solve? What happens today without it?",
        "hint": "Name the pain, not the feature",
        "required": True,
    },
    {
        "key": "success",
        "question": "What does success look like? How will you know it worked?",
        "hint": "A concrete, checkable outcome",
        "required": True,
    },
    {
        "key": "non_goals",
        "question": "What must it explicitly NOT do? (scope limits)",
        "hint": "e.g. No cloud sync, no mobile app, no accounts",
        "required": False,
    },
    {
        "key": "constraints",
        "question": "What tech, platform or other constraints apply?",
        "hint": "e.g. Python stdlib only, offline, runs on Windows + Linux",
        "required": False,
    },
    {
        "key": "risks",
        "question": "What are the biggest risks or unknowns?",
        "hint": "e.g. Unclear file format, performance on large inputs",
        "required": False,
    },
    {
        "key": "testing",
        "question": "How will you test it? What is the acceptance check?",
        "hint": "e.g. `pytest` passes; a sample project runs end to end",
        "required": False,
    },
]

QUESTION_KEYS = [q["key"] for q in BRAINSTORM_QUESTIONS]
REQUIRED_KEYS = [q["key"] for q in BRAINSTORM_QUESTIONS if q["required"]]


def validate_answers(answers):
    """Return a list of error strings for missing/blank required answers."""
    errors = []
    if not isinstance(answers, dict):
        return ["answers must be a mapping of question key -> answer"]
    for key in REQUIRED_KEYS:
        value = answers.get(key)
        if value is None or not str(value).strip():
            errors.append(f"missing required answer: {key}")
    for key in answers:
        if key not in QUESTION_KEYS:
            errors.append(f"unknown question key: {key}")
    return errors


def build_brief(project_name, answers):
    """Build a brief dict from validated answers. Raises ValueError if invalid."""
    errors = validate_answers(answers)
    if errors:
        raise ValueError("; ".join(errors))
    cleaned = {k: str(answers.get(k, "")).strip() for k in QUESTION_KEYS}
    summary = cleaned["idea"]
    return {
        "project": project_name.strip(),
        "date": date.today().isoformat(),
        "answers": cleaned,
        "summary": summary,
    }


def render_brief_markdown(brief):
    """Render a brief dict as Markdown."""
    labels = {q["key"]: q["question"] for q in BRAINSTORM_QUESTIONS}
    lines = [
        f"# Brief: {brief['project']}",
        "",
        f"_Created: {brief.get('date', '')} — MethodSeeker brainstorm_",
        "",
        "## Summary",
        "",
        brief.get("summary", ""),
        "",
        "## Questions & Answers",
        "",
    ]
    for key in QUESTION_KEYS:
        answer = brief["answers"].get(key, "")
        lines.append(f"### {labels[key]}")
        lines.append("")
        lines.append(answer if answer else "_(not answered)_")
        lines.append("")
    lines.append("## Sign-off")
    lines.append("")
    lines.append("- [ ] Brief reviewed and approved — no code before this is signed off.")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Design
# ---------------------------------------------------------------------------

DEFAULT_COMPONENTS = ["CLI entrypoint", "Core logic", "Local storage", "Tests"]


def _split_list(text):
    """Split a free-text answer into a short bullet list."""
    if not text:
        return []
    parts = re.split(r"[;\n]+", text)
    out = []
    for part in parts:
        part = part.strip().lstrip("-•* ").strip()
        if part:
            out.append(part)
    return out


def generate_design(brief):
    """Generate a design dict from a brief. Deterministic, no LLM."""
    if not brief or not brief.get("answers"):
        raise ValueError("a brief is required before generating a design")
    a = brief["answers"]
    project = brief["project"]
    non_goals = _split_list(a.get("non_goals", "")) or [
        "No network access or hosted service",
        "No user accounts or cloud sync",
    ]
    risks = _split_list(a.get("risks", "")) or [
        "Scope creep — new features requested mid-build",
        "Untested edge cases in input handling",
    ]
    constraints = _split_list(a.get("constraints", "")) or ["Offline, local-first"]
    goals = [
        f"Solve this problem: {a.get('problem', '')}".strip(),
        f"Deliver this outcome: {a.get('success', '')}".strip(),
        "Ship a tested, documented, working tool — not a demo.",
    ]
    decisions = [
        {
            "decision": "Build offline-first with only the standard library where possible",
            "rationale": "No install friction, no API keys, works anywhere.",
            "alternatives": "Add third-party dependencies later only if a real gap appears.",
        },
        {
            "decision": "Store all project state in local JSON + Markdown files",
            "rationale": "State is inspectable, versionable and survives any crash.",
            "alternatives": "SQLite database (heavier, harder to inspect by hand).",
        },
        {
            "decision": "Follow test-driven development: failing test first, then minimal code",
            "rationale": "Catches regressions early and proves each task is really done.",
            "alternatives": "Write tests after the code (risks untested paths).",
        },
        {
            "decision": "Keep tasks bite-sized (roughly 15–60 minutes each)",
            "rationale": "Small tasks are reviewable and easy to resume after a break.",
            "alternatives": "Large tasks spanning a whole feature (hard to review).",
        },
    ]
    return {
        "project": project,
        "date": date.today().isoformat(),
        "goals": goals,
        "non_goals": non_goals,
        "users": a.get("users", ""),
        "problem": a.get("problem", ""),
        "success": a.get("success", ""),
        "constraints": constraints,
        "architecture": {
            "components": list(DEFAULT_COMPONENTS),
            "data_flow": (
                "User runs a CLI command -> core logic validates input -> "
                "local JSON/Markdown state is read or updated -> "
                "a human-readable report or file is produced."
            ),
            "files": [
                "CLI entrypoint (argument parsing, exit codes)",
                "Core module (pure logic, no I/O, unit-testable)",
                "State file (JSON) + generated Markdown docs",
                "Test suite (unit + end-to-end CLI tests)",
            ],
        },
        "decisions": decisions,
        "risks": [
            {"risk": r, "mitigation": "Name it in the plan, add a test or a checklist item for it."}
            for r in risks
        ],
        "testing": a.get("testing", "") or "Automated test suite passes; a sample project runs end to end.",
    }


def render_design_markdown(design):
    """Render a design dict as Markdown."""
    lines = [
        f"# Design: {design['project']}",
        "",
        f"_Created: {design.get('date', '')} — MethodSeeker design_",
        "",
        "## Goals",
        "",
    ]
    for g in design["goals"]:
        lines.append(f"- {g}")
    lines += ["", "## Non-Goals", ""]
    for g in design["non_goals"]:
        lines.append(f"- {g}")
    lines += [
        "",
        "## Users",
        "",
        design["users"] or "_(not specified)_",
        "",
        "## Problem",
        "",
        design["problem"] or "_(not specified)_",
        "",
        "## Success Criteria",
        "",
        design["success"] or "_(not specified)_",
        "",
        "## Constraints",
        "",
    ]
    for c in design["constraints"]:
        lines.append(f"- {c}")
    lines += ["", "## Architecture", "", "### Components", ""]
    for c in design["architecture"]["components"]:
        lines.append(f"- {c}")
    lines += ["", "### Data Flow", "", design["architecture"]["data_flow"], "", "### Files", ""]
    for f in design["architecture"]["files"]:
        lines.append(f"- {f}")
    lines += ["", "## Decisions", ""]
    lines.append("| Decision | Rationale | Alternatives considered |")
    lines.append("|---|---|---|")
    for d in design["decisions"]:
        lines.append(f"| {d['decision']} | {d['rationale']} | {d['alternatives']} |")
    lines += ["", "## Risks", ""]
    lines.append("| Risk | Mitigation |")
    lines.append("|---|---|")
    for r in design["risks"]:
        lines.append(f"| {r['risk']} | {r['mitigation']} |")
    lines += ["", "## Testing Strategy", "", design["testing"], "", "## Sign-off", "",
              "- [ ] Design reviewed and approved — plan may now be written.", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

TASK_STATUSES = ("todo", "doing", "done")

# Deterministic bite-sized task templates. Placeholders are filled from
# the design/brief; nothing here depends on an LLM or the network.
TASK_TEMPLATES = [
    {
        "title": "Project scaffolding",
        "description": "Create the project layout, entrypoint and state file; verify the CLI prints help and exits 0.",
        "estimate_minutes": 30,
        "depends_on": [],
    },
    {
        "title": "Core data model and state handling",
        "description": "Implement the data model and JSON load/save with validation; add unit tests for valid and invalid state.",
        "estimate_minutes": 45,
        "depends_on": ["T-01"],
    },
    {
        "title": "Main feature implementation",
        "description": "Implement the core feature from the design doc, following the architecture and decisions recorded there.",
        "estimate_minutes": 60,
        "depends_on": ["T-02"],
    },
    {
        "title": "CLI commands and user-facing output",
        "description": "Wire the core feature into CLI commands with clear output and non-zero exit codes on errors.",
        "estimate_minutes": 45,
        "depends_on": ["T-03"],
    },
    {
        "title": "Error handling and input validation",
        "description": "Reject bad input with a clear message; never crash with a bare traceback on user error.",
        "estimate_minutes": 30,
        "depends_on": ["T-04"],
    },
    {
        "title": "Test suite (unit + end-to-end)",
        "description": "Add unit tests for the core and an end-to-end test that runs the CLI on a sample project.",
        "estimate_minutes": 60,
        "depends_on": ["T-04"],
    },
    {
        "title": "Documentation and examples",
        "description": "Write README usage + examples and ship a sample project fixture a new user can run.",
        "estimate_minutes": 30,
        "depends_on": ["T-05", "T-06"],
    },
    {
        "title": "Review pass and release check",
        "description": "Run the review checklist (security, tests, docs); fix every blocker before marking the project done.",
        "estimate_minutes": 30,
        "depends_on": ["T-07"],
    },
]


def generate_plan(design, brief=None):
    """Generate the bite-sized task list from a design. Returns task dicts."""
    if not design:
        raise ValueError("a design is required before generating a plan")
    tasks = []
    for i, tpl in enumerate(TASK_TEMPLATES, start=1):
        task_id = f"T-{i:02d}"
        description = tpl["description"]
        if brief and brief.get("summary"):
            description = f"{description} Project: {brief['summary']}"
        tasks.append(
            {
                "id": task_id,
                "title": tpl["title"],
                "description": description,
                "files": [],
                "depends_on": list(tpl["depends_on"]),
                "estimate_minutes": tpl["estimate_minutes"],
                "status": "todo",
                "notes": "",
            }
        )
    return tasks


def total_estimate_minutes(tasks):
    return sum(int(t.get("estimate_minutes", 0)) for t in tasks)


def validate_plan(tasks):
    """Return a list of errors: duplicate ids, unknown deps, cycles, bad values."""
    errors = []
    if not tasks:
        return ["plan is empty"]
    ids = [t.get("id") for t in tasks]
    if len(ids) != len(set(ids)):
        errors.append("duplicate task ids")
    id_set = set(ids)
    for t in tasks:
        if t.get("status") not in TASK_STATUSES:
            errors.append(f"{t.get('id')}: invalid status {t.get('status')!r}")
        try:
            est = int(t.get("estimate_minutes", 0))
            if est <= 0:
                errors.append(f"{t.get('id')}: estimate must be positive")
        except (TypeError, ValueError):
            errors.append(f"{t.get('id')}: estimate must be a number")
        for dep in t.get("depends_on", []):
            if dep not in id_set:
                errors.append(f"{t.get('id')}: unknown dependency {dep}")
            if dep == t.get("id"):
                errors.append(f"{t.get('id')}: depends on itself")
    # Cycle detection (DFS).
    graph = {t.get("id"): list(t.get("depends_on", [])) for t in tasks}
    visiting, visited = set(), set()

    def visit(node, path):
        if node in visited:
            return None
        if node in visiting:
            return path + [node]
        visiting.add(node)
        for dep in graph.get(node, []):
            cycle = visit(dep, path + [node])
            if cycle:
                return cycle
        visiting.discard(node)
        visited.add(node)
        return None

    for node in graph:
        cycle = visit(node, [])
        if cycle:
            errors.append("dependency cycle: " + " -> ".join(cycle))
            break
    return errors


def render_plan_markdown(project, tasks):
    lines = [
        f"# Plan: {project}",
        "",
        "_MethodSeeker plan — bite-sized tasks, each with dependencies and an estimate._",
        "",
        f"Total estimated effort: **{total_estimate_minutes(tasks)} minutes** "
        f"across {len(tasks)} tasks.",
        "",
        "| ID | Task | Depends on | Estimate | Status |",
        "|---|---|---|---|---|",
    ]
    for t in tasks:
        deps = ", ".join(t["depends_on"]) if t["depends_on"] else "—"
        lines.append(
            f"| {t['id']} | {t['title']} | {deps} | {t['estimate_minutes']} min | {t['status']} |"
        )
    lines.append("")
    for t in tasks:
        lines.append(f"## {t['id']} — {t['title']}")
        lines.append("")
        lines.append(t["description"])
        lines.append("")
        if t.get("files"):
            lines.append("Files: " + ", ".join(t["files"]))
            lines.append("")
        lines.append(f"Estimate: {t['estimate_minutes']} min | Status: {t['status']}")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Execute
# ---------------------------------------------------------------------------

def find_task(tasks, task_id):
    for t in tasks:
        if t.get("id") == task_id:
            return t
    return None


def is_blocked(task, tasks):
    """A task is blocked while any dependency is not done."""
    by_id = {t["id"]: t for t in tasks}
    return any(
        by_id.get(dep, {}).get("status") != "done" for dep in task.get("depends_on", [])
    )


def blocking_deps(task, tasks):
    by_id = {t["id"]: t for t in tasks}
    return [d for d in task.get("depends_on", []) if by_id.get(d, {}).get("status") != "done"]


def set_task_status(tasks, task_id, new_status, note=""):
    """Move a task to a new status. Enforces todo -> doing -> done.

    Returns the updated task. Raises ValueError on unknown id, bad status,
    illegal transition, or starting a task whose dependencies are not done.
    """
    if new_status not in TASK_STATUSES:
        raise ValueError(f"invalid status: {new_status!r}")
    task = find_task(tasks, task_id)
    if task is None:
        raise ValueError(f"unknown task: {task_id}")
    current = task["status"]
    allowed = {"todo": {"doing"}, "doing": {"done", "todo"}, "done": set()}
    if new_status == current:
        raise ValueError(f"task {task_id} is already {current}")
    if new_status not in allowed.get(current, set()):
        raise ValueError(f"cannot move task {task_id} from {current} to {new_status}")
    if new_status == "doing" and is_blocked(task, tasks):
        missing = ", ".join(blocking_deps(task, tasks))
        raise ValueError(f"task {task_id} is blocked by unfinished dependencies: {missing}")
    task["status"] = new_status
    if note:
        task["notes"] = note
    return task


def task_progress(tasks):
    total = len(tasks)
    done = sum(1 for t in tasks if t["status"] == "done")
    doing = sum(1 for t in tasks if t["status"] == "doing")
    todo = total - done - doing
    percent = round(100 * done / total) if total else 0
    return {"total": total, "done": done, "doing": doing, "todo": todo, "percent": percent}


def next_tasks(tasks):
    """Todo tasks whose dependencies are all done, in plan order."""
    return [t for t in tasks if t["status"] == "todo" and not is_blocked(t, tasks)]


def render_progress_report(project, tasks):
    p = task_progress(tasks)
    lines = [
        f"# Progress Report: {project}",
        "",
        f"**{p['done']}/{p['total']} tasks done ({p['percent']}%)** — "
        f"{p['doing']} in progress, {p['todo']} to do.",
        f"Total estimated effort: {total_estimate_minutes(tasks)} minutes.",
        "",
        "## Tasks",
        "",
        "| ID | Task | Status | Depends on | Estimate |",
        "|---|---|---|---|---|",
    ]
    for t in tasks:
        deps = ", ".join(t["depends_on"]) if t["depends_on"] else "—"
        lines.append(
            f"| {t['id']} | {t['title']} | {t['status']} | {deps} | {t['estimate_minutes']} min |"
        )
    nxt = next_tasks(tasks)
    lines += ["", "## Next up", ""]
    if nxt:
        for t in nxt:
            lines.append(f"- {t['id']} — {t['title']} ({t['estimate_minutes']} min)")
    else:
        lines.append("- Nothing available — all remaining tasks are blocked or done." if p["todo"] else "- All tasks done.")
    lines += ["", "## Blocked", ""]
    blocked = [t for t in tasks if t["status"] != "done" and is_blocked(t, tasks)]
    if blocked:
        for t in blocked:
            lines.append(f"- {t['id']} — {t['title']} (waiting on {', '.join(blocking_deps(t, tasks))})")
    else:
        lines.append("- No tasks blocked.")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------

REVIEW_CHECKLIST = [
    {"id": "SEC-01", "category": "Security", "item": "No secrets, tokens or passwords in code, docs or state files", "guidance": "Search for API keys, passwords and private keys before release."},
    {"id": "SEC-02", "category": "Security", "item": "All user input is validated; errors are clear and never leak internals", "guidance": "Bad input should give a helpful message, not a traceback."},
    {"id": "SEC-03", "category": "Security", "item": "Dependencies are known and pinned; no untrusted code is executed", "guidance": "Prefer stdlib; record any third-party dependency and why it is needed."},
    {"id": "SEC-04", "category": "Security", "item": "File and network access is limited to what the feature needs", "guidance": "No writes outside the project directory without an explicit reason."},
    {"id": "TEST-01", "category": "Tests", "item": "Full test suite passes", "guidance": "Run the suite from a clean checkout and confirm 0 failures."},
    {"id": "TEST-02", "category": "Tests", "item": "Happy path and edge cases are covered", "guidance": "At least one test per task, plus invalid-input tests."},
    {"id": "TEST-03", "category": "Tests", "item": "No test is skipped, xfail-ed or commented out without a recorded reason", "guidance": "A skipped test is an untested claim."},
    {"id": "DOC-01", "category": "Docs", "item": "README covers install, usage and at least one worked example", "guidance": "A new user should succeed by following the README alone."},
    {"id": "DOC-02", "category": "Docs", "item": "Brief, design and plan docs exist and match what was built", "guidance": "If the build diverged from the design, update the design."},
    {"id": "QUAL-01", "category": "Quality", "item": "No leftover TODO/FIXME, debug prints or dead code", "guidance": "Search the tree before finishing."},
    {"id": "QUAL-02", "category": "Quality", "item": "Code follows the design decisions (architecture, file layout, naming)", "guidance": "Deviations need a recorded decision, not silence."},
    {"id": "QUAL-03", "category": "Quality", "item": "Sample project / fixture runs end to end", "guidance": "Run the fixture exactly as a new user would."},
]

REVIEW_IDS = [c["id"] for c in REVIEW_CHECKLIST]
REVIEW_RESULTS = ("pass", "fail", "skip")


def evaluate_review(results):
    """Evaluate review results ({checklist id: 'pass'|'fail'|'skip'}).

    Verdict is PASS only when every checklist item is marked pass.
    Anything unmarked, failed or skipped blocks finishing.
    """
    passed, failed, skipped, unmarked = [], [], [], []
    for item in REVIEW_CHECKLIST:
        value = results.get(item["id"])
        if value == "pass":
            passed.append(item["id"])
        elif value == "fail":
            failed.append(item["id"])
        elif value == "skip":
            skipped.append(item["id"])
        else:
            unmarked.append(item["id"])
    blockers = failed + skipped + unmarked
    return {
        "total": len(REVIEW_CHECKLIST),
        "passed": len(passed),
        "failed": len(failed),
        "skipped": len(skipped),
        "unmarked": len(unmarked),
        "blockers": blockers,
        "verdict": "PASS" if not blockers else "FAIL",
    }


def render_review_markdown(project, results, notes=None):
    notes = notes or {}
    ev = evaluate_review(results)
    lines = [
        f"# Review: {project}",
        "",
        f"**Verdict: {ev['verdict']}** — {ev['passed']}/{ev['total']} checks passed, "
        f"{ev['failed']} failed, {ev['skipped']} skipped, {ev['unmarked']} unmarked.",
        "",
        "| ID | Category | Check | Result | Note |",
        "|---|---|---|---|---|",
    ]
    for item in REVIEW_CHECKLIST:
        result = results.get(item["id"], "unmarked")
        note = notes.get(item["id"], "")
        lines.append(f"| {item['id']} | {item['category']} | {item['item']} | {result} | {note} |")
    if ev["blockers"]:
        lines += ["", "## Blockers", ""]
        for b in ev["blockers"]:
            item = next(c for c in REVIEW_CHECKLIST if c["id"] == b)
            lines.append(f"- {b} ({item['category']}): {item['item']} — {results.get(b, 'unmarked')}")
    else:
        lines += ["", "All checks passed. The project may be marked done.", ""]
    lines.append("")
    return "\n".join(lines)
