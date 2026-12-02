# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that ask GitHub, with a reader made up by the test: no network. Off by default, a hard limit of calls, one call per question, and unread is never clean."""
import base64
import datetime
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_online  # noqa: E402

SHA = "a" * 40
COMPOSITE = "runs:\n  using: composite\n  steps:\n    - uses: c/d@v1\n"


def reader(asked):
    def read(endpoint):
        asked.append(endpoint)
        if endpoint.startswith("advisories"):
            return [{"ghsa_id": "GHSA-xxxx"}] if "a/b@1.2.3" in endpoint else []
        if "/releases/tags/" in endpoint:
            return {"published_at": "2026-01-09T00:00:00Z"}
        if endpoint.startswith("repos/a/b/contents/action.yml"):
            return {"content": base64.b64encode(COMPOSITE.encode()).decode()}
        if "/contents/" in endpoint:
            raise RuntimeError("HTTP 404: Not Found")
        return {"full_name": "new/name" if endpoint == "repos/old/name" else endpoint[6:]}
    return read


def run(rule, uses, calls=40):
    asked = []
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    online = lint_online.Online(reader(asked), calls, 14, datetime.date(2026, 1, 10))
    rules["_online"] = online
    text = "".join("      - uses: %s\n" % item for item in uses)
    return lw.lint_text("on: [push]\njobs:\n  t:\n    runs-on: x\n    steps:\n" + text, rules=rules), asked, online


class Rules(unittest.TestCase):
    def test_off_by_default_and_no_reader_no_calls(self):
        rules = lw.settings(None)["rules"]
        for name in lint_online.RULES + ("compromised_action",):
            self.assertFalse(rules[name]["enabled"], name)
        for name in lint_online.RULES:
            rules[name]["enabled"] = True
        self.assertEqual([f for f in lw.lint_text("      - uses: a/b@v1.2.3\n", rules=rules) if f["rule"] in lint_online.RULES], [])

    def test_advisory_fresh_missing_and_composite(self):
        self.assertEqual(len(run("advisory_action", ["a/b@v1.2.3"])[0]), 1)
        self.assertEqual(len(run("advisory_action", ["a/b@%s # v1.2.3" % SHA])[0]), 1)
        self.assertEqual(run("advisory_action", ["a/b@v1"])[1], [])
        self.assertEqual(run("fresh_action", ["a/b@v1.2.3"])[0][0]["kind"], "1d")
        self.assertEqual(run("missing_action", ["old/name@v1"])[0][0]["kind"], "moved")
        self.assertEqual(run("missing_action", ["e/f@v1"])[0][0]["kind"], "no_action_file")
        self.assertEqual(run("missing_action", ["a/b@v1"])[0], [])
        self.assertEqual(len(run("composite_action", ["a/b@v1"])[0]), 1)

    def test_one_call_per_question_and_a_hard_limit(self):
        found, asked, online = run("advisory_action", ["a/b@v1.2.3"] * 3)
        self.assertEqual((len(found), len(asked)), (3, 1))
        found, asked, online = run("advisory_action", ["x/y@v%d.0.0" % n for n in range(5)], calls=2)
        self.assertEqual((len(asked), online.calls, online.unread), (2, 2, 3))

    def test_a_strange_reference_is_never_asked(self):
        for spec in ("a/b@../x", "a/..@v1", "./local", "docker://x:1", "a/b"):
            self.assertIsNone(lint_online.parse(spec), spec)

    def test_compromised_list(self):
        rules = lw.settings(None)["rules"]
        rules["compromised_action"]["enabled"] = True
        count = lambda spec: len([f for f in lw.lint_text("      - uses: %s\n" % spec, rules=rules) if f["rule"] == "compromised_action"])
        self.assertEqual((count("tj-actions/changed-files@v45"), count("tj-actions/changed-files@" + SHA), count("e/vil@v1")), (1, 0, 0))
        rules["_lists"] = {"compromised_actions": ["E/Vil"]}
        self.assertEqual(count("e/vil@" + SHA), 1)


if __name__ == "__main__":
    unittest.main()
