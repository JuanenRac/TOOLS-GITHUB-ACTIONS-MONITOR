# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules about references (with a double of GitHub, no network), the exposure of a finding and the workflows of other branches."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.integrations import action_health, action_refs  # noqa: E402

TAG, TIP, ODD = "a" * 40, "b" * 40, "c" * 40


def fake(endpoint):
    answers = {"repos/o/r": {"full_name": "o/r", "default_branch": "main"}, "repos/o/old": {"full_name": "n/new"},
               "repos/o/r/tags?per_page=100": [{"name": "v4.1.0", "commit": {"sha": TAG}}], "repos/o/r/branches?per_page=100": [{"name": "main", "commit": {"sha": TIP}}],
               "repos/o/r/compare/main...%s?per_page=1" % ODD: {"status": "diverged"}}
    if endpoint in answers:
        return answers[endpoint]
    raise RuntimeError("HTTP 404: Not Found")


def text(spec, on="[push]"):
    return "on: %s\njobs:\n  t:\n    runs-on: x\n    steps:\n      - uses: %s\n" % (on, spec)


def run(spec, rule, budget=20):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    health = action_health.Health(fake)
    health.begin(budget)
    return [f["kind"] for f in lw.lint_text(text(spec), "ci.yml", rules, health)]


class References(unittest.TestCase):
    def test_rules_are_off(self):
        for rule in action_refs.RULES:
            self.assertFalse(lw.settings(None)["rules"][rule]["enabled"], rule)

    def test_owner_gone_and_renamed(self):
        self.assertEqual(run("ghost/r@v1", "repo_jacking"), ["owner_gone"])
        self.assertEqual(run("o/old@v1", "repo_jacking"), ["renamed"])
        self.assertEqual(run("o/r@v1", "repo_jacking"), [])

    def test_comment_and_commit(self):
        self.assertEqual(run("o/r@%s # v4" % TAG, "ref_version_mismatch"), [])
        self.assertEqual(run("o/r@%s # v4.1.0" % ODD, "ref_version_mismatch"), ["other_commit"])
        self.assertEqual(run("o/r@%s # v9" % TAG, "ref_version_mismatch"), ["no_such_tag"])

    def test_commit_outside_the_repository(self):
        self.assertEqual(run("o/r@" + ODD, "impostor_commit"), ["off_default_branch"])
        self.assertEqual(run("o/r@" + TAG, "impostor_commit"), [])

    def test_without_calls_left_nothing_is_judged(self):
        for rule in action_refs.RULES:
            self.assertEqual(run("ghost/r@%s # v1" % ODD, rule, 0), [], rule)


class Exposure(unittest.TestCase):
    def found(self, on, enabled):
        rules = lw.settings({"lint": {"exposure": {"enabled": enabled}}})["rules"]
        source = "on: %s\njobs:\n  t:\n    runs-on: x\n    steps:\n      - run: echo ${{ github.event.issue.title }}\n" % on
        return [f for f in lw.lint_text(source, "ci.yml", rules) if f["rule"] == "injection"][0]

    def test_only_what_the_team_reaches_is_lowered(self):
        self.assertEqual((self.found("[push]", True)["severity"], self.found("[push]", True)["exposure"]), ("info", "team"))
        self.assertEqual((self.found("[issues]", True)["severity"], self.found("[issues]", True)["exposure"]), ("warn", "anyone"))
        self.assertNotIn("exposure", self.found("[push]", False))


@unittest.skipUnless(shutil.which("git"), "git is needed")
class Branches(unittest.TestCase):
    def test_only_the_files_that_differ_are_reported_with_their_branch(self):
        with tempfile.TemporaryDirectory() as root:
            clone = Path(root) / "repo"
            folder = clone / ".github" / "workflows"
            folder.mkdir(parents=True)

            def git(*args):
                subprocess.run(["git", "-C", str(clone), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True, capture_output=True)

            git("init", "-q")
            (folder / "ci.yml").write_text(text("o/r@" + TAG), encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "one")
            git("update-ref", "refs/remotes/origin/main", "HEAD")
            (folder / "ci.yml").write_text(text("o/r@v1"), encoding="utf-8")
            git("commit", "-qam", "two")
            git("update-ref", "refs/remotes/origin/work", "HEAD")
            rules = lw.settings({"lint": {"branches": {"enabled": True}}})["rules"]
            for name in lw.RULES:
                rules[name]["enabled"] = name == "unpinned_uses"
            found = lw.scan_clones(root, ["repo"], rules)["repo"]
            self.assertEqual([(f["branch"], f["file"]) for f in found], [("work", "work:.github/workflows/ci.yml")])
            self.assertEqual(lw.settings(None)["rules"].get("_branches", 0), 0)


if __name__ == "__main__":
    unittest.main()
