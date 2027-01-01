# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The advisor (findings of the sentinels grouped by rules, the model asked inside its caps) and the fixes of the automatic analysis. The model is a fake local server; nothing leaves 127.0.0.1."""
import json
import os
import subprocess
import sys
import threading
import unittest
from unittest import mock

import _testenv  # noqa: F401
import test_770_ai_triage as base
from github_actions_monitor import families
from github_actions_monitor.accounts import account_child
from github_actions_monitor.families.advisor import advisor_engine as engine
from github_actions_monitor.families.triage import triage_engine as triage
from github_actions_monitor.integrations import ai_alerts, mcp_server
from github_actions_monitor.sentinels import sentinel_ai

REPLY = "VERDICT: cannot tell\nWHEN: now\nWHY: many repositories have it\nDO: pin the actions"


def context():
    hygiene = [{"repo": f"repo{i}", "problems": [{"code": "sha", "text": "actions are not pinned"}]} for i in range(3)]
    return {"panels": {}, "analytics": {"slower": [{"repo": "repo1", "workflow": "CI", "p50": 90, "usual": 30}], "steps": [{"repo": "repo1", "workflow": "CI", "step": "Tests", "p50": 70, "p95": 80}]},
            "snapshot": {"a3": {"rows": [{"repo": "repo2", "secret": 1, "dependabot": 0}]}, "a6": {"rows": hygiene}, "a7": {"rows": [{"repo": "repo0", "min24": 300, "min7d": 320, "runs24": 50}]}},
            "sentinels": {}, "degraded": {"gh.read": {"count": 9, "kind": "OSError", "text": "boom", "where": ""}}}


class Advisor(base.Pass):
    """The setup of the triage tests (a fake model, a folder of its own); its own tests are not run twice."""

    def setUp(self):
        super().setUp()
        patch = mock.patch.object(engine, "_store", lambda: self.store)
        patch.start()
        self.addCleanup(patch.stop)
        base.Fake.answer = REPLY

    def advisor(self, **own):
        config = self.config()
        config["ai"]["advisor"] = {"enabled": True, **own}
        return config

    def test_rules_group_and_order_without_asking_the_model(self):
        groups = engine.view(self.advisor(), context())["groups"]
        ids = [g["id"] for g in groups]
        self.assertEqual("a3:secret", ids[0])
        self.assertIn("a6:sha", ids)
        self.assertEqual(3, len(groups[ids.index("a6:sha")]["repos"]))
        self.assertEqual("now", groups[ids.index("a7:spike")]["severity"])
        self.assertIn("a12:slow", ids)
        self.assertIn("monitor:degraded", ids)
        self.assertEqual([], base.Fake.seen)

    def test_off_by_default_and_a_panel_can_be_left_out(self):
        self.assertFalse(families.default_of("ai.advisor.enabled"))
        config = self.config()
        self.assertEqual([], engine.view(config, context())["groups"])
        ids = [g["id"] for g in engine.current(self.advisor(panels_off=["a6"]), context())]
        self.assertNotIn("a6:sha", ids)

    def test_one_answer_for_one_group_counted_and_reused(self):
        config = self.advisor()
        item = engine.current(config, context())[0]
        ok, record = engine.ask_item(config, item)
        self.assertTrue(ok, record)
        self.assertEqual(("now", "pin the actions"), (record["when"], record["do"]))
        self.assertTrue(engine.ask_item(config, item)[0])
        self.assertEqual((1, 1), (len(base.Fake.seen), engine.load()["calls"]))
        self.assertTrue(engine.vote(config, item["id"], True)["ok"])
        self.assertIn(item["id"], engine.brief_lines())

    def test_the_share_of_the_caps_keeps_room_for_the_red_runs(self):
        config = self.advisor(share_percent=50)
        config["ai"]["daily_limit"] = 2
        groups = engine.current(config, context())
        self.assertTrue(engine.ask_item(config, groups[0])[0])
        self.assertEqual((False, "share"), engine.ask_item(config, groups[1]))

    def test_the_summary_of_the_day_and_asking_by_itself(self):
        config = self.advisor(auto=True, digest=True)
        engine.ai_alerts.update(config, [], now=1000)      # a cycle has written the feed: nothing is red
        done = engine.run_once(config, context())
        self.assertEqual("digest", done[0])
        self.assertEqual(1 + engine.AUTO_PER_CYCLE, len(base.Fake.seen))
        self.assertNotIn("digest", engine.run_once(config, context()))


for name in [n for n in dir(base.Pass) if n.startswith("test_")]:
    setattr(Advisor, name, None)


class Fixes(base.Pass):
    def test_an_alert_already_open_is_analysed_when_it_fails_again(self):
        config, gh = self.config(), base.Gh({1: base.long_log(), 2: base.long_log()})
        ai_alerts.update(config, [base.red("alpha", 1)], now=500)
        self.turn_on(config, gh)
        self.assertEqual([], base.Fake.seen)
        ai_alerts.update(config, [base.red("alpha", 2)], now=2000)
        self.assertEqual(1, len(triage.run_once(config, gh, now=2100)))

    def test_a_provider_that_fails_is_bounded_by_the_caps(self):
        config = self.config(max_per_cycle=1, daily_limit=2)
        gh = base.Gh({i: base.log_of(f"ERROR: thing {chr(65 + i)} is broken") for i in range(1, 7)})
        self.turn_on(config, gh)
        ai_alerts.update(config, [base.red(f"repo{i}", i) for i in range(1, 7)], now=1100)
        refused = mock.patch.object(sentinel_ai, "explain", return_value={"ok": False, "cached": False, "error": "down"})
        with refused as explain:
            for k in range(5):
                triage.run_once(config, gh, now=1200 + k)
        self.assertEqual(2, explain.call_count)

    def test_a_green_run_of_the_same_commit_proposes_nothing(self):
        config, gh = self.config(), base.Gh({1: base.long_log()}, green="a" * 40)
        self.turn_on(config, gh)
        ai_alerts.update(config, [base.red("alpha", 1)], now=1100)
        triage.run_once(config, gh, now=1200)
        ai_alerts.update(config, [], now=1300)
        triage.run_once(config, gh, now=1400)
        self.assertEqual([], triage.load()["proposals"])

    def test_a_green_run_listed_later_still_proposes_the_lesson(self):
        config, gh = self.config(), base.Gh({1: base.long_log()})
        self.turn_on(config, gh)
        ai_alerts.update(config, [base.red("alpha", 1)], now=1100)
        triage.run_once(config, gh, now=1200)
        ai_alerts.update(config, [], now=1300)
        triage.run_once(config, gh, now=1400)
        gh.green = "b" * 40
        triage.run_once(config, gh, now=1400 + triage.LOOK_EVERY)
        self.assertEqual(1, len(triage.load()["proposals"]))

    def test_a_test_that_fails_quoting_a_refused_connection_is_still_analysed(self):
        config, gh = self.config(), base.Gh({1: base.log_of("FAILED test_client: AssertionError: expected the message 'connection refused' to be shown")})
        self.turn_on(config, gh)
        ai_alerts.update(config, [base.red("alpha", 1)], now=1100)
        self.assertEqual(1, len(triage.run_once(config, gh, now=1200)))

    def test_a_job_no_runner_took_is_the_platform(self):
        jobs = json.dumps({"jobs": [{"name": "ios", "conclusion": "cancelled", "runner_name": "", "steps": []}, {"name": "ok", "conclusion": "success", "runner_name": "r", "steps": [{}]}]})
        found = ai_alerts.diagnose("o", "r", "https://github.com/o/r/actions/runs/7", lambda args, timeout=60: (0, jobs if args[0] == "api" else "", ""))
        self.assertEqual("transient", ai_alerts.classify("failure", "\n".join(found["lines"]))[0])

    def test_asking_the_model_over_mcp_needs_a_flag(self):
        self.assertNotIn("ai_explain", [t["name"] for t in mcp_server.listed_tools({}, False)])
        self.assertIn("ai_explain", [t["name"] for t in mcp_server.listed_tools({}, False, True)])
        with self.assertRaises(ValueError):
            mcp_server.call("ai_explain", {"repo": "alpha", "run": 1}, {})

    def test_the_monitor_of_an_account_ends_with_its_supervisor(self):
        parent = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        self.addCleanup(parent.kill)
        ended = threading.Event()
        with mock.patch.dict(os.environ, {account_child.SUPERVISOR_PID_ENV: str(parent.pid)}), mock.patch.object(account_child, "_wait_for", lambda pid: parent.wait() is not None), \
                mock.patch.object(account_child.os, "_exit", lambda code: ended.set()):
            account_child.follow_supervisor()
            parent.kill()
            self.assertTrue(ended.wait(10))


for name in [n for n in dir(base.Pass) if n.startswith("test_") and n not in vars(Fixes)]:
    setattr(Fixes, name, None)

if __name__ == "__main__":
    unittest.main()
