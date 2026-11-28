"""Test suite for MethodSeeker.

Run with:  python3 -m unittest discover -s tests -v
Requires only the Python standard library.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from methodseeker import core, store  # noqa: E402

SAMPLE_ANSWERS = {
    "idea": "A CLI that tracks daily habits from the terminal",
    "users": "Solo developers who want a fast daily check-in",
    "problem": "Habit apps are slow and full of ads; people stop using them.",
    "success": "A user can log a habit in under 10 seconds and see a weekly streak.",
    "non_goals": "No cloud sync; no mobile app",
    "constraints": "Python stdlib only, offline",
    "risks": "Users forget to open the terminal",
    "testing": "pytest passes; sample habit log runs end to end",
}


def sample_brief():
    return core.build_brief("Habit CLI", dict(SAMPLE_ANSWERS))


def sample_design():
    return core.generate_design(sample_brief())


def sample_tasks():
    return core.generate_plan(sample_design(), sample_brief())


# ---------------------------------------------------------------------------
# Brainstorm
# ---------------------------------------------------------------------------

class TestBrainstorm(unittest.TestCase):
    def test_question_keys_are_unique(self):
        self.assertEqual(len(core.QUESTION_KEYS), len(set(core.QUESTION_KEYS)))

    def test_eight_questions(self):
        self.assertEqual(len(core.BRAINSTORM_QUESTIONS), 8)

    def test_every_question_has_key_question_hint(self):
        for q in core.BRAINSTORM_QUESTIONS:
            self.assertIn("key", q)
            self.assertIn("question", q)
            self.assertIn("hint", q)

    def test_first_question_is_the_idea(self):
        self.assertEqual(core.BRAINSTORM_QUESTIONS[0]["key"], "idea")

    def test_validate_accepts_complete_answers(self):
        self.assertEqual(core.validate_answers(dict(SAMPLE_ANSWERS)), [])

    def test_validate_flags_missing_required(self):
        errors = core.validate_answers({"idea": "x"})
        self.assertTrue(any("users" in e for e in errors))
        self.assertTrue(any("problem" in e for e in errors))
        self.assertTrue(any("success" in e for e in errors))

    def test_validate_flags_blank_required(self):
        errors = core.validate_answers({**SAMPLE_ANSWERS, "users": "   "})
        self.assertTrue(any("users" in e for e in errors))

    def test_validate_flags_unknown_key(self):
        errors = core.validate_answers({**SAMPLE_ANSWERS, "nope": "x"})
        self.assertTrue(any("nope" in e for e in errors))

    def test_validate_rejects_non_dict(self):
        self.assertTrue(core.validate_answers(["idea"]))

    def test_build_brief_keeps_project_and_summary(self):
        brief = sample_brief()
        self.assertEqual(brief["project"], "Habit CLI")
        self.assertEqual(brief["summary"], SAMPLE_ANSWERS["idea"])
        self.assertIn("date", brief)

    def test_build_brief_raises_on_missing_required(self):
        with self.assertRaises(ValueError):
            core.build_brief("X", {"idea": "only this"})

    def test_build_brief_strips_whitespace(self):
        brief = core.build_brief("  Habit CLI ", {**SAMPLE_ANSWERS, "idea": "  padded idea  "})
        self.assertEqual(brief["project"], "Habit CLI")
        self.assertEqual(brief["summary"], "padded idea")

    def test_render_brief_contains_all_questions_and_answers(self):
        md = core.render_brief_markdown(sample_brief())
        self.assertIn("# Brief: Habit CLI", md)
        for key, value in SAMPLE_ANSWERS.items():
            self.assertIn(value.split(";")[0].strip(), md)
        self.assertIn("Sign-off", md)

    def test_render_brief_marks_unanswered_optional(self):
        brief = core.build_brief("X", {k: SAMPLE_ANSWERS[k] for k in core.REQUIRED_KEYS})
        md = core.render_brief_markdown(brief)
        self.assertIn("not answered", md)


# ---------------------------------------------------------------------------
# Design
# ---------------------------------------------------------------------------

class TestDesign(unittest.TestCase):
    def test_generate_design_has_all_sections(self):
        d = sample_design()
        for key in ("goals", "non_goals", "users", "problem", "success",
                    "constraints", "architecture", "decisions", "risks", "testing"):
            self.assertIn(key, d)

    def test_design_goals_mention_problem_and_success(self):
        d = sample_design()
        joined = " ".join(d["goals"])
        self.assertIn(SAMPLE_ANSWERS["problem"], joined)
        self.assertIn(SAMPLE_ANSWERS["success"], joined)

    def test_design_non_goals_come_from_brief(self):
        d = sample_design()
        self.assertIn("No cloud sync", d["non_goals"])
        self.assertIn("no mobile app", d["non_goals"])

    def test_design_defaults_non_goals_when_blank(self):
        brief = core.build_brief("X", {k: SAMPLE_ANSWERS[k] for k in core.REQUIRED_KEYS})
        d = core.generate_design(brief)
        self.assertTrue(len(d["non_goals"]) >= 1)

    def test_design_decisions_are_adr_shaped(self):
        d = sample_design()
        self.assertTrue(len(d["decisions"]) >= 3)
        for dec in d["decisions"]:
            self.assertIn("decision", dec)
            self.assertIn("rationale", dec)
            self.assertIn("alternatives", dec)

    def test_design_risks_have_mitigations(self):
        d = sample_design()
        for r in d["risks"]:
            self.assertIn("risk", r)
            self.assertIn("mitigation", r)
            self.assertTrue(r["mitigation"])

    def test_design_requires_a_brief(self):
        with self.assertRaises(ValueError):
            core.generate_design(None)
        with self.assertRaises(ValueError):
            core.generate_design({})

    def test_render_design_contains_headings(self):
        md = core.render_design_markdown(sample_design())
        for heading in ("## Goals", "## Non-Goals", "## Users", "## Architecture",
                        "## Decisions", "## Risks", "## Testing Strategy", "## Sign-off"):
            self.assertIn(heading, md)
        self.assertIn("# Design: Habit CLI", md)

    def test_design_is_deterministic(self):
        self.assertEqual(core.generate_design(sample_brief()),
                         core.generate_design(sample_brief()))


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------

class TestPlan(unittest.TestCase):
    def test_generate_plan_has_eight_tasks(self):
        self.assertEqual(len(sample_tasks()), 8)

    def test_task_ids_are_sequential(self):
        ids = [t["id"] for t in sample_tasks()]
        self.assertEqual(ids, [f"T-{i:02d}" for i in range(1, 9)])

    def test_tasks_start_todo(self):
        self.assertTrue(all(t["status"] == "todo" for t in sample_tasks()))

    def test_tasks_have_estimates_and_descriptions(self):
        for t in sample_tasks():
            self.assertGreater(t["estimate_minutes"], 0)
            self.assertTrue(t["description"])
            self.assertTrue(t["title"])

    def test_first_task_has_no_dependencies(self):
        self.assertEqual(sample_tasks()[0]["depends_on"], [])

    def test_total_estimate_is_sum(self):
        tasks = sample_tasks()
        self.assertEqual(core.total_estimate_minutes(tasks),
                         sum(t["estimate_minutes"] for t in tasks))
        self.assertEqual(core.total_estimate_minutes(tasks), 330)

    def test_validate_plan_accepts_generated_plan(self):
        self.assertEqual(core.validate_plan(sample_tasks()), [])

    def test_validate_plan_flags_unknown_dependency(self):
        tasks = sample_tasks()
        tasks[0]["depends_on"] = ["T-99"]
        self.assertTrue(any("T-99" in e for e in core.validate_plan(tasks)))

    def test_validate_plan_flags_duplicate_ids(self):
        tasks = sample_tasks()
        tasks[1]["id"] = tasks[0]["id"]
        self.assertTrue(any("duplicate" in e for e in core.validate_plan(tasks)))

    def test_validate_plan_flags_cycle(self):
        tasks = [{"id": "T-01", "title": "a", "status": "todo",
                  "estimate_minutes": 10, "depends_on": ["T-02"]},
                 {"id": "T-02", "title": "b", "status": "todo",
                  "estimate_minutes": 10, "depends_on": ["T-01"]}]
        self.assertTrue(any("cycle" in e for e in core.validate_plan(tasks)))

    def test_validate_plan_flags_bad_status_and_estimate(self):
        tasks = sample_tasks()
        tasks[0]["status"] = "flying"
        tasks[1]["estimate_minutes"] = 0
        errors = core.validate_plan(tasks)
        self.assertTrue(any("flying" in e for e in errors))
        self.assertTrue(any("estimate" in e for e in errors))

    def test_validate_plan_flags_empty(self):
        self.assertTrue(core.validate_plan([]))

    def test_generate_plan_requires_design(self):
        with self.assertRaises(ValueError):
            core.generate_plan(None)

    def test_render_plan_contains_table_and_tasks(self):
        md = core.render_plan_markdown("Habit CLI", sample_tasks())
        self.assertIn("# Plan: Habit CLI", md)
        self.assertIn("T-01", md)
        self.assertIn("330 minutes", md)


# ---------------------------------------------------------------------------
# Execute
# ---------------------------------------------------------------------------

class TestExecute(unittest.TestCase):
    def test_progress_starts_at_zero(self):
        p = core.task_progress(sample_tasks())
        self.assertEqual(p, {"total": 8, "done": 0, "doing": 0, "todo": 8, "percent": 0})

    def test_progress_math_after_done(self):
        tasks = sample_tasks()
        core.set_task_status(tasks, "T-01", "doing")
        core.set_task_status(tasks, "T-01", "done")
        p = core.task_progress(tasks)
        self.assertEqual((p["done"], p["percent"]), (1, 12))  # 1/8 = 12.5 -> 12

    def test_progress_empty_plan(self):
        self.assertEqual(core.task_progress([])["percent"], 0)

    def test_next_tasks_respects_dependencies(self):
        tasks = sample_tasks()
        self.assertEqual([t["id"] for t in core.next_tasks(tasks)], ["T-01"])
        core.set_task_status(tasks, "T-01", "doing")
        core.set_task_status(tasks, "T-01", "done")
        self.assertEqual([t["id"] for t in core.next_tasks(tasks)], ["T-02"])

    def test_start_blocked_task_raises(self):
        tasks = sample_tasks()
        with self.assertRaises(ValueError) as ctx:
            core.set_task_status(tasks, "T-02", "doing")
        self.assertIn("blocked", str(ctx.exception))

    def test_illegal_transition_todo_to_done_raises(self):
        with self.assertRaises(ValueError):
            core.set_task_status(sample_tasks(), "T-01", "done")

    def test_done_task_cannot_move(self):
        tasks = sample_tasks()
        core.set_task_status(tasks, "T-01", "doing")
        core.set_task_status(tasks, "T-01", "done")
        with self.assertRaises(ValueError):
            core.set_task_status(tasks, "T-01", "todo")

    def test_unknown_task_raises(self):
        with self.assertRaises(ValueError):
            core.set_task_status(sample_tasks(), "T-99", "doing")

    def test_invalid_status_raises(self):
        with self.assertRaises(ValueError):
            core.set_task_status(sample_tasks(), "T-01", "flying")

    def test_is_blocked_and_blocking_deps(self):
        tasks = sample_tasks()
        t2 = core.find_task(tasks, "T-02")
        self.assertTrue(core.is_blocked(t2, tasks))
        self.assertEqual(core.blocking_deps(t2, tasks), ["T-01"])

    def test_render_progress_report(self):
        md = core.render_progress_report("Habit CLI", sample_tasks())
        self.assertIn("# Progress Report: Habit CLI", md)
        self.assertIn("0/8 tasks done (0%)", md)
        self.assertIn("Next up", md)
        self.assertIn("Blocked", md)


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------

class TestReview(unittest.TestCase):
    def test_checklist_has_twelve_items(self):
        self.assertEqual(len(core.REVIEW_CHECKLIST), 12)

    def test_checklist_covers_security_tests_docs_quality(self):
        cats = {c["category"] for c in core.REVIEW_CHECKLIST}
        self.assertEqual(cats, {"Security", "Tests", "Docs", "Quality"})

    def test_checklist_ids_unique_and_prefixed(self):
        ids = core.REVIEW_IDS
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertRegex(i, r"^(SEC|TEST|DOC|QUAL)-\d+$")

    def test_empty_review_fails(self):
        ev = core.evaluate_review({})
        self.assertEqual(ev["verdict"], "FAIL")
        self.assertEqual(ev["unmarked"], 12)

    def test_all_pass_verdict(self):
        ev = core.evaluate_review({i: "pass" for i in core.REVIEW_IDS})
        self.assertEqual(ev["verdict"], "PASS")
        self.assertEqual(ev["passed"], 12)
        self.assertEqual(ev["blockers"], [])

    def test_one_fail_blocks(self):
        results = {i: "pass" for i in core.REVIEW_IDS}
        results["SEC-01"] = "fail"
        ev = core.evaluate_review(results)
        self.assertEqual(ev["verdict"], "FAIL")
        self.assertIn("SEC-01", ev["blockers"])

    def test_skip_blocks_too(self):
        results = {i: "pass" for i in core.REVIEW_IDS}
        results["TEST-01"] = "skip"
        ev = core.evaluate_review(results)
        self.assertEqual(ev["verdict"], "FAIL")
        self.assertEqual(ev["skipped"], 1)

    def test_render_review_shows_verdict_and_blockers(self):
        md = core.render_review_markdown("Habit CLI", {"SEC-01": "fail"})
        self.assertIn("Verdict: FAIL", md)
        self.assertIn("SEC-01", md)
        self.assertIn("Blockers", md)

    def test_render_review_all_pass_message(self):
        md = core.render_review_markdown("Habit CLI", {i: "pass" for i in core.REVIEW_IDS})
        self.assertIn("Verdict: PASS", md)
        self.assertIn("All checks passed", md)


# ---------------------------------------------------------------------------
# Store
# ---------------------------------------------------------------------------

class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_new_state_shape(self):
        s = store.new_state("Demo")
        self.assertEqual(s["project"], "Demo")
        self.assertIsNone(s["brief"])
        self.assertEqual(s["tasks"], [])
        self.assertFalse(s["finished"])

    def test_save_and_load_round_trip(self):
        s = store.new_state("Demo")
        s["brief"] = sample_brief()
        store.save_state(self.tmp, s)
        loaded = store.load_state(self.tmp)
        self.assertEqual(loaded["brief"]["project"], "Habit CLI")
        self.assertEqual(loaded["project"], "Demo")

    def test_load_missing_project_raises(self):
        with self.assertRaises(FileNotFoundError):
            store.load_state(self.tmp)

    def test_write_doc_creates_file(self):
        path = store.write_doc(self.tmp, "BRIEF.md", "# hello")
        self.assertTrue(os.path.exists(path))
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "# hello")

    def test_require_brief_raises_without_brief(self):
        with self.assertRaises(ValueError):
            store.require_brief(store.new_state("X"))

    def test_require_design_and_tasks_raise_without_them(self):
        s = store.new_state("X")
        s["brief"] = sample_brief()
        with self.assertRaises(ValueError):
            store.require_design(s)
        with self.assertRaises(ValueError):
            store.require_tasks(s)


# ---------------------------------------------------------------------------
# CLI end-to-end (subprocess, temp project dir)
# ---------------------------------------------------------------------------

class TestCLIEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(os.path.dirname(__file__), "..")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cli(self, *argv):
        return subprocess.run(
            [sys.executable, "-m", "methodseeker", "-p", self.tmp, *argv],
            cwd=self.root, capture_output=True, text=True, timeout=30,
        )

    def test_full_workflow_end_to_end(self):
        r = self.run_cli("init", "--name", "Habit CLI")
        self.assertEqual(r.returncode, 0, r.stderr)
        answers_path = os.path.join(self.tmp, "answers.json")
        with open(answers_path, "w", encoding="utf-8") as fh:
            json.dump(SAMPLE_ANSWERS, fh)
        r = self.run_cli("brainstorm", "--answers", answers_path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "BRIEF.md")))
        r = self.run_cli("design")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "DESIGN.md")))
        r = self.run_cli("plan")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "PLAN.md")))
        r = self.run_cli("execute", "start", "T-01")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_cli("execute", "done", "T-01")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_cli("execute", "report")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("1/8 tasks done", r.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "PROGRESS.md")))
        r = self.run_cli("status")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Habit CLI", r.stdout)

    def test_design_before_brainstorm_fails(self):
        self.run_cli("init", "--name", "X")
        r = self.run_cli("design")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("brainstorm", r.stderr)

    def test_plan_before_design_fails(self):
        self.run_cli("init", "--name", "X")
        answers_path = os.path.join(self.tmp, "answers.json")
        with open(answers_path, "w", encoding="utf-8") as fh:
            json.dump(SAMPLE_ANSWERS, fh)
        self.run_cli("brainstorm", "--answers", answers_path)
        r = self.run_cli("plan")
        self.assertNotEqual(r.returncode, 0)

    def test_brainstorm_non_interactive_missing_answers_fails(self):
        self.run_cli("init", "--name", "X")
        r = self.run_cli("brainstorm", "--non-interactive",
                         "--answer", "idea=Only an idea")
        self.assertNotEqual(r.returncode, 0)

    def test_brainstorm_with_answer_flags(self):
        self.run_cli("init", "--name", "X")
        args = ["brainstorm", "--non-interactive"]
        for k, v in SAMPLE_ANSWERS.items():
            args += ["--answer", f"{k}={v}"]
        r = self.run_cli(*args)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_execute_blocked_task_fails(self):
        self.run_cli("init", "--name", "X")
        answers_path = os.path.join(self.tmp, "answers.json")
        with open(answers_path, "w", encoding="utf-8") as fh:
            json.dump(SAMPLE_ANSWERS, fh)
        self.run_cli("brainstorm", "--answers", answers_path)
        self.run_cli("design")
        self.run_cli("plan")
        r = self.run_cli("execute", "start", "T-02")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("blocked", r.stderr)

    def test_review_gate_blocks_finish_until_all_done_and_pass(self):
        self.run_cli("init", "--name", "X")
        answers_path = os.path.join(self.tmp, "answers.json")
        with open(answers_path, "w", encoding="utf-8") as fh:
            json.dump(SAMPLE_ANSWERS, fh)
        self.run_cli("brainstorm", "--answers", answers_path)
        self.run_cli("design")
        self.run_cli("plan")
        r = self.run_cli("finish")
        self.assertEqual(r.returncode, 2)
        # Finish every task in dependency order.
        for i in range(1, 9):
            tid = f"T-{i:02d}"
            self.assertEqual(self.run_cli("execute", "start", tid).returncode, 0)
            self.assertEqual(self.run_cli("execute", "done", tid).returncode, 0)
        # Still blocked: review not passed.
        r = self.run_cli("finish")
        self.assertEqual(r.returncode, 2)
        for cid in core.REVIEW_IDS:
            r = self.run_cli("review", "check", cid, "--result", "pass")
            self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_cli("review", "report")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PASS", r.stdout)
        r = self.run_cli("finish")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Finished", r.stdout)

    def test_review_check_unknown_id_fails(self):
        self.run_cli("init", "--name", "X")
        r = self.run_cli("review", "check", "NOPE-01", "--result", "pass")
        self.assertNotEqual(r.returncode, 0)

    def test_init_twice_without_force_fails(self):
        self.assertEqual(self.run_cli("init", "--name", "X").returncode, 0)
        self.assertNotEqual(self.run_cli("init", "--name", "X").returncode, 0)
        self.assertEqual(self.run_cli("init", "--name", "X", "--force").returncode, 0)

    def test_commands_without_init_fail(self):
        r = self.run_cli("status")
        self.assertNotEqual(r.returncode, 0)

    def test_plan_add_and_list(self):
        self.run_cli("init", "--name", "X")
        answers_path = os.path.join(self.tmp, "answers.json")
        with open(answers_path, "w", encoding="utf-8") as fh:
            json.dump(SAMPLE_ANSWERS, fh)
        self.run_cli("brainstorm", "--answers", answers_path)
        self.run_cli("design")
        self.run_cli("plan")
        r = self.run_cli("plan", "add", "--title", "Extra polish task",
                         "--estimate", "15", "--depends-on", "T-08")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_cli("plan", "list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("T-09", r.stdout)
        self.assertIn("Extra polish task", r.stdout)

    def test_state_json_is_valid_after_workflow(self):
        self.run_cli("init", "--name", "X")
        answers_path = os.path.join(self.tmp, "answers.json")
        with open(answers_path, "w", encoding="utf-8") as fh:
            json.dump(SAMPLE_ANSWERS, fh)
        self.run_cli("brainstorm", "--answers", answers_path)
        with open(os.path.join(self.tmp, ".methodseeker", "state.json"), encoding="utf-8") as fh:
            state = json.load(fh)
        self.assertEqual(state["brief"]["project"], "X")
        self.assertEqual(state["brief"]["answers"]["idea"], SAMPLE_ANSWERS["idea"])


if __name__ == "__main__":
    unittest.main()
