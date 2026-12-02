# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The "check now" of the Security panel: only the repositories with an open alert are read again, within the limits of a round, and the time of the data is told."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.sentinels import sentinel_security  # noqa: E402

NOW = 1780000000.0


class CheckNow(unittest.TestCase):
    def make(self, remaining=5000, **cfg):
        ctx = {"repos_fn": lambda: ["a", "b", "c"], "data_fn": lambda: {"rate": {"remaining": remaining}}}
        sentinel = sentinel_security.SentinelSecurity(ctx, {"sentinels": {"security": {"enabled": True, **cfg}}})
        sentinel.state = {"per_repo": {r: {"scanned": NOW - 100 - n} for n, r in enumerate("abc")}, "alerts": {"1": {"repo": "a", "level": "error"}, "2": {"repo": "c", "level": "warn"}}, "last_full_scan": None}
        self.read = []

        def scan(repo, now):
            self.read.append(repo)
            sentinel.state["per_repo"][repo]["scanned"] = now
        sentinel.scan, sentinel.persist = scan, lambda: None
        return sentinel

    def test_only_the_repositories_with_an_open_alert_are_read_the_oldest_first(self):
        sentinel = self.make()
        before = sentinel.alerts_read_at()
        answer = sentinel.check_open(NOW)
        self.assertEqual(self.read, ["c", "a"])
        self.assertEqual((answer["ok"], answer["repos"], answer["failed"], answer["left"]), (True, 2, 0, 0))
        self.assertEqual(answer["at"], sentinel_security.stamp(NOW))
        self.assertNotEqual(before, answer["at"])

    def test_the_limits(self):
        sentinel = self.make(max_repos_per_tick=1)
        self.assertEqual(sentinel.check_open(NOW)["left"], 1)
        self.assertEqual(sentinel.check_open(NOW + 5)["status"], "wait")
        with sentinel.round_lock:
            self.assertEqual(sentinel.check_open(NOW + 60)["status"], "busy")
        self.assertEqual(self.make(remaining=10).check_open(NOW)["status"], "quota")
        self.assertEqual(self.read, [])


if __name__ == "__main__":
    unittest.main()
