# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A repository with an open finding does not wait behind the queue of all the others: it is asked first, again in the first turn after a start, and before the slow stages of a tick. A figure that could
not be read for long says when it was read. The CHANGELOG scan of an unchanged clone runs no git command."""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.sentinels import sentinel_local as sl, sentinel_panels  # noqa: E402


class Queue(unittest.TestCase):
    def sentinel(self, stored=None):
        ctx = {"gh": lambda *a, **k: [], "repos_fn": lambda: ["a", "b"], "runs_fn": dict, "data_fn": lambda: {"rate": {"remaining": 5000, "limit": 5000}}, "eco_fn": lambda r: "main"}
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, value in (("CACHE_FILE", Path(tmp.name) / "c.json"), ("HISTORY_FILE", Path(tmp.name) / "h.json")):
            patcher = mock.patch.object(sl, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        if stored:
            (Path(tmp.name) / "c.json").write_text(json.dumps({"saved": time.time(), "alerts": stored, "repo_info": {r: {} for r in stored}}), encoding="utf-8")
        return sl.Sentinel(ctx, {})

    def test_a_finding_goes_before_older_readings_and_repositories_never_read(self):
        s = self.sentinel()
        now = time.time()
        s.repo_info = {"clean": {}, "found": {}, "new": {}}
        s.alerts = {"clean": {"at": now - 9000, "codeql": []}, "found": {"at": now - 4000, "codeql": [{"number": 1}]}}
        self.assertEqual(s._alerts_due(), ["found", "new", "clean"])

    def test_a_finding_kept_from_the_last_run_is_due_at_once(self):
        now = time.time()
        s = self.sentinel({"a": {"at": now - 10, "codeql": [{"number": 1}], "secret": 0}, "b": {"at": now - 10, "codeql": [], "secret": 0}})
        self.assertEqual(s._alerts_due(), ["a"])
        self.assertAlmostEqual(s.alerts["a"]["read_at"], now - 10, delta=1)      # the figure keeps the time it was really read

    def test_findings_are_read_before_the_listing(self):
        s = self.sentinel({"a": {"at": time.time(), "codeql": [{"number": 1}], "secret": 0}})
        order = []
        s.refresh_graphql = lambda: order.append("graphql")
        s._fetch_alerts = lambda repo: order.append(repo) or (repo, {"at": time.time(), "codeql": [], "secret": 0})
        for name in ("_org_files_tick", "_surface_tick", "_lint_remote_tick", "_a2_resolve_tick", "_workflow_marks_tick", "_upstream_tick", "_failed_jobs_tick", "_sign_probe_tick"):
            setattr(s, name, lambda: False)
        s._perms_due = lambda: []
        s._persist = lambda: None
        s._tick_stages()
        self.assertEqual(order[:2], ["a", "graphql"])
        self.assertEqual(s.alerts["a"]["codeql"], [])

    def test_an_old_figure_says_when_it_was_read(self):
        words = lambda key, **kw: f"{key}:{kw}"
        row = {"repo": "a", "codeql": 1, "dependabot": 0, "secret": 0, "read_at": "2030-01-02T10:08:57Z"}
        fresh = sentinel_panels._a3({"rows": [dict(row)]}, "o", words)[0][0]["text"]
        old = sentinel_panels._a3({"rows": [dict(row, stale=True)]}, "o", words)[0][0]["text"]
        self.assertNotIn("ui.a3_stale", fresh)
        self.assertIn("2030-01-02 10:08 UTC", old)


class Scan(unittest.TestCase):
    def test_an_unchanged_clone_is_not_read_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "demo" / ".git").mkdir(parents=True)
            s = sl.Sentinel.__new__(sl.Sentinel)
            s.repo_info, s.errors, s.changelog_cache, s.cfg = {"demo": {}}, {}, {}, {"workers": 4}
            s.lock, s.ok, s.error = mock.MagicMock(), lambda *a: None, lambda section, e: self.fail(e)
            reads = []
            with mock.patch.object(sl, "GITHUB_DIR", Path(tmp)), mock.patch.object(sl.toolconfig, "is_ours", return_value=True), \
                    mock.patch.object(sl.mainsource, "_remote_signature", return_value=("ref",)), mock.patch.object(sl.mainsource, "behind_note", return_value=""), \
                    mock.patch.object(sl.mainsource, "read_changelog", side_effect=lambda c: reads.append(c) or ("## [Unreleased]\n- x\n", "")), \
                    mock.patch.object(sl.readiness, "local_version", return_value="1.0.0"):
                s._scan_changelogs()
                s._scan_changelogs()
            self.assertEqual((len(reads), s.unreleased, s.local_versions), (1, {"demo": 1}, {"demo": "1.0.0"}))


if __name__ == "__main__":
    unittest.main()
