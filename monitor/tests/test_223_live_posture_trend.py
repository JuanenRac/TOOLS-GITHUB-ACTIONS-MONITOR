# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The trend of the posture compares like with like: reading more repositories does not make it worse by itself."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from github_actions_monitor.families.posture import posture_engine as engine      # noqa: E402


def day(name, error, repos, warning=0):
    return {"day": name, "error": error, "warning": warning, "info": 0, "repos": repos}


class TrendT(unittest.TestCase):
    def test_more_repositories_with_the_same_share_is_the_same(self):
        got = engine.trend([day("2030-01-01", 10, 10), day("2030-01-09", 20, 20)])
        self.assertEqual((got["direction"], got["delta"]), ("same", 0))

    def test_a_real_change_is_still_seen(self):
        self.assertEqual(engine.trend([day("2030-01-01", 10, 10), day("2030-01-09", 14, 10)])["direction"], "worse")
        self.assertEqual(engine.trend([day("2030-01-01", 10, 10), day("2030-01-09", 12, 20)])["direction"], "better")

    def test_a_line_without_the_number_of_repositories_is_compared_as_before(self):
        old = {"day": "2030-01-01", "error": 1, "warning": 0, "info": 0}
        self.assertEqual(engine.trend([old, day("2030-01-09", 2, 5)])["delta"], 1)


if __name__ == "__main__":
    unittest.main()
