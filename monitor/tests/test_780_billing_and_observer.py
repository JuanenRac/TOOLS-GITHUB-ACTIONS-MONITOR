# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The billed minutes are compared in the unit of the plan, and the actions of the AI obey the observer mode and keep their brake across a restart."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.app import actions_monitor as am  # noqa: E402
from github_actions_monitor.data_pipeline import quota  # noqa: E402
from github_actions_monitor.integrations import ai_actions, ghactions  # noqa: E402


def item(sku, quantity, repo="closed"):
    return {"product": "actions", "sku": sku, "quantity": quantity, "unitType": "Minutes", "repositoryName": repo}


class Billing(unittest.TestCase):
    def test_minutes_of_macos_count_ten_times_and_public_repositories_do_not_count(self):
        body = {"usageItems": [item("actions_macos", 300), item("actions_linux", 500, "open")]}
        summary = quota.summary({"quota": {"billing_api": True}, "account": {"plan": "free"}}, [], [], {"closed"}, lambda _e: body, "owner", public={"open"})
        self.assertEqual(summary["billing"]["billable_minutes"], round(300 * quota.multiplier("macos", quota.load()), 1))      # not the 800 raw minutes
        self.assertEqual(summary["billing"]["minutes"], 800)
        self.assertEqual(summary["level"], "alert")


class Actions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.log = Path(self.tmp.name) / "actions.jsonl"

    def test_an_observer_runs_nothing(self):
        with mock.patch.object(ghactions, "writer_state", return_value=("observer", "qa")), mock.patch.object(ai_actions.ACTIONS, "run") as run:
            answer = am.handle_action_post("/api/ai/actions/confirm", {"id": "x", "command": "gh run rerun 1"})
        self.assertEqual(answer["reason"], "observer")
        run.assert_not_called()

    def test_the_lock_after_failures_survives_a_restart(self):
        first = ai_actions.Actions(self.log, persist=True)
        with first.lock:
            first._load()
            first.failures, first.locked, first.recent = 2, True, [1.0]
            first._save_guard()
        again = ai_actions.Actions(self.log, persist=True)
        with again.lock:
            again._load()
        self.assertEqual((again.failures, again.locked, again.recent), (2, True, [1.0]))
        again.unlock()
        third = ai_actions.Actions(self.log, persist=True)
        with third.lock:
            third._load()
        self.assertFalse(third.locked)


if __name__ == "__main__":
    unittest.main()
