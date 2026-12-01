# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter about other files of a repository: each finds its mistake, leaves a correct folder alone, is off by default and reads nothing outside the folder."""
import hashlib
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
from github_actions_monitor.security import lint_repo  # noqa: E402

ORIGIN = '[remote "origin"]\n\turl = https://github.com/me/app.git\n'
STS = ".github/chainguard/"
DEPENDABOT = "version: 2\nupdates:\n  - package-ecosystem: npm\n    directory: /\n"
CALL = "jobs:\n  t:\n    steps:\n      - uses: octo-sts/action@v1\n        with:\n          scope: me/app\n          identity: %s\n"

# rule: (folders with a finding, folders without)
CASES = {
    "package_registry": (({".npmrc": "registry=http://r.example\n"}, {".npmrc": "//r.example/:_authToken=abc123\n"}, {"requirements.txt": "--extra-index-url https://r.example/s\nx==1\n"}),
                         ({}, {".npmrc": "registry=https://r.example\n//r.example/:_authToken=${NPM_TOKEN}\n"}, {"requirements.txt": "x==1\n"})),
    "package_lifecycle": (({"package.json": '{"scripts": {"postinstall": "node x.js"}}'}, {"binding.gyp": "{}"}), ({"package.json": '{"scripts": {"test": "x"}}'}, {"package.json": "not json"})),
    "package_cooldown": (({"package-lock.json": "{}"}, {"pnpm-lock.yaml": ""}), ({"package-lock.json": "{}", ".npmrc": "min-release-age=3\n"}, {})),
    "lockfile_integrity": (({"package-lock.json": '{"packages": {"node_modules/a": {"resolved": "https://r/a.tgz"}}}'}, {"package.json": '{"dependencies": {"a": "1"}}'},
                            {"requirements.txt": "a==1\n"}, {"Cargo.lock": '[[package]]\nname = "a"\nsource = "registry+https://r"\n'}),
                           ({"package-lock.json": '{"packages": {"node_modules/a": {"resolved": "https://r/a.tgz", "integrity": "sha512-x"}}}'},
                            {"package.json": '{"dependencies": {"a": "1"}}', "yarn.lock": ""}, {"requirements.txt": "a==1 --hash=sha256:00\n"},
                            {"Cargo.lock": '[[package]]\nname = "a"\nsource = "registry+https://r"\nchecksum = "00"\n'})),
    "versioned_binary": (({"bin/tool.exe": b"MZ"}, {"lib/a.so": b"x"}), ({}, {"a.py": "x"})),
    "sts_policy": (({STS + "a.sts.yaml": "issuer: x\nsubject_pattern: '.*'\n"}, {STS + "a.sts.yaml": "issuer: x\n"}, {STS + "a.sts.yaml": "subject: s\npermissions:\n  contents: write\n"},
                    {".git/config": ORIGIN, ".github/workflows/b.yml": CALL % "gone"}),
                   ({}, {STS + "a.sts.yaml": "subject: repo:me/app:ref:refs/heads/main\npermissions:\n  contents: read\n"},
                    {".git/config": ORIGIN, ".github/workflows/b.yml": CALL % "a", STS + "a.sts.yaml": "subject: s\n"})),
    "self_repository": (({".git/config": ORIGIN, ".github/workflows/b.yml": "      - uses: Me/App/.github/actions/x@main\n"},),
                        ({".git/config": ORIGIN, ".github/workflows/b.yml": "      - uses: ./x\n      - uses: me/other@v1\n"}, {".github/workflows/b.yml": "      - uses: me/app@v1\n"})),
    "dependabot_cooldown": (({".github/dependabot.yml": DEPENDABOT},), ({}, {".github/dependabot.yml": DEPENDABOT + "    cooldown:\n      default-days: 7\n"})),
}


def only(rule, lists=None):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    if lists is not None:
        rules["_lists"] = lists
    return rules


def found(folder, rules, rule):
    return [f for f in lw.lint_path(folder, rules) if f["rule"] == rule]


def write(folder, files):
    for name, text in {".github/workflows/a.yml": "on: [push]\n", **files}.items():
        target = Path(folder) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))


class Rules(unittest.TestCase):
    def test_each_rule_finds_and_leaves_alone(self):
        for rule, (bad, good) in CASES.items():
            if rule not in lint_repo.RULES:
                continue
            for expected, folders in ((True, bad), (False, good)):
                for files in folders:
                    with tempfile.TemporaryDirectory() as folder:
                        write(folder, files)
                        self.assertEqual(bool(found(folder, only(rule), rule)), expected, (rule, files))

    def test_off_by_default(self):
        rules = lw.settings(None)["rules"]
        for rule in lint_repo.RULES:
            self.assertFalse(rules[rule]["enabled"], rule)

    def test_an_allowed_binary_with_its_sum(self):
        if "versioned_binary" not in lint_repo.RULES:
            return
        with tempfile.TemporaryDirectory() as folder:
            write(folder, {"t.exe": b"MZ"})
            good = hashlib.sha256(b"MZ").hexdigest()
            for entry, count in (("t.exe", 0), ("t.exe#" + good, 0), ("*.exe#" + "0" * 64, 1)):
                self.assertEqual(len(found(folder, only("versioned_binary", {"allowed_binaries": [entry]}), "versioned_binary")), count, entry)

    def test_a_change_without_conflict_in_a_merge(self):
        if "evil_merge" not in lint_repo.RULES:
            return
        output = "\x01" + "a" * 40 + "\ndiff --git a/x b/x\nremerge CONFLICT (content)\n@@ -1 +1 @@\ndiff --git a/y b/y\nindex 1..2\n@@ -1 +1 @@\n"
        self.assertEqual(lint_repo.evil_files(output), [("a" * 12, "y")])
        with tempfile.TemporaryDirectory() as folder:
            def git(*args):
                return subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args], capture_output=True, check=False)
            write(folder, {"x.txt": "1\n"})
            git("init", "-q", "-b", "main")
            git("add", "-A")
            git("commit", "-qm", "one")
            git("checkout", "-qb", "side")
            write(folder, {"y.txt": "2\n"})
            git("add", "-A")
            git("commit", "-qm", "two")
            git("checkout", "-q", "main")
            git("merge", "-q", "--no-ff", "--no-commit", "side")
            write(folder, {"x.txt": "evil\n"})
            git("add", "-A")
            if git("commit", "-qm", "merge").returncode or git("log", "-1", "--remerge-diff").returncode:
                self.skipTest("git is not available")
            self.assertEqual([f["file"] for f in found(folder, only("evil_merge"), "evil_merge")], ["x.txt"])


if __name__ == "__main__":
    unittest.main()
