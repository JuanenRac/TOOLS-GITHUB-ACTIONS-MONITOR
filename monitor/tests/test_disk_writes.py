# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The large data files are not written again after every change."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.data_pipeline import analytics  # noqa: E402
from github_actions_monitor.storage import file_storage  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)


class TheHistoryOfJobTimes(Base):
    ROWS = [{"repo": "o/r", "workflow": "ci", "p50": 10}]

    def test_it_waits_between_two_writes_and_force_writes_at_once(self):
        path = self.dir / "history.json"
        store = analytics.Store(path=path, save_every=600)
        store.record_day(self.ROWS, today="2026-01-01")
        self.assertTrue(store.save())
        store.record_day(self.ROWS, today="2026-01-02")
        self.assertFalse(store.save())
        self.assertNotIn("2026-01-02", path.read_text(encoding="utf-8"))
        self.assertTrue(store.save(force=True))
        self.assertIn("2026-01-02", path.read_text(encoding="utf-8"))


class TheScoreOfTheHour(Base):
    def setUp(self):
        super().setUp()
        self.storage = file_storage.FileStorage(self.dir)
        self.large = self.storage._path("alpha", file_storage.SCORES_REL)

    def test_the_large_file_is_written_only_when_a_new_hour_begins(self):
        self.storage.save_score_snapshot("alpha", "2026-01-01T10", {"score": 1})
        self.storage.save_score_snapshot("alpha", "2026-01-01T10", {"score": 2})
        self.assertFalse(self.large.exists())
        self.assertEqual([s["score"] for s in self.storage.load_score_snapshots("alpha")], [2])
        self.storage.save_score_snapshot("alpha", "2026-01-01T11", {"score": 3})
        self.assertEqual(json.loads(self.large.read_text(encoding="utf-8")), {"2026-01-01T10": {"score": 2}})
        self.assertEqual([s["score"] for s in self.storage.load_score_snapshots("alpha")], [2, 3])

    def test_a_purge_also_reaches_the_hour_being_written(self):
        self.storage.save_score_snapshot("alpha", "2026-01-01T10", {"score": 1})
        self.storage.save_score_snapshot("alpha", "2026-01-01T11", {"score": 2})
        self.assertEqual(self.storage.purge_score_snapshots("alpha", "2026-01-02T00"), {"removed": 2})
        self.assertEqual(self.storage.load_score_snapshots("alpha"), [])


if __name__ == "__main__":
    unittest.main()
