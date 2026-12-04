# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Failures seen on a monitor that runs all day: a brief that broke on a kind of failure without a lesson, an impossible share of 304 after a restart, a cache file rewritten in every cycle,
temporary files left behind and failures listed for branches that no longer exist."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from github_actions_monitor.data_pipeline import etagcache, gonebranch, signals      # noqa: E402
from github_actions_monitor.integrations import lessons      # noqa: E402
from github_actions_monitor.security import private_io      # noqa: E402


def answer(tag='"a"', body=None):
    def run(args):
        if any(a.startswith("If-None-Match") for a in args):
            return 1, "HTTP/2 304\n\n", "gh: HTTP 304"
        return 0, f"HTTP/2 200\netag: {tag}\n\n" + json.dumps(body or {"n": 1}), ""
    return run


class LessonWithoutTextT(unittest.TestCase):
    def test_a_category_without_a_lesson_is_listed_instead_of_breaking_the_brief(self):
        row = {"category": "something_new", "n7": 3, "trend": "new", "lesson": None, "guard": "", "recurring": True}
        lines = lessons._lesson_lines(row)
        self.assertEqual(len(lines), 1)
        self.assertIn("something_new", lines[0])
        self.assertIn(lessons.NO_LESSON, lines[0])


class EtagShareT(unittest.TestCase):
    def test_the_share_of_304_counts_only_this_process(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cache.json"
            path.write_text(json.dumps({"saved": 5000, "entries": {}}), encoding="utf-8")
            cache = etagcache.EtagCache(path=path)
            cache.fetch("repos/o/r/x", answer())
            cache.fetch("repos/o/r/x", answer())
            stats = cache.stats()
            self.assertEqual((stats["calls"], stats["saved_run"], stats["saved"]), (2, 1, 5001))
            self.assertEqual(stats["hit_pct"], 50.0)
            self.assertIn("50.0% of 2 calls", signals.etag_health_signal(stats)["summary"])

    def test_the_file_is_not_written_again_before_its_time(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cache.json"
            cache = etagcache.EtagCache(path=path, save_every=600)
            cache.fetch("repos/o/r/x", answer())
            self.assertTrue(cache.save())
            cache.fetch("repos/o/r/y", answer())
            self.assertFalse(cache.save())
            self.assertTrue(cache.dirty)
            self.assertTrue(cache.save(force=True))
            self.assertEqual(len(json.loads(path.read_text(encoding="utf-8"))["entries"]), 2)


class LeftoversT(unittest.TestCase):
    def test_only_old_temporary_files_with_a_process_id_are_removed(self):
        with tempfile.TemporaryDirectory() as folder:
            old = time.time() - 3 * 86400
            names = ["events_state.json.41848.77.0.tmp", "state.json.123.tmp", "notes.tmp", "state.json", "state.json.456.tmp"]
            for name in names:
                (Path(folder) / name).write_text("x", encoding="utf-8")
                if name != "state.json.456.tmp":
                    os.utime(Path(folder) / name, (old, old))
            self.assertEqual(private_io.sweep_leftovers(folder), 2)
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()), ["notes.tmp", "state.json", "state.json.456.tmp"])
        self.assertEqual(private_io.sweep_leftovers(Path(folder) / "missing"), 0)


class GoneBranchT(unittest.TestCase):
    def setUp(self):
        gonebranch.KNOWN.clear()
        self.asked = []

    def read(self, endpoint):
        self.asked.append(endpoint)
        if endpoint.endswith(("branches/old-work", "tags/old-work", "branches/v1.0")):
            raise RuntimeError("gh: Not Found (HTTP 404)")
        if endpoint.endswith("branches/flaky"):
            raise RuntimeError("timeout")
        return {}

    def test_only_a_deleted_branch_is_dropped(self):
        rows = [{"repo": "r", "branch": b} for b in ("old-work", "alive", "v1.0", "flaky")]
        self.assertEqual([r["branch"] for r in gonebranch.still_there(rows, self.read, "o", now=1000)], ["alive", "v1.0", "flaky"])
        before = len(self.asked)
        gonebranch.still_there(rows, self.read, "o", now=1100)
        self.assertEqual(len(self.asked), before + 1)      # only the one that could not be told is asked again

    def test_the_lookups_of_one_pass_are_limited(self):
        rows = [{"repo": "r", "branch": f"b{i}"} for i in range(gonebranch.MAX_LOOKUPS + 5)]
        self.assertEqual(len(gonebranch.still_there(rows, self.read, "o", now=1000)), len(rows))
        self.assertEqual(len(self.asked), gonebranch.MAX_LOOKUPS)


if __name__ == "__main__":
    unittest.main()
