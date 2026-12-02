# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What the diagnosis of an alert can add (both off): the file of a run that did not start explained by the validity rules, and a reference that ran another commit than the last time."""
import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.integrations import ai_alerts, run_forensics  # noqa: E402

OLD, NEW, PIN = "1" * 40, "2" * 40, "3" * 40
URL = "https://github.com/me/demo/actions/runs/55"
WORKFLOW = "on: [push]\njobs:\n  t:\n    needs: gone\n    runs-on: x\n    steps:\n      - run: echo\n"


def setup_log(sha):
    return ("2026-01-01T00:00:00.0Z ##[group]Set up job\n2026-01-01T00:00:01.0Z Download action repository 'actions/checkout@v4' (SHA:%s)\n"
            "2026-01-01T00:00:01.5Z Download action repository 'me/own@%s' (SHA:%s)\n2026-01-01T00:00:02.0Z Download action repository 'docker/login-action@main' (SHA:%s)\n") % (sha, PIN, PIN, OLD)


class Runner:
    def __init__(self, log="", workflow=WORKFLOW):
        self.log, self.workflow, self.calls = log, workflow, []

    def __call__(self, args, timeout=60):
        self.calls.append(args[-1])
        endpoint = args[-1]
        if endpoint.endswith("/jobs?per_page=1"):
            return 0, json.dumps({"jobs": [{"id": 9}]}), ""
        if endpoint.endswith("/jobs/9/logs"):
            return 0, self.log, ""
        if endpoint.endswith("/runs/55"):
            return 0, json.dumps({"path": ".github/workflows/ci.yml", "head_sha": PIN}), ""
        if "/contents/" in endpoint:
            return 0, json.dumps({"encoding": "base64", "content": base64.b64encode(self.workflow.encode()).decode()}), ""
        return 1, "", "not found"


class Executed(unittest.TestCase):
    def test_the_commits_of_the_setup_are_read_by_the_reader_of_the_linter(self):
        from github_actions_monitor.security import lint_runlog
        got = {spec: sha for _n, spec, sha, _raw in lint_runlog.executed(lint_runlog.bounded(setup_log(OLD)))}
        self.assertEqual(got, {"actions/checkout@v4": OLD, "me/own@" + PIN: PIN, "docker/login-action@main": OLD})
        self.assertEqual(lint_runlog.executed(lint_runlog.bounded("nothing to see")), [])

    def test_the_diagnosis_says_which_reference_moved_after_the_second_look(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            self.assertIsNone(run_forensics.executed("me", "demo", URL, Runner(setup_log(OLD)), folder))
            self.assertIsNone(run_forensics.executed("me", "demo", URL, Runner(setup_log(OLD)), folder))      # the same commit: nothing moved
            found = run_forensics.executed("me", "demo", URL, Runner(setup_log(NEW)), folder)
            self.assertEqual(found["step"], "Set up job")
            self.assertEqual(len(found["lines"]), 1)      # checkout@v4 moved; login-action@main did not and the one named by a commit never does
            self.assertIn("actions/checkout@v4", found["lines"][0])
            self.assertIn(NEW[:12], found["lines"][0])
            self.assertFalse(any(PIN[:12] in line for line in found["lines"]))
            self.assertIsNone(run_forensics.executed("me", "demo", URL, Runner(""), folder))      # no log, nothing is said
            self.assertIsNone(run_forensics.executed("me", "bad/name", URL, Runner(setup_log(NEW)), folder))

    def test_each_repository_has_its_own_memory_and_the_ledger_is_the_one_of_the_linter(self):
        from github_actions_monitor.security import lint_runlog
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            run_forensics.executed("me", "demo", URL, Runner(setup_log(OLD)), folder)
            self.assertIsNone(run_forensics.executed("me", "other", URL, Runner(setup_log(NEW)), folder))
            ledger = lint_runlog.Ledger(folder / run_forensics.STORE)
            self.assertFalse(ledger.error)
            self.assertIn("demo:actions/checkout@v4", ledger.refs)

    def test_a_ledger_that_cannot_be_read_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / run_forensics.STORE).write_text("{not json", encoding="utf-8")
            self.assertIsNone(run_forensics.executed("me", "demo", URL, Runner(setup_log(NEW)), folder))
            self.assertEqual((folder / run_forensics.STORE).read_text(encoding="utf-8"), "{not json")


class MovedAction(unittest.TestCase):
    LINE = "Error: Unable to resolve action `%s@v1`, repository not found"

    @staticmethod
    def runner(args, timeout=60):
        answers = {"repos/old/act": (0, json.dumps({"full_name": "new/act"}), ""), "repos/same/act": (0, json.dumps({"full_name": "same/act"}), ""), "repos/gone/act": (1, "", "gh: Not Found (HTTP 404)"),
                   "repos/flaky/act": (1, "", "gh: Bad Gateway (HTTP 502)")}
        return answers.get(args[-1], (1, "", "HTTP 404"))

    def test_a_renamed_or_deleted_action_is_told_apart(self):
        said = run_forensics.moved_action(self.runner, [self.LINE % "old/act", self.LINE % "gone/act", self.LINE % "same/act", self.LINE % "flaky/act", "nothing here"])
        self.assertEqual(len(said), 2)
        self.assertIn("old/act now lives at new/act", said[0])
        self.assertIn("gone/act is not there any more", said[1])

    def test_it_asks_at_most_a_few_times_and_never_twice_for_the_same_action(self):
        calls = []

        def counting(args, timeout=60):
            calls.append(args[-1])
            return 1, "", "HTTP 404"
        run_forensics.moved_action(counting, [self.LINE % ("a/" + str(n)) for n in range(10)] + [self.LINE % "a/1"])
        self.assertEqual(len(calls), 3)
        self.assertEqual(run_forensics.moved_action(counting, ["`" * 5000, "Unable to resolve action `bad name/x@v1`"]), [])

    def test_the_diagnosis_gets_the_line_only_with_the_switch(self):
        block = ai_alerts.settings({"ai_alerts": {"diagnose": {"enabled": True, "executed_refs": True}}})["diagnose"]
        found = {"run": 55, "step": "Set up job", "lines": [self.LINE % "old/act"]}
        row = {"repo": "demo", "url": URL, "conclusion": "failure"}
        out = ai_alerts._forensics(block, "me", row, self.runner, found, Path("."))
        self.assertTrue(any("old/act now lives at new/act" in line for line in out["lines"]))
        quiet = ai_alerts.settings(None)["diagnose"]
        self.assertIs(ai_alerts._forensics(quiet, "me", row, self.runner, found, Path(".")), found)


class Startup(unittest.TestCase):
    def test_only_the_validity_rules_are_on(self):
        from github_actions_monitor.cli import lint_workflows as lw
        rules = run_forensics.startup_rules()
        self.assertEqual([name for name in lw.RULES if rules[name]["enabled"]], [name for name in lw.RULES if name in run_forensics.STARTUP_NAMES])
        self.assertTrue(rules["unknown_needs"]["enabled"])
        self.assertFalse(rules["injection"]["enabled"])
        self.assertFalse(lw.settings(None)["rules"]["unknown_needs"]["enabled"])      # the settings of the person are not touched

    def test_the_file_of_the_run_that_did_not_start_is_explained(self):
        found = run_forensics.startup("me", "demo", URL, Runner())
        self.assertEqual(found["step"], "startup_failure: ci.yml")
        self.assertIn("unknown_needs", found["lines"][0])
        self.assertIn("gone", found["lines"][0])
        self.assertIsNone(run_forensics.startup("me", "demo", URL, Runner(workflow="on: [push]\njobs:\n  t:\n    runs-on: x\n    steps:\n      - run: echo\n")))
        self.assertIsNone(run_forensics.startup("me", "demo", "https://example.invalid/none", Runner()))

    def test_the_path_of_the_file_cannot_leave_the_workflows_folder(self):
        class Bad(Runner):
            def __call__(self, args, timeout=60):
                if args[-1].endswith("/runs/55"):
                    return 0, json.dumps({"path": ".github/workflows/../../secret.yml", "head_sha": PIN}), ""
                return super().__call__(args, timeout)
        self.assertIsNone(run_forensics.startup("me", "demo", URL, Bad()))


class Switches(unittest.TestCase):
    def test_both_are_off_and_nothing_is_read_without_the_switch(self):
        block = ai_alerts.settings(None)["diagnose"]
        self.assertFalse(block["startup_lint"] or block["executed_refs"])
        runner = Runner(setup_log(NEW))
        found = {"run": 55, "step": "x", "lines": ["a"]}
        self.assertIs(ai_alerts._forensics(block, "me", {"repo": "demo", "url": URL, "conclusion": "failure"}, runner, found, Path(".")), found)
        self.assertEqual(runner.calls, [])

    def test_the_switch_adds_the_explanation_of_a_run_that_did_not_start(self):
        block = ai_alerts.settings({"ai_alerts": {"diagnose": {"enabled": True, "startup_lint": True}}})["diagnose"]
        row = {"repo": "demo", "url": URL, "conclusion": "startup_failure"}
        found = ai_alerts._forensics(block, "me", row, Runner(), {"run": 55, "step": "", "lines": [], "log_unavailable": True}, Path("."))
        self.assertIn("unknown_needs", found["lines"][0])


if __name__ == "__main__":
    unittest.main()
