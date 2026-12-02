# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""More noise out of the alerts: the streak of a red workflow counts failing commits, not runs (`ci.streak_by_commit`); the brief can leave out repositories by prefix (`ai_alerts.brief_skip_prefixes`)
and the gate does not repeat the same brief at every message (`ai_alerts.client_hook.repeat_minutes`); the card of hygiene carries the exact call for the pinning to a full commit; a 403 that says a
feature is disabled is "off", not a missing permission."""
import datetime
import json
import sys
import tempfile
import unittest
from pathlib import Path

import _testenv  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from github_actions_monitor.data_pipeline import redrule  # noqa: E402
from github_actions_monitor.integrations import ai_alerts, ai_hook  # noqa: E402
from github_actions_monitor.sentinels import sentinel_panels, sentinel_security  # noqa: E402

NOW = 1_800_000_000.0


def stamp(minutes_ago):
    return datetime.datetime.fromtimestamp(NOW - minutes_ago * 60, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(n, minutes_ago, conclusion="failure", event="push", sha=None):
    return {"repo": "demo", "id": n, "name": "ci", "path": "ci.yml", "branch": "main", "event": event, "fork": False, "status": "completed", "conclusion": conclusion, "started": stamp(minutes_ago),
            "url": f"https://x/{n}", "sha": sha or f"sha{n}", "attempt": 1}


def streak(runs, **policy):
    use = {**redrule.POLICY, **policy}
    found = redrule.classify(runs, "main", now=NOW, policy=use)["red"]
    return found[0] if found else None


class TheStreak(unittest.TestCase):
    def test_a_rerun_of_the_same_commit_does_not_add(self):
        runs = [run(1, 50, "success"), run(2, 40, sha="aaa"), run(3, 30, sha="aaa"), run(4, 20, sha="aaa")]
        self.assertEqual(streak(runs)["streak"], 1)
        self.assertEqual(streak(runs, streak_by_commit=False)["streak"], 3)

    def test_a_manual_run_is_not_counted_and_is_said(self):
        runs = [run(1, 50, "success"), run(2, 40, sha="a"), run(3, 30, event="workflow_dispatch", sha="a"), run(4, 20, sha="b"), run(5, 10, event="workflow_dispatch", sha="b")]
        item = streak(runs)
        self.assertEqual((item["streak"], item["manual"]), (2, 2))
        self.assertEqual(redrule.row_of("demo", item)["manual_runs"], 2)
        cause = ai_alerts.build_alert({"repo": "demo", "workflow": "ci", "conclusion": "failure", "streak": 2, "manual_runs": 2, "since": None, "url": ""}, None)["cause"]
        self.assertIn("2 run(s) started by hand", cause)

    def test_only_manual_failures_are_one(self):
        self.assertEqual(streak([run(1, 20, "success"), run(2, 10, event="workflow_dispatch")])["streak"], 1)

    def test_different_commits_still_add_up(self):
        runs = [run(i, 60 - i * 5) for i in range(1, 5)]
        self.assertEqual(streak(runs)["streak"], 4)


def alert(repo, state="open"):
    return {"id": repo, "repo": repo, "workflow": "ci", "severity": "high", "class": "real", "state": state, "conclusion": "failure", "streak": 1, "cause": "c", "action": "a", "url": "", "origin": None}


class TheBrief(unittest.TestCase):
    def test_prefixes_leave_repositories_out_and_say_how_many(self):
        text = ai_alerts.brief([alert("ARMOR-X"), alert("EH3D-Y"), alert("eh3d-z")], 5000, NOW, skip=["EH3D-"])
        self.assertIn("ARMOR-X", text)
        self.assertNotIn("EH3D-Y", text)
        self.assertIn("1 real alert(s) open", text)
        self.assertIn("2 of other repositories left out", text)

    def test_without_prefixes_nothing_changes(self):
        text = ai_alerts.brief([alert("ARMOR-X"), alert("EH3D-Y")], 5000, NOW)
        self.assertIn("EH3D-Y", text)
        self.assertNotIn("left out", text)

    def test_the_setting_is_read_and_cleaned(self):
        self.assertEqual(ai_alerts.settings({})["brief_skip_prefixes"], [])
        got = ai_alerts.settings({"ai_alerts": {"brief_skip_prefixes": ["EH3D-", 5, "", "x" * 200]}})["brief_skip_prefixes"]
        self.assertEqual(got, ["EH3D-"])


class TheGate(unittest.TestCase):
    def test_the_same_alerts_are_not_said_twice_in_a_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertFalse(ai_hook.repeated(folder, "alerts", 30, NOW))
            self.assertTrue(ai_hook.repeated(folder, "alerts", 30, NOW + 60))
            self.assertFalse(ai_hook.repeated(folder, "other alerts", 30, NOW + 120))
            self.assertFalse(ai_hook.repeated(folder, "other alerts", 30, NOW + 120 + 31 * 60))

    def test_zero_minutes_is_always(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(ai_hook.repeated(Path(tmp), "a", 0, NOW))
            self.assertFalse(ai_hook.repeated(Path(tmp), "a", 0, NOW + 1))

    def test_a_prompt_event_is_silent_when_nothing_changed_and_a_start_is_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            brief = Path(tmp) / "ALERTS_BRIEF.md"
            brief.write_text(f"# CI alerts\n\n1 real alert(s) open.\nupdated_epoch: {int(NOW)}\n\n- [high/real] ARMOR-X / ci: failure x1 - c. Next: a. https://github.com/o/ARMOR-X\n", encoding="utf-8")
            config = Path(tmp) / "cfg.json"
            config.write_text(json.dumps({"ai_alerts": {"folder": tmp}}), encoding="utf-8")
            args = ["--config", str(config)]
            first = ai_hook.run(["prompt", *args], json.dumps({"hook_event_name": "UserPromptSubmit"}), now=NOW + 5)
            second = ai_hook.run(["prompt", *args], json.dumps({"hook_event_name": "UserPromptSubmit"}), now=NOW + 65)
            start = ai_hook.run(["start", *args], json.dumps({"hook_event_name": "SessionStart"}), now=NOW + 70)
            self.assertIn("ARMOR-X", first)
            self.assertEqual(second, "")
            self.assertIn("ARMOR-X", start)


class TheCard(unittest.TestCase):
    def test_the_hygiene_card_carries_the_call_and_the_owner_decision(self):
        def t(key, **kw):
            return key + " " + " ".join(f"{k}={v}" for k, v in sorted(kw.items()))
        rows, _ = sentinel_panels._a6({"rows": [{"repo": "R", "problems": [{"code": "sha", "text": "no sha pinning"}]}, {"repo": "S", "problems": [{"code": "file", "text": "no LICENSE"}]}]}, "me", t)
        self.assertIn("ui.a6_sha_fix owner=me repo=R", rows[0]["text"])
        self.assertNotIn("a6_sha_fix", rows[1]["text"])


class TheDisabledFeature(unittest.TestCase):
    def test_a_403_that_says_disabled_is_off_and_a_real_403_is_permission(self):
        why = sentinel_security.why_of
        self.assertEqual(why(403, "Dependabot alerts are disabled for this repository."), "off")
        self.assertEqual(why(403, "Resource not accessible by personal access token"), "permission")
        self.assertEqual(why(404, "Not Found"), "off")
        self.assertEqual(why(403, "Upgrade to GitHub Pro to use this"), "plan")


if __name__ == "__main__":
    unittest.main()
