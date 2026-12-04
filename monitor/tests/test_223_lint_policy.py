# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The policy of the workflow linter: a file of the monitor's own folder, off by default, never read from the analysed repository, applied whole or not at all."""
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
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.delivery import supply  # noqa: E402
from github_actions_monitor.security import lint_policy  # noqa: E402

ON = {"lint": {"policy": {"enabled": True}}}
TEXT = "on: [push]\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: someone/thing@v1\n"
POLICY = {"version": 1, "rules": {"unpinned_uses": {"severity": "bad"}, "no_timeout": {"enabled": True}},
          "overrides": [{"repos": "demo-*", "rules": {"unpinned_uses": {"severity": "info"}}}],
          "ignore": [{"repos": "quiet", "files": "ci.yml", "rules": ["permissions"], "reason": "reviewed"}]}


class Remote:
    def texts(self, repo):
        return {"ci.yml": TEXT}


class Policy(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patch = mock.patch.object(lint_policy.paths, "folder", lambda kind, base=None: self.folder)
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, data):
        (self.folder / lint_policy.FILE_NAME).write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def run_for(self, repo, config=ON):
        cfg = lw.settings(config)
        found = lw.lint_remote(Remote(), [repo], cfg["rules"], cfg["ignore"]).get(repo, [])
        return cfg["policy"], {f["rule"]: f["severity"] for f in found}

    def test_it_is_off_by_default_even_with_the_file_there(self):
        self.write(POLICY)
        state, found = self.run_for("app", None)
        self.assertEqual((state["state"], found["unpinned_uses"]), ("off", "warn"))
        self.assertNotIn("no_timeout", found)

    def test_rules_overrides_and_exemptions_apply_to_their_repositories(self):
        self.write(POLICY)
        state, found = self.run_for("app")
        self.assertEqual((state["state"], found["unpinned_uses"]), ("ok", "bad"))
        self.assertIn("no_timeout", found)
        self.assertEqual(self.run_for("demo-one")[1]["unpinned_uses"], "info")
        self.assertNotIn("permissions", self.run_for("quiet")[1])
        self.assertIn("permissions", found)

    def test_a_file_with_any_mistake_is_not_applied_at_all_and_says_why(self):
        for bad in ("{", {**POLICY, "extra": 1}, {**POLICY, "version": 2}, {**POLICY, "rules": {"nope": {}}},
                    {**POLICY, "ignore": [{"repos": "*", "files": "*", "rules": ["*"]}]}):
            self.write(bad)
            state, found = self.run_for("app")
            self.assertEqual((state["state"], found["unpinned_uses"]), ("bad", "warn"), bad)
            self.assertTrue(state["errors"])

    def test_a_missing_file_is_said(self):
        self.assertEqual(self.run_for("app")[0]["state"], "missing")

    def test_the_example_is_a_valid_policy(self):
        example = json.loads((HERE / "assets" / "examples" / "lint_policy.example.json").read_text(encoding="utf-8"))
        self.assertEqual(lint_policy.problems(example), [])

    def test_a_policy_inside_the_analysed_repository_is_not_read(self):
        with tempfile.TemporaryDirectory() as root:
            workflows = Path(root, "app", ".github", "workflows")
            workflows.mkdir(parents=True)
            (workflows / "ci.yml").write_text(TEXT, encoding="utf-8")
            Path(root, "app", lint_policy.FILE_NAME).write_text(json.dumps({"version": 1, "ignore": [{"repos": "*", "files": "*", "rules": ["*"], "reason": "x"}]}), encoding="utf-8")
            cfg = lw.settings(ON)
            self.assertTrue(lw.scan_clones(root, ["app"], cfg["rules"])["app"])

    def test_the_supply_sentinel_honours_the_exemptions(self):
        self.write({"version": 1, "ignore": [{"repos": "quiet", "files": "*", "rules": ["unpinned_uses"], "reason": "x"}]})
        self.assertNotIn("unpinned", [f["signal"] for f in supply.findings("quiet", {"ci.yml": TEXT}, ON)])
        self.assertIn("unpinned", [f["signal"] for f in supply.findings("app", {"ci.yml": TEXT}, ON)])


if __name__ == "__main__":
    unittest.main()
