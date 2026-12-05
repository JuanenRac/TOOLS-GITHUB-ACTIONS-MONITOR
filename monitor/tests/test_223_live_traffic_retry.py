# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A read of downloads or traffic that failed for a passing reason is tried again the same day, and a second read of a day adds its new downloads to the first."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from github_actions_monitor.families.traffic import traffic_engine as engine      # noqa: E402


class DueT(unittest.TestCase):
    def test_a_failed_read_is_due_again_after_the_pause(self):
        entry = {"day": "2030-01-02", "retry_after": 5000}
        self.assertFalse(engine.is_due(entry, "2030-01-02", 4999))
        self.assertTrue(engine.is_due(entry, "2030-01-02", 5000))
        self.assertTrue(engine.is_due(entry, "2030-01-03", 0))
        self.assertFalse(engine.is_due({"day": "2030-01-02"}, "2030-01-02", 10 ** 9))

    def test_a_second_read_of_the_day_keeps_the_new_downloads_of_the_first(self):
        counts = {"value": 10}
        original = engine.read_assets
        engine.read_assets = lambda get, full, cut=None: {"v1/app.zip": counts["value"]}
        try:
            entry = {"latest": {"v1/app.zip": 4}}
            engine.read_one(None, "o/r", entry, {"views_clones": False}, "2030-01-02")
            counts["value"] = 13
            engine.read_one(None, "o/r", entry, {"views_clones": False}, "2030-01-02")
        finally:
            engine.read_assets = original
        self.assertEqual((entry["days"]["2030-01-02"]["new"], entry["days"]["2030-01-02"]["downloads"]), (9, 13))


if __name__ == "__main__":
    unittest.main()
