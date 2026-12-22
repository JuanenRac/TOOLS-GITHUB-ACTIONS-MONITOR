# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A queued run GitHub cannot cancel can be set aside; the brief and the hook never mix other notices with the real reds; the feed can be asked for some repositories only; hygiene leaves out
repositories or checks; a cut connection is not counted as a failure of the monitor."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from github_actions_monitor.app import actions_monitor, degraded  # noqa: E402
from github_actions_monitor.data_pipeline import run_dismiss  # noqa: E402
from github_actions_monitor.integrations import ai_alerts, ai_hook  # noqa: E402
from github_actions_monitor.sentinels import sentinel_local  # noqa: E402

NOW = 1_800_000_000.0


def queued(ident=7, **extra):
    return {"repo": "demo", "id": ident, "name": "ci", "status": "queued", "stuck": True, "stuck_reason": "queue", "jobs": [], **extra}


def alert(repo, klass, state="open", workflow="ci"):
    return {"id": f"{repo}/{workflow}", "repo": repo, "workflow": workflow, "class": klass, "severity": "high" if klass == "real" else "warn", "state": state, "conclusion": "failure", "streak": 1,
            "cause": "c", "action": "a", "url": "https://github.com/o/r/actions/runs/1", "origin": None}


class LostRuns(unittest.TestCase):
    def setUp(self):
        actions_monitor.LOST.clear()
        self.addCleanup(run_dismiss.restore, "demo", 7)

    def test_a_stuck_queued_run_without_jobs_is_marked_and_asked_once(self):
        with mock.patch.object(actions_monitor, "has_no_jobs", return_value=True) as asked:
            for _ in range(2):
                run = queued()
                actions_monitor.mark_lost([run], False)
        self.assertTrue(run["no_jobs"])
        self.assertTrue(run["stuck"], "nothing is set aside by itself")
        self.assertEqual(asked.call_count, 1)

    def test_a_run_with_a_job_is_not_marked(self):
        run = queued()
        with mock.patch.object(actions_monitor, "has_no_jobs", return_value=False):
            actions_monitor.mark_lost([run], False)
        self.assertNotIn("no_jobs", run)

    def test_a_run_set_aside_is_no_longer_stuck(self):
        self.assertTrue(run_dismiss.dismiss("demo", 7, "me", "lost", 30)[0])
        run = queued()
        actions_monitor.mark_lost([run], False)
        self.assertFalse(run["stuck"])
        self.assertEqual(run["stuck_reason"], "set_aside")


class TheBrief(unittest.TestCase):
    ROWS = [alert("ARMOR-A", "real"), alert("A12", "watch"), alert("URTC-B", "transient"), alert("URTC-C", "real", "acknowledged")]

    def test_the_other_notices_are_apart(self):
        text = ai_alerts.brief(self.ROWS, 4000, NOW)
        top, _, rest = text.partition("Not counted as real reds")
        self.assertIn("1 real alert(s) open", top)
        self.assertIn("ARMOR-A", top)
        for name in ("A12", "URTC-B", "URTC-C"):
            self.assertNotIn(name + " /", top)
            self.assertIn(name + " /", rest)

    def test_the_hook_hands_only_the_real_reds(self):
        lines = [line for line in ai_alerts.brief(self.ROWS, 4000, NOW).splitlines() if line.startswith("- ")]
        kept = ai_hook.closed_lines(lines)
        self.assertEqual(len(kept), 1)
        self.assertIn("ARMOR-A", kept[0])

    def test_only_some_repositories(self):
        sections = "## What to do now\n\n- alerts.unresolved: 2\n  - ARMOR-A: x\n  - URTC-B: y\n"
        text = ai_alerts.brief(self.ROWS, 4000, NOW, sections=sections, only=["urtc-"])
        self.assertNotIn("ARMOR-A", text)
        self.assertIn("URTC-B", text)
        self.assertIn("left out by the repository filter", text)
        self.assertEqual(ai_alerts.prefixes_of("URTC-, a b,../x,ARMOR"), ["URTC-", "ARMOR"])

    def test_the_setting_is_read(self):
        self.assertEqual(ai_alerts.settings({"ai_alerts": {"brief_only_prefixes": ["URTC"]}})["brief_only_prefixes"], ["URTC"])
        self.assertEqual(ai_alerts.settings({})["brief_only_prefixes"], [])


class Hygiene(unittest.TestCase):
    def test_exclusions_by_name_visibility_and_check(self):
        hyg = sentinel_local.hygiene_settings({"sentinel": {"hygiene": {"exclude": ["*-CORPUS-CI", "private=label+file", "bad entry", "x=nothing"]}}})
        self.assertEqual(hyg["exclude"], ["*-CORPUS-CI", "private=label+file"])
        self.assertEqual(sentinel_local.excluded_checks(hyg, "PRIVATE-CORPUS-CI", None), set(sentinel_local.HYGIENE_CODES))
        self.assertEqual(sentinel_local.excluded_checks(hyg, "tool", True), {"label", "file"})
        self.assertEqual(sentinel_local.excluded_checks(hyg, "tool", False), set())
        self.assertEqual(sentinel_local.excluded_checks(hyg, "tool", None), set())

    def test_nothing_is_left_out_by_default(self):
        self.assertEqual(sentinel_local.hygiene_settings({})["exclude"], [])


class CutConnection(unittest.TestCase):
    def setUp(self):
        degraded.reset()
        self.addCleanup(degraded.reset)

    def test_it_is_counted_apart(self):
        for text in ("<urlopen error [Errno 11001] getaddrinfo failed>", "<urlopen error [WinError 10051] x>", "Remote end closed connection without response", "timeout"):
            degraded.note("github_app.other", RuntimeError(text))
        degraded.note("loop.extra", KeyError("what"))
        seen = degraded.snapshot()
        self.assertEqual((seen["total"], seen["passing"]), (1, 4))
        self.assertEqual(seen["origins"], {"loop.extra": 1})

    def test_it_still_warns_when_it_keeps_coming_back(self):
        for _ in range(3):
            degraded.note("reports.cycle", RuntimeError("timeout"))
        self.assertEqual([row["origin"] for row in degraded.repeated(3)], ["reports.cycle"])


if __name__ == "__main__":
    unittest.main()
