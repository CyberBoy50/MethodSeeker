"""Command-line interface for MethodSeeker.

Usage (run inside a project directory, or pass -p/--project):

    methodseeker init --name "Todo CLI"
    methodseeker brainstorm [--idea "..."] [--answers answers.json]
    methodseeker design
    methodseeker plan [list | add ...]
    methodseeker execute list | start T-01 | done T-01 | report
    methodseeker review [check ID --result pass|fail|skip] | report
    methodseeker status

Exit codes: 0 ok, 1 usage/state error, 2 review gate failed / not finished.
All state is local JSON + Markdown; no network, no LLM, no API keys.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from . import core
from . import store


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fail(message, code=1):
    print(f"methodseeker: error: {message}", file=sys.stderr)
    return code


def _load(project_dir):
    try:
        return store.load_state(project_dir)
    except FileNotFoundError as exc:
        print(f"methodseeker: error: {exc}", file=sys.stderr)
        raise SystemExit(1)


def _read_answers_file(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("answers file must contain a JSON object of key -> answer")
    return data


def _prompt_brainstorm(existing=None):
    """Interactive question flow. Returns an answers dict."""
    existing = existing or {}
    answers = {}
    print("MethodSeeker brainstorm — answer each question (Enter keeps it blank).")
    print("Type Ctrl-C to stop; nothing is saved until all questions are answered.\n")
    for q in core.BRAINSTORM_QUESTIONS:
        default = existing.get(q["key"], "")
        prompt = f"{q['question']}\n  ({q['hint']})"
        if default:
            prompt += f"\n  [current: {default}]"
        print(prompt)
        try:
            value = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBrainstorm cancelled — nothing saved.")
            raise SystemExit(130)
        answers[q["key"]] = value or default
        print()
    return answers


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

def cmd_init(args):
    project_dir = args.project
    name = args.name or os.path.basename(os.path.abspath(project_dir)) or "My Project"
    if os.path.exists(store.state_path(project_dir)) and not args.force:
        return _fail(f"project already initialised at {project_dir} (use --force to re-init)")
    state = store.new_state(name)
    store.save_state(project_dir, state)
    print(f"Initialised MethodSeeker project '{name}' in {os.path.abspath(project_dir)}")
    print("Next: methodseeker brainstorm")
    return 0


def cmd_brainstorm(args):
    state = _load(args.project)
    answers = {}
    if args.answers:
        try:
            answers = _read_answers_file(args.answers)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return _fail(f"cannot read answers file: {exc}")
    if args.answer:
        for pair in args.answer:
            if "=" not in pair:
                return _fail(f"--answer expects key=value, got: {pair!r}")
            key, value = pair.split("=", 1)
            answers[key.strip()] = value.strip()
    if args.idea and "idea" not in answers:
        answers["idea"] = args.idea
    if not answers:
        answers = _prompt_brainstorm(state.get("brief", {}).get("answers") if state.get("brief") else None)
    # Fill any gaps interactively only when a terminal is present and the
    # user did not ask for non-interactive mode.
    missing = [k for k in core.REQUIRED_KEYS if not str(answers.get(k, "")).strip()]
    if missing and not args.non_interactive:
        if sys.stdin.isatty():
            print(f"Still missing: {', '.join(missing)} — please answer them now.\n")
            extra = _prompt_brainstorm(answers)
            answers.update({k: v for k, v in extra.items() if v})
        else:
            return _fail("missing required answers: " + ", ".join(missing) +
                         " (pass --answers, --answer key=value, or run interactively)")
    try:
        brief = core.build_brief(state["project"], answers)
    except ValueError as exc:
        return _fail(str(exc))
    state["brief"] = brief
    state["finished"] = False
    store.save_state(args.project, state)
    store.write_doc(args.project, "BRIEF.md", core.render_brief_markdown(brief))
    print(f"Brief saved: {state['project']}")
    print(f"  Summary: {brief['summary']}")
    print("  Wrote BRIEF.md and .methodseeker/state.json")
    print("Next: methodseeker design")
    return 0


def cmd_design(args):
    state = _load(args.project)
    try:
        brief = store.require_brief(state)
    except ValueError as exc:
        return _fail(str(exc))
    design = core.generate_design(brief)
    state["design"] = design
    state["finished"] = False
    store.save_state(args.project, state)
    store.write_doc(args.project, "DESIGN.md", core.render_design_markdown(design))
    print(f"Design generated for '{state['project']}'")
    print(f"  Goals: {len(design['goals'])} | Non-goals: {len(design['non_goals'])} | "
          f"Decisions: {len(design['decisions'])} | Risks: {len(design['risks'])}")
    print("  Wrote DESIGN.md and .methodseeker/state.json")
    print("Next: methodseeker plan")
    return 0


def cmd_plan(args):
    state = _load(args.project)
    if args.plan_cmd == "list":
        try:
            tasks = store.require_tasks(state)
        except ValueError as exc:
            return _fail(str(exc))
        for t in tasks:
            deps = ", ".join(t["depends_on"]) if t["depends_on"] else "—"
            print(f"{t['id']}  [{t['status']:5}]  {t['title']}  ({t['estimate_minutes']} min, depends on {deps})")
        print(f"Total: {core.total_estimate_minutes(tasks)} min across {len(tasks)} tasks.")
        return 0
    if args.plan_cmd == "add":
        try:
            tasks = store.require_tasks(state)
        except ValueError as exc:
            return _fail(str(exc))
        existing = {t["id"] for t in tasks}
        new_id = f"T-{len(tasks) + 1:02d}"
        while new_id in existing:
            new_id = f"T-{int(new_id[2:]) + 1:02d}"
        depends = args.depends_on or []
        task = {
            "id": new_id,
            "title": args.title,
            "description": args.description or args.title,
            "files": [],
            "depends_on": depends,
            "estimate_minutes": args.estimate,
            "status": "todo",
            "notes": "",
        }
        tasks.append(task)
        errors = core.validate_plan(tasks)
        if errors:
            return _fail("; ".join(errors))
        state["tasks"] = tasks
        store.save_state(args.project, state)
        store.write_doc(args.project, "PLAN.md",
                        core.render_plan_markdown(state["project"], tasks))
        print(f"Added {new_id} — {args.title} ({args.estimate} min)")
        return 0
    # Default: generate the plan from the design.
    try:
        design = store.require_design(state)
        brief = store.require_brief(state)
    except ValueError as exc:
        return _fail(str(exc))
    tasks = core.generate_plan(design, brief)
    errors = core.validate_plan(tasks)
    if errors:
        return _fail("; ".join(errors))
    state["tasks"] = tasks
    state["finished"] = False
    store.save_state(args.project, state)
    store.write_doc(args.project, "PLAN.md",
                    core.render_plan_markdown(state["project"], tasks))
    print(f"Plan generated: {len(tasks)} tasks, {core.total_estimate_minutes(tasks)} min total")
    for t in tasks:
        print(f"  {t['id']}  {t['title']} ({t['estimate_minutes']} min)")
    print("  Wrote PLAN.md and .methodseeker/state.json")
    print("Next: methodseeker execute list")
    return 0


def cmd_execute(args):
    state = _load(args.project)
    try:
        tasks = store.require_tasks(state)
    except ValueError as exc:
        return _fail(str(exc))
    if args.exec_cmd == "list":
        for t in tasks:
            blocked = " [BLOCKED]" if core.is_blocked(t, tasks) and t["status"] != "done" else ""
            print(f"{t['id']}  [{t['status']:5}]  {t['title']}{blocked}")
        return 0
    if args.exec_cmd == "report":
        report = core.render_progress_report(state["project"], tasks)
        store.write_doc(args.project, "PROGRESS.md", report)
        print(report)
        return 0
    if args.exec_cmd in ("start", "done"):
        new_status = "doing" if args.exec_cmd == "start" else "done"
        try:
            task = core.set_task_status(tasks, args.task_id, new_status, note=args.note or "")
        except ValueError as exc:
            return _fail(str(exc))
        state["tasks"] = tasks
        store.save_state(args.project, state)
        store.write_doc(args.project, "PROGRESS.md",
                        core.render_progress_report(state["project"], tasks))
        verb = "started" if new_status == "doing" else "marked done"
        print(f"{task['id']} {verb} — {task['title']}")
        nxt = core.next_tasks(tasks)
        if nxt:
            print(f"Next up: {nxt[0]['id']} — {nxt[0]['title']}")
        else:
            p = core.task_progress(tasks)
            if p["todo"] == 0 and p["doing"] == 0:
                print("All tasks done — run `methodseeker review` before finishing.")
        return 0
    return _fail("unknown execute subcommand")


def cmd_review(args):
    state = _load(args.project)
    if args.review_cmd == "check":
        if args.check_id not in core.REVIEW_IDS:
            return _fail(f"unknown checklist item: {args.check_id} "
                         f"(valid ids: {', '.join(core.REVIEW_IDS)})")
        if args.result not in core.REVIEW_RESULTS:
            return _fail(f"--result must be one of: {', '.join(core.REVIEW_RESULTS)}")
        state["review"][args.check_id] = args.result
        if args.note:
            state["review_notes"][args.check_id] = args.note
        store.save_state(args.project, state)
        store.write_doc(args.project, "REVIEW.md",
                        core.render_review_markdown(state["project"], state["review"],
                                                    state["review_notes"]))
        ev = core.evaluate_review(state["review"])
        print(f"{args.check_id}: {args.result}  ({ev['passed']}/{ev['total']} passed)")
        print("  Wrote REVIEW.md")
        return 0
    if args.review_cmd == "report":
        try:
            tasks = store.require_tasks(state)
        except ValueError:
            tasks = []
        ev = core.evaluate_review(state["review"])
        report = core.render_review_markdown(state["project"], state["review"],
                                             state["review_notes"])
        store.write_doc(args.project, "REVIEW.md", report)
        print(report)
        if tasks:
            p = core.task_progress(tasks)
            print(f"Tasks: {p['done']}/{p['total']} done ({p['percent']}%).")
        print(f"Review verdict: {ev['verdict']}")
        return 0 if ev["verdict"] == "PASS" else 2
    # Default: show the checklist with current results.
    print("Review checklist — mark each item with:")
    print("  methodseeker review check <ID> --result pass|fail|skip [--note ...]\n")
    for item in core.REVIEW_CHECKLIST:
        result = state["review"].get(item["id"], "unmarked")
        print(f"{item['id']}  [{result:8}]  ({item['category']}) {item['item']}")
    ev = core.evaluate_review(state["review"])
    print(f"\nVerdict so far: {ev['verdict']} — {ev['passed']}/{ev['total']} passed.")
    if ev["blockers"]:
        print("Blockers: " + ", ".join(ev["blockers"]))
    return 0


def cmd_status(args):
    state = _load(args.project)
    print(f"Project: {state['project']}")
    print(f"Brief:  {'yes' if state.get('brief') else 'no — run brainstorm'}")
    print(f"Design: {'yes' if state.get('design') else 'no — run design'}")
    tasks = state.get("tasks") or []
    if tasks:
        p = core.task_progress(tasks)
        print(f"Plan:   {p['total']} tasks, {p['done']} done, {p['doing']} doing, "
              f"{p['todo']} todo ({p['percent']}%)")
        nxt = core.next_tasks(tasks)
        if nxt:
            print(f"Next:   {nxt[0]['id']} — {nxt[0]['title']}")
    else:
        print("Plan:   no — run plan")
    ev = core.evaluate_review(state.get("review") or {})
    print(f"Review: {ev['passed']}/{ev['total']} checks passed, verdict {ev['verdict']}")
    print(f"Finished: {'yes' if state.get('finished') else 'no'}")
    return 0


def cmd_finish(args):
    state = _load(args.project)
    try:
        tasks = store.require_tasks(state)
    except ValueError as exc:
        return _fail(str(exc))
    p = core.task_progress(tasks)
    ev = core.evaluate_review(state.get("review") or {})
    problems = []
    if p["done"] != p["total"]:
        problems.append(f"{p['total'] - p['done']} task(s) not done")
    if ev["verdict"] != "PASS":
        problems.append(f"review verdict is {ev['verdict']} "
                        f"(blockers: {', '.join(ev['blockers'])})")
    if problems:
        print("methodseeker: error: cannot finish — " + "; ".join(problems), file=sys.stderr)
        return 2
    state["finished"] = True
    store.save_state(args.project, state)
    print(f"Finished: '{state['project']}' — all {p['total']} tasks done, review PASS.")
    return 0


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="methodseeker",
        description="MethodSeeker — run a dev-methodology skill pack "
                    "(brainstorm -> design -> plan -> execute -> review) "
                    "on a local project. Offline, deterministic, no LLM.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-p", "--project", default=".",
                        help="project directory (default: current directory)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="initialise a MethodSeeker project")
    p_init.add_argument("--name", help="project name (default: directory name)")
    p_init.add_argument("--force", action="store_true", help="re-initialise an existing project")
    p_init.set_defaults(func=cmd_init)

    p_brain = sub.add_parser("brainstorm", help="guided question flow -> written brief")
    p_brain.add_argument("--idea", help="one-line idea (fills the first question)")
    p_brain.add_argument("--answers", help="JSON file of question key -> answer")
    p_brain.add_argument("--answer", action="append", default=[],
                         help="one answer as key=value (repeatable)")
    p_brain.add_argument("--non-interactive", action="store_true",
                         help="fail on missing answers instead of prompting")
    p_brain.set_defaults(func=cmd_brainstorm)

    p_design = sub.add_parser("design", help="generate a design doc from the brief")
    p_design.set_defaults(func=cmd_design)

    p_plan = sub.add_parser("plan", help="generate or manage the task plan")
    plan_sub = p_plan.add_subparsers(dest="plan_cmd")
    plan_sub.add_parser("list", help="list tasks")
    p_add = plan_sub.add_parser("add", help="add a task to the plan")
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--description", default="")
    p_add.add_argument("--estimate", type=int, default=30)
    p_add.add_argument("--depends-on", action="append", default=[])
    p_plan.set_defaults(func=cmd_plan)

    p_exec = sub.add_parser("execute", help="track task status and progress")
    exec_sub = p_exec.add_subparsers(dest="exec_cmd", required=True)
    exec_sub.add_parser("list", help="list tasks and status")
    exec_sub.add_parser("report", help="print and save a progress report")
    p_start = exec_sub.add_parser("start", help="mark a task doing")
    p_start.add_argument("task_id")
    p_start.add_argument("--note", default="")
    p_done = exec_sub.add_parser("done", help="mark a task done")
    p_done.add_argument("task_id")
    p_done.add_argument("--note", default="")
    p_exec.set_defaults(func=cmd_execute)

    p_rev = sub.add_parser("review", help="checklist-based review before finishing")
    rev_sub = p_rev.add_subparsers(dest="review_cmd")
    p_check = rev_sub.add_parser("check", help="mark one checklist item")
    p_check.add_argument("check_id", help="e.g. SEC-01")
    p_check.add_argument("--result", required=True, choices=list(core.REVIEW_RESULTS))
    p_check.add_argument("--note", default="")
    rev_sub.add_parser("report", help="print the review verdict and save REVIEW.md")
    p_rev.set_defaults(func=cmd_review)

    p_status = sub.add_parser("status", help="show overall project status")
    p_status.set_defaults(func=cmd_status)

    p_finish = sub.add_parser("finish", help="mark the project finished (all tasks done + review PASS)")
    p_finish.set_defaults(func=cmd_finish)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 0
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    sys.exit(main())
