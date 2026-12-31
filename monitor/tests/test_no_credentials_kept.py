# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The secret-scanning API answers with the leaked credential itself: none of the files of the monitor may hold it."""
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
from github_actions_monitor.data_pipeline import etagcache  # noqa: E402
from github_actions_monitor.ops import bundle  # noqa: E402
from github_actions_monitor.sentinels import sentinel_security as ss  # noqa: E402

LEAK = "FAKE-LEAKED-CREDENTIAL-0000"
ALERT = {"number": 7, "secret_type": "github_token", "state": "open", "html_url": "https://github.com/acme/r/security/secret-scanning/7", "secret": LEAK}


class NothingKeepsTheCredential(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="nocred_"))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)

    def test_a_state_written_before_is_cleaned_when_it_is_read(self):
        path = self.tmp / "security_state.json"
        path.write_text(json.dumps({"alerts": {}, "last_full_scan": None, "per_repo": {"r": {"facts": {"secret": {"items": [dict(ALERT)], "cut": False}}}}}), encoding="utf-8")
        state = ss.load_state(path)
        items = state["per_repo"]["r"]["facts"]["secret"]["items"]
        self.assertEqual([i["number"] for i in items], [7])
        self.assertNotIn("secret", items[0])
        self.assertNotIn(LEAK, path.read_text(encoding="utf-8"))

    def test_a_cached_answer_written_before_is_dropped(self):
        path = self.tmp / "etag_cache.json"
        entry = {"etag": '"a"', "at": 0, "data": [dict(ALERT)]}
        path.write_text(json.dumps({"saved": 0, "entries": {"00000000|repos/acme/r/secret-scanning/alerts?state=open&per_page=100": entry,
                                                            "00000000|repos/acme/r/pulls": dict(entry, data=[])}}), encoding="utf-8")
        cache = etagcache.EtagCache(path=path)
        self.assertEqual(list(cache.entries), ["00000000|repos/acme/r/pulls"])
        self.assertNotIn("secret-scanning", path.read_text(encoding="utf-8"))

    def test_a_backup_package_does_not_carry_an_old_value(self):
        state = {"per_repo": {"r": {"facts": {"secret": {"items": [dict(ALERT)]}}}}}
        payload = bundle._filter(False)("default", {"config": {}, "sentinels": {"security_state": state}})
        self.assertNotIn(LEAK, json.dumps(payload))
        self.assertIn(LEAK, json.dumps(state))

    def test_every_read_of_the_secret_alerts_asks_github_to_hide_the_value(self):
        for path in (HERE / "src").rglob("*.py"):
            for line in path.read_text(encoding="utf-8").splitlines():
                if "secret-scanning/alerts?" in line and "gh(" in line.replace("_gh(", "gh("):
                    self.assertIn("hide_secret=true", line, path.name)


if __name__ == "__main__":
    unittest.main()
