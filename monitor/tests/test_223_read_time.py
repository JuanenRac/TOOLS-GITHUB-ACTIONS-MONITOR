# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The cards of the Sentinel say when their figure was last read, a reading that failed does not look fresh, and a repository with a finding that was pushed after its last reading is read again
in the next turn (`sentinel.recheck_on_change`, `sentinel.recheck_min_seconds`)."""
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.sentinels import sentinel_local as sl, sentinel_panels  # noqa: E402


def iso(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Pure(unittest.TestCase):
    def test_the_read_time_prefers_the_good_reading(self):
        self.assertEqual(sl.read_iso({"at": 1_800_000_900, "read_at": 1_800_000_000}), iso(1_800_000_000))
        self.assertEqual(sl.read_iso({"at": 1_800_000_000}), iso(1_800_000_000))
        for bad in (None, {}, {"at": 0}, {"at": True}, {"at": "x"}):
            self.assertIsNone(sl.read_iso(bad))

    def test_a_push_after_the_reading_is_a_change_but_not_twice_in_the_gap(self):
        read = 1_800_000_000.0
        info = {"pushed": iso(read + 60)}
        entry = {"at": read, "read_at": read}
        self.assertTrue(sl.changed_since_read(info, entry, read + 300, 120))
        self.assertFalse(sl.changed_since_read(info, entry, read + 90, 120))      # too soon after the last try
        self.assertFalse(sl.changed_since_read({"pushed": iso(read - 60)}, entry, read + 300, 120))      # pushed before it was read
        self.assertFalse(sl.changed_since_read({}, entry, read + 300, 120))
        self.assertFalse(sl.changed_since_read(info, {}, read + 300, 120))

    def test_a_failed_try_still_counts_as_a_try_for_the_gap(self):
        read = 1_800_000_000.0
        entry = {"at": read + 200, "read_at": read}      # tried again at +200 and failed: the figure is still the one of `read`
        self.assertFalse(sl.changed_since_read({"pushed": iso(read + 60)}, entry, read + 250, 120))
        self.assertTrue(sl.changed_since_read({"pushed": iso(read + 60)}, entry, read + 400, 120))

    def test_the_settings_are_checked(self):
        cfg = sl.sentinel_config({"sentinel": {"recheck_on_change": "yes", "recheck_min_seconds": 5}})
        self.assertIs(cfg["recheck_on_change"], True)
        self.assertEqual(cfg["recheck_min_seconds"], 120)
        cfg = sl.sentinel_config({"sentinel": {"recheck_on_change": False, "recheck_min_seconds": 600}})
        self.assertIs(cfg["recheck_on_change"], False)
        self.assertEqual(cfg["recheck_min_seconds"], 600)


class Reads(unittest.TestCase):
    def sentinel(self, gh, extra=None):
        ctx = {"gh": gh, "repos_fn": lambda: ["demo"], "runs_fn": lambda: {"demo": {"runs": []}},
               "data_fn": lambda: {"rate": {"remaining": 5000, "limit": 5000}, "active": [], "issues": []}, "eco_fn": lambda r: "main"}
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, value in (("CACHE_FILE", Path(tmp.name) / "c.json"), ("HISTORY_FILE", Path(tmp.name) / "h.json")):
            patcher = mock.patch.object(sl, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        s = sl.Sentinel(ctx, {"sentinel": extra or {}})
        s.repo_info = {"demo": {"branch": "main", "pushed": iso(time.time() - 7200)}}
        return s

    def test_a_failed_reading_keeps_the_old_figure_with_the_old_time(self):
        def gh(*args, **kw):
            raise RuntimeError("HTTP 502 bad gateway")
        s = self.sentinel(gh)
        before = time.time() - 5000
        s.alerts["demo"] = {"at": before, "read_at": before, "codeql": [{"severity": "high"}], "secret": 2, "note": ""}
        _, res = s._fetch_alerts("demo")
        self.assertEqual(res["codeql"], [{"severity": "high"}])
        self.assertEqual(res["secret"], 2)
        self.assertEqual(res["read_at"], before)      # the figure is the old one and says so
        self.assertAlmostEqual(time.time() - res["at"], 900 - 300, delta=5)      # a repository with an alert is read every 15 minutes: tried again in five, not in fifteen
        s.alerts["demo"] = res
        self.assertEqual(sl.read_iso(res), iso(before))

    def test_a_good_reading_sets_both_times(self):
        s = self.sentinel(lambda *a, **k: [])
        _, res = s._fetch_alerts("demo")
        self.assertEqual(res["read_at"], res["at"])
        self.assertEqual(res["codeql"], [])

    def test_the_permissions_that_failed_keep_the_time_of_the_good_ones(self):
        def gh(*args, **kw):
            raise RuntimeError("HTTP 502 bad gateway")
        s = self.sentinel(gh)
        before = time.time() - 9000
        s.perms["demo"] = {"at": before, "sha_pinning_required": False}
        _, res = s._fetch_perms("demo")
        self.assertEqual(res["read_at"], before)
        self.assertEqual(res["sha_pinning_required"], False)

    def test_the_reading_of_the_permissions_says_whether_actions_are_switched_on(self):
        def gh(*args, **kw):
            path = args[1] if args and args[0] == "api" else ""
            if path.endswith("/actions/permissions"):
                return {"enabled": False, "sha_pinning_required": False}
            return {"workflows": []}
        _, res = self.sentinel(gh)._fetch_perms("demo")
        self.assertIs(res["enabled"], False)
        self.assertFalse(sl.perms_flawed(res))

    def test_a_failed_read_of_a_flawed_repository_is_not_due_at_once(self):
        def gh(*args, **kw):
            raise RuntimeError("HTTP 502 bad gateway")
        s = self.sentinel(gh)
        now = time.time()
        s.perms["demo"] = {"at": now - 4000, "read_at": now - 4000, "sha_pinning_required": False}
        _, res = s._fetch_perms("demo")
        s.perms["demo"] = res
        self.assertEqual(s._perms_due(), [])      # its own timer (30 minutes) minus ten: not in the next turn
        res["at"] -= 1300
        self.assertEqual(s._perms_due(), ["demo"])

    def test_a_push_makes_a_repository_with_an_alert_due_at_once(self):
        s = self.sentinel(lambda *a, **k: [])
        now = time.time()
        s.repo_info["demo"]["pushed"] = iso(now - 400)
        s.alerts["demo"] = {"at": now - 600, "read_at": now - 600, "codeql": [{"severity": "high"}], "secret": 0}
        self.assertEqual(s._alerts_due(), ["demo"])      # read 10 minutes ago, hot timer is 15: due because of the push
        s.cfg["recheck_on_change"] = False
        self.assertEqual(s._alerts_due(), [])
        s.cfg["recheck_on_change"] = True
        s.alerts["demo"]["codeql"] = []      # nothing to fix: the timer rules
        self.assertEqual(s._alerts_due(), [])

    def test_a_push_makes_a_flawed_setting_due_at_once(self):
        s = self.sentinel(lambda *a, **k: [])
        now = time.time()
        s.repo_info["demo"]["pushed"] = iso(now - 400)
        s.perms["demo"] = {"at": now - 600, "read_at": now - 600, "sha_pinning_required": False}
        self.assertEqual(s._perms_due(), ["demo"])
        s.perms["demo"]["sha_pinning_required"] = True
        self.assertEqual(s._perms_due(), [])


class TheCards(unittest.TestCase):
    def test_the_rows_carry_the_time_but_the_text_does_not_change(self):
        t = lambda key, **kw: key  # noqa: E731
        snap = {"enabled": True, "a3": {"rows": [{"repo": "demo", "codeql": 1, "dependabot": 0, "secret": 0, "sev": {}, "read_at": "2026-12-01T10:00:00Z"}], "level": "warn", "codeql": []},
                "a6": {"rows": [{"repo": "demo", "problems": [{"code": "label", "text": "no label"}], "read_at": "2026-12-01T11:00:00Z"}], "level": "warn"}}
        out = {p["id"]: p for p in sentinel_panels.panels(snap, t, owner="o")}
        self.assertEqual(out["a3"]["rows"][0]["read_at"], "2026-12-01T10:00:00Z")
        self.assertEqual(out["a6"]["rows"][0]["read_at"], "2026-12-01T11:00:00Z")
        brief = sentinel_panels.brief_section(list(out.values()))
        self.assertNotIn("2026-12-01", brief)      # the brief keeps its hash between readings


if __name__ == "__main__":
    unittest.main()
