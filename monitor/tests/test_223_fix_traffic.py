# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The traffic history says why it is empty, keeps its limit of days also for repositories no longer chosen, and marks a total that was cut."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.families.traffic import traffic_engine as engine  # noqa: E402

NOW = 1_800_000_000.0      # 2027-01-15 UTC
FAMILY = HERE / "src" / "github_actions_monitor" / "families" / "traffic"


def config(**extra):
    return {"traffic": dict({"enabled": True, "repos": []}, **extra)}


class Temp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "traffic.json"
        patch = mock.patch.object(engine, "state_file", lambda account="": self.file)
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, data):
        self.file.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")


class WhyItIsEmpty(Temp):
    def test_no_history_is_not_a_problem(self):
        out = engine.report(config(), "demo")
        self.assertEqual((out["history"], out["set_aside"]), ("ok", False))

    def test_damaged_and_then_set_aside(self):
        self.write('{"repos": {')
        self.assertEqual(engine.report(config(), "demo")["history"], "damaged")
        self.assertIsNotNone(engine.load_to_write())
        out = engine.report(config(), "demo")
        self.assertEqual((out["history"], out["set_aside"]), ("ok", True))

    def test_unreadable(self):
        self.write({"repos": {}})
        with mock.patch.object(engine.state_io, "load_json", side_effect=PermissionError("busy")):
            self.assertEqual(engine.report(config(), "demo")["history"], "unreadable")

    def test_another_shape_is_not_an_error_of_the_api(self):
        self.write({"repos": {"demo/a": {"days": []}}})
        self.assertEqual(engine.report(config(repos=["a"]), "demo")["history"], "damaged")
        self.assertEqual(engine.csv_text("days").count("\n"), 1)

    def test_the_page_has_a_text_for_every_state_in_the_eight_languages(self):
        page = (FAMILY / "page.js").read_text(encoding="utf-8")
        self.assertIn('T("ui.traffic.history_"+j.history)', page)
        files = sorted((FAMILY / "i18n").glob("*.json"))
        self.assertEqual(len(files), 8)
        for path in files:
            texts = json.loads(path.read_text(encoding="utf-8"))
            for key in ("history_unreadable", "history_damaged", "history_set_aside"):
                self.assertTrue(texts.get("ui.traffic." + key), f"{path.name} {key}")


class Limits(Temp):
    def test_days_to_keep_also_hold_for_a_repository_no_longer_chosen(self):
        self.write({"repos": {"demo/gone": {"days": {"2020-01-01": {"downloads": 1}, "2027-01-14": {"downloads": 2}}}}})
        engine.refresh(config(keep_days=30), "demo", get=lambda endpoint: [], now=NOW)
        self.assertEqual(list(engine.load()["repos"]["demo/gone"]["days"]), ["2027-01-14"])

    def test_a_total_cut_by_the_ceiling_is_said_to_be_at_least(self):
        rows = [{"tag_name": "v1", "assets": [{"name": f"f{n}", "download_count": 1} for n in range(5)]}]
        with mock.patch.object(engine, "MAX_ASSETS", 3):
            engine.refresh({"traffic": {"enabled": True, "repos": ["a"], "views_clones": False}}, "demo", get=lambda endpoint: rows, now=NOW)
        out = engine.report(config(repos=["a"]), "demo")["repos"][0]
        self.assertEqual((out["downloads"], out["assets_cut"]), (3, True))
        self.assertIn('(r.assets_cut?"≥ ":"")', (FAMILY / "page.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
