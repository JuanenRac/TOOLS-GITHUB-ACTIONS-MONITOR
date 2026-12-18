# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A run that GitHub lost: still "queued" after hours, with no job at all, while a later run of the same workflow on the same branch finished well (GitHub may refuse to cancel or delete it).
It is not a stuck build. A run that is really stuck (it has jobs, or nothing green came after it, or its jobs cannot be read) keeps warning."""
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor import i18n  # noqa: E402
from github_actions_monitor.app import actions_monitor as am, surface  # noqa: E402
from github_actions_monitor.data_pipeline import stuckrule  # noqa: E402
from github_actions_monitor.sentinels import sentinel_ci, sentinel_local  # noqa: E402

NOW = 1_800_000_000.0
HOUR = 3600


def stamp(hours_ago):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - hours_ago * HOUR))


def run(ident, hours, status="queued", conclusion=None, **more):
    row = {"id": ident, "repo": "demo", "name": "nightly", "status": status, "conclusion": conclusion, "event": "workflow_dispatch", "branch": "main", "sha": "abc", "actor": "x",
           "url": f"https://x/{ident}", "seconds": int(hours * HOUR), "started": stamp(hours), "path": "nightly.yml", "attempt": 1}
    row.update(more)
    return row


def lost(**more):
    return run(100, 9, **more)


def later_green(**more):
    return run(200, 1, "completed", "success", **more)


class TheRule(unittest.TestCase):
    def test_a_later_green_run_of_the_same_workflow_and_branch_overtakes_a_queued_one(self):
        self.assertTrue(stuckrule.overtaken(lost(), [lost(), later_green()]))

    def test_nothing_else_overtakes(self):
        for other in (run(200, 1, "completed", "failure"), run(200, 1, "in_progress"), run(50, 12, "completed", "success"), later_green(branch="other"),
                      later_green(path="ci.yml"), later_green(repo="else")):
            self.assertFalse(stuckrule.overtaken(lost(), [other]), other)

    def test_only_a_queued_first_attempt_can_be_lost(self):
        for mine in (lost(status="pending"), lost(status="in_progress"), lost(attempt=2)):
            self.assertFalse(stuckrule.overtaken(mine, [later_green()]), mine)


class TheMonitor(unittest.TestCase):
    def build(self, runs, jobs=0, ghost_enabled=True):
        saved = (dict(am.RUN_CACHE), am.LITE["on"], dict(am.ISSUE_CACHE), set(am.PHANTOMS))
        am.RUN_CACHE.clear()
        am.RUN_CACHE["demo"] = {"runs": runs, "at": 0, "error": None}
        am.PHANTOMS.clear()
        am.LITE["on"] = False
        am.ISSUE_CACHE.update({"items": [], "at": NOW, "busy": False})
        config = {"stuck_minutes": 60, "issues_refresh_seconds": 10 ** 6, "mode": "normal", "min_rate_remaining": 100, "refresh_seconds": 60, "max_workers": 1, "runs_per_repo": 30,
                  "ci": {"stuck": {"ghost_enabled": ghost_enabled}}}

        def answer(*args, **_more):
            if jobs is not None and "/jobs?per_page=1" in str(args[-1]):
                return {"total_count": jobs, "jobs": []}
            raise RuntimeError("offline")
        try:
            with mock.patch.object(am, "gh", side_effect=answer), mock.patch.object(am, "run_jobs", return_value=[]), mock.patch("time.time", return_value=NOW):
                with mock.patch.object(am, "open_issues", side_effect=lambda *a, **k: threading.Event().set() or []):
                    return am.build(config, ["demo"], NOW, 0, False, "")
        finally:
            am.RUN_CACHE.clear()
            am.RUN_CACHE.update(saved[0])
            am.LITE["on"] = saved[1]
            am.ISSUE_CACHE.update(saved[2])
            am.PHANTOMS.clear()
            am.PHANTOMS.update(saved[3])

    def test_a_run_lost_by_github_is_set_apart_and_not_stuck(self):
        data = self.build([later_green(), lost()])
        self.assertEqual(data["active"], [])
        self.assertEqual((data["figures"]["queued"], data["figures"]["phantom"], data["figures"]["ghost"]), (0, 1, 0))
        self.assertEqual([(g["id"], g["phantom"]) for g in data["ghosts"]], [(100, True)])

    def assert_still_stuck(self, data):
        self.assertEqual([(r["id"], r["stuck"]) for r in data["active"]], [(100, True)])
        self.assertEqual((data["figures"]["phantom"], data["ghosts"]), (0, []))

    def test_a_run_with_jobs_is_still_stuck(self):
        self.assert_still_stuck(self.build([later_green(), lost()], jobs=1))

    def test_a_run_without_a_later_green_one_is_still_stuck(self):
        self.assert_still_stuck(self.build([run(200, 1, "completed", "failure"), lost()]))

    def test_jobs_that_cannot_be_read_do_not_hide_a_stuck_run(self):
        self.assert_still_stuck(self.build([later_green(), lost()], jobs=None))

    def test_the_switch_of_the_ghost_runs_turns_it_off(self):
        self.assert_still_stuck(self.build([later_green(), lost()], ghost_enabled=False))

    def test_it_is_not_counted_as_stuck_concurrency(self):
        waiting = [lost(stuck_reason="phantom"), lost(stuck_reason="phantom", id=101)]
        with mock.patch("time.time", return_value=NOW):
            self.assertEqual(surface.stuck_groups(waiting, 60, surface.parse_time(stamp(0))), [])


class TheNotice(unittest.TestCase):
    SNAP = {"enabled": True, "generated": "2030-01-01T00:00:00Z", "loading": "", "level": "ok", "errors": [], "a2": {"red": []}, "a5": {"pending_sign": []}, "totals": {},
            "a1": {"stuck": [], "ghost_days": 7, "ghosts": [{"repo": "demo", "id": 100, "url": "https://x/100", "since": "2027-01-01T00:00:00Z", "phantom": True}]}}

    def test_only_an_information_notice_with_its_own_words(self):
        from test_171 import ctx_stub
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(sentinel_local, "CACHE_FILE", Path(tmp) / "c.json"), mock.patch.object(sentinel_local, "HISTORY_FILE", Path(tmp) / "h.json"):
            ci = sentinel_ci.SentinelCI(ctx_stub(), {})
            ci.core.last_snap = self.SNAP
            alerts = ci.get_alerts()
            with i18n.use_language("es"):
                spanish = ci.get_alerts()[0]["title"]
        self.assertEqual([(a["code"], a["level"], a["repo"]) for a in alerts], [("ci.ghost_queue", "info", "demo")])
        self.assertNotIn("days", alerts[0]["title"])
        self.assertIn("GitHub perdi", spanish)


if __name__ == "__main__":
    unittest.main()
