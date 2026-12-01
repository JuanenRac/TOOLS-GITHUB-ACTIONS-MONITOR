# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A tag whose release GitHub keeps immutable is a pin that holds (`lint.immutable_tags.enabled`, off): the rule about unpinned actions leaves it alone."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.integrations import action_health  # noqa: E402

RELEASES = {"repos/o/fixed/releases/tags/v1": {"tag_name": "v1", "immutable": True}, "repos/o/open/releases/tags/v1": {"tag_name": "v1", "immutable": False},
            "repos/o/plain/releases/tags/v1": {"tag_name": "v1"}}


def fake(endpoint):
    if endpoint in RELEASES:
        return RELEASES[endpoint]
    raise RuntimeError("HTTP 404: Not Found")


def kinds(spec, switch=True, budget=20):
    rules = lw.settings({"lint": {"immutable_tags": {"enabled": switch}}})["rules"]
    health = action_health.Health(fake)
    health.begin(budget)
    text = "on: [push]\njobs:\n  t:\n    runs-on: x\n    steps:\n      - uses: %s\n" % spec
    return [f["rule"] for f in lw.lint_text(text, "ci.yml", rules, health) if f["rule"] == "unpinned_uses"]


class ImmutableTags(unittest.TestCase):
    def test_off_by_default(self):
        self.assertFalse(lw.settings(None)["rules"].get("_immutable"))
        self.assertEqual(kinds("o/fixed@v1", switch=False), ["unpinned_uses"])

    def test_only_a_tag_of_an_immutable_release_is_accepted(self):
        self.assertEqual(kinds("o/fixed@v1"), [])
        for spec in ("o/open@v1", "o/plain@v1", "o/none@v1", "o/fixed@main", "o/fixed@v2"):
            self.assertEqual(kinds(spec), ["unpinned_uses"], spec)

    def test_without_calls_left_the_tag_is_judged_as_before(self):
        self.assertEqual(kinds("o/fixed@v1", budget=0), ["unpinned_uses"])

    def test_the_answer_is_kept(self):
        calls = []

        def counting(endpoint):
            calls.append(endpoint)
            return fake(endpoint)
        health = action_health.Health(counting)
        health.begin(5)
        self.assertTrue(health.refs.immutable("o", "fixed", "v1"))
        self.assertTrue(health.refs.immutable("o", "fixed", "v1"))
        self.assertEqual(len(calls), 1)
        self.assertIsNone(health.refs.immutable("o", "fixed", "v1 /../x"))


if __name__ == "__main__":
    unittest.main()
