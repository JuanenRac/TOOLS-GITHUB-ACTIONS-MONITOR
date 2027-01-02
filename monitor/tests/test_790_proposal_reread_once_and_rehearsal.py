# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A proposal is read again before its plan, the CI does not test the same files twice and the upgrade rehearsal starts from what people have today."""
import importlib.util
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.families import actions  # noqa: E402
from github_actions_monitor.families.actions import actions_engine  # noqa: E402
from github_actions_monitor.families.posture.posture_checks import Unread  # noqa: E402
from github_actions_monitor.integrations import ghactions  # noqa: E402

ROOT = HERE.parent
SHA = "a" * 40


def github(answers):
    def get(path):
        for start, value in answers.items():
            if path.split("?")[0] == start:
                if isinstance(value, Exception):
                    raise value
                return value
        raise Unread("not_found")
    return get


def still(why, answers, number=7):
    return actions_engine.still_true({}, "me", "app", number, why, get=github(answers))


class TheProposalIsReadAgain(unittest.TestCase):
    PULL = {"state": "open", "head": {"sha": SHA}, "mergeable_state": "clean"}

    def test_a_bot_pull_request_that_is_green_now_is_not_closed(self):
        checks = f"repos/me/app/commits/{SHA}/check-runs"
        self.assertEqual(still("bot_red", {"repos/me/app/pulls/7": self.PULL, checks: {"check_runs": [{"conclusion": "success"}]}}), "stale")
        self.assertEqual(still("bot_red", {"repos/me/app/pulls/7": self.PULL, checks: {"check_runs": [{"conclusion": "failure"}]}}), "")
        self.assertEqual(still("bot_red", {"repos/me/app/pulls/7": dict(self.PULL, state="closed")}), "stale")
        self.assertEqual(still("bot_red", {"repos/me/app/pulls/7": self.PULL, checks: Unread("rate_limited")}), "unread")

    def test_a_branch_a_run_and_a_workflow_are_read_again(self):
        self.assertEqual(still("behind", {"repos/me/app/pulls/7": self.PULL}), "stale")
        self.assertEqual(still("behind", {"repos/me/app/pulls/7": dict(self.PULL, mergeable_state="behind")}), "")
        self.assertEqual(still("queued_long", {"repos/me/app/actions/runs/7": {"status": "completed"}}), "stale")
        self.assertEqual(still("stuck", {"repos/me/app/actions/runs/7": {"status": "in_progress"}}), "")
        self.assertEqual(still("inactive_workflow", {"repos/me/app/actions/workflows/7": {"state": "active"}}), "stale")
        self.assertEqual(still("something_new", {}), "stale")

    def test_the_route_makes_no_plan_when_the_reason_is_gone(self):
        request = SimpleNamespace(body={"action": "close_pr", "repo": "app", "number": 7, "why": "bot_red"}, config={"repos": ["app"]}, user="", query={})
        with mock.patch.object(actions_engine, "still_true", return_value="stale") as asked, mock.patch.object(ghactions, "plan") as plan, mock.patch.object(actions, "_owner", return_value="me"):
            self.assertEqual(actions._plan(request), {"ok": False, "status": "stale"})
        self.assertEqual(asked.call_args.args[1:], ("me", "app", 7, "bot_red"))
        plan.assert_not_called()

    def test_the_page_says_why_it_proposes(self):
        page = (HERE / "src" / "github_actions_monitor" / "families" / "actions" / "page.js").read_text(encoding="utf-8")
        self.assertIn("number:p.number,why:p.why}", page)


def tool(name):
    path = ROOT / "tools" / f"{name}.py"
    if not path.is_file():
        raise unittest.SkipTest("repository root, not part of the installed zip")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def workflow(name):
    path = ROOT / ".github" / "workflows" / name
    if not path.is_file():
        raise unittest.SkipTest("repository root, not part of the installed zip")
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def runner(runs, tree="t1"):
    def run(command, **_kwargs):
        return SimpleNamespace(stdout=tree + "\n" if command[0] == "git" else json.dumps({"workflow_runs": runs}))
    return run


class TheSuiteRunsOnceForATree(unittest.TestCase):
    ENV = {"GITHUB_EVENT_NAME": "push", "GITHUB_REPOSITORY": "me/app", "GITHUB_RUN_ID": "9"}

    def test_only_a_push_of_files_that_passed_is_not_tested_again(self):
        once = tool("ci_once")
        green = [{"id": 5, "conclusion": "success", "head_commit": {"tree_id": "t1"}}]
        self.assertFalse(once.ask(self.ENV, run=runner(green)))
        self.assertTrue(once.ask(dict(self.ENV, GITHUB_EVENT_NAME="pull_request"), run=runner(green)))
        self.assertTrue(once.ask(self.ENV, run=runner(green, tree="t2")))
        self.assertTrue(once.ask(self.ENV, run=runner([dict(green[0], id=9)])))      # itself
        self.assertTrue(once.ask(self.ENV, run=runner([dict(green[0], conclusion="failure")])))

        def broken(command, **_kwargs):
            raise subprocess.CalledProcessError(1, command)
        self.assertTrue(once.ask(self.ENV, run=broken))

    def test_every_job_of_the_suite_waits_for_the_answer(self):
        jobs = workflow("ci.yml").split("\njobs:\n")[1]
        blocks = re.split(r"(?m)^  ([a-z]+):\n", jobs)[1:]
        for name, body in zip(blocks[::2], blocks[1::2]):
            if name != "once":
                self.assertIn("    needs: once\n    if: needs.once.outputs.run != 'false'\n", body, name)


class TheRehearsalStartsFromToday(unittest.TestCase):
    def test_the_versions_follow_the_published_release_and_the_checkout(self):
        rehearsal = tool("rehearse_upgrade")
        self.assertEqual(rehearsal.versions("2.2.7", "2.2.8"), ("2.2.8", "2.2.9"))
        self.assertEqual(rehearsal.versions("2.2.9", "2.2.9"), ("2.3.0", "2.3.1"))
        self.assertEqual(rehearsal.versions("2.2.9", "2.2.8"), ("2.3.0", "2.3.1"))

    def test_the_latest_release_is_the_default_and_the_three_hard_cases_are_rehearsed(self):
        rehearsal = tool("rehearse_upgrade")
        flow = workflow("upgrade-rehearsal.yml")
        self.assertNotRegex(flow, r"default: \"v\d")
        self.assertNotRegex(flow, r"inputs\.from \|\| ")
        self.assertLessEqual({"cut-mid-update", "systemd-service", "flat-layout"}, set(rehearsal.SCENARIOS))


if __name__ == "__main__":
    unittest.main()
