"""Local state storage for MethodSeeker.

All state lives inside the project directory, in plain files a human can
read and version-control:

    <project>/.methodseeker/state.json   — brief, design, tasks, review
    <project>/BRIEF.md                   — brainstorm output
    <project>/DESIGN.md                  — design doc
    <project>/PLAN.md                    — task plan
    <project>/PROGRESS.md                — progress report
    <project>/REVIEW.md                  — review checklist report
"""

from __future__ import annotations

import json
import os

STATE_DIRNAME = ".methodseeker"
STATE_FILENAME = "state.json"


def state_dir(project_dir):
    return os.path.join(project_dir, STATE_DIRNAME)


def state_path(project_dir):
    return os.path.join(state_dir(project_dir), STATE_FILENAME)


def new_state(project_name):
    return {
        "version": 1,
        "project": project_name,
        "brief": None,
        "design": None,
        "tasks": [],
        "review": {},       # checklist id -> "pass" | "fail" | "skip"
        "review_notes": {},  # checklist id -> note text
        "finished": False,
    }


def load_state(project_dir):
    """Load state.json. Raises FileNotFoundError if the project is not initialised."""
    path = state_path(project_dir)
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"no MethodSeeker project at {os.path.abspath(project_dir)} — "
            "run `methodseeker init` first"
        )
    with open(path, "r", encoding="utf-8") as fh:
        state = json.load(fh)
    # Backfill keys so older state files keep working.
    base = new_state(state.get("project", ""))
    base.update(state)
    return base


def save_state(project_dir, state):
    os.makedirs(state_dir(project_dir), exist_ok=True)
    path = state_path(project_dir)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    return path


def write_doc(project_dir, filename, content):
    path = os.path.join(project_dir, filename)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


def require_brief(state):
    if not state.get("brief"):
        raise ValueError("no brief yet — run `methodseeker brainstorm` first")
    return state["brief"]


def require_design(state):
    if not state.get("design"):
        raise ValueError("no design yet — run `methodseeker design` first")
    return state["design"]


def require_tasks(state):
    if not state.get("tasks"):
        raise ValueError("no plan yet — run `methodseeker plan` first")
    return state["tasks"]
