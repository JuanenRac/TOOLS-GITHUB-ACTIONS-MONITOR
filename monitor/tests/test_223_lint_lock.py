# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The lockfile of the workflows and its rule: the format, what is checked against the workflows, the numbers of the repositories (asked with a limit of calls), and the command that prints one."""
import contextlib
import datetime
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_lock, lint_online  # noqa: E402

SHA1, SHA2 = "1" * 40, "2" * 40
TODAY = datetime.date(2026, 2, 1)
WORKFLOW = "on: push\njobs:\n  t:\n    runs-on: x\n    steps:\n      - uses: actions/checkout@v4\n      - uses: a/b@" + SHA2 + "\n      - uses: ./local\n"


def repo(folder, lock=None, owners=None, workflow=WORKFLOW):
    root = Path(folder)
    (root / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (root / ".github" / "workflows" / "ci.yml").write_text(workflow, encoding="utf-8")
    if lock is not None:
        (root / ".github" / "workflows.lock.json").write_text(lock if isinstance(lock, str) else json.dumps(lock), encoding="utf-8")
    if owners is not None:
        (root / ".github" / "CODEOWNERS").write_text(owners, encoding="utf-8")
    return root


def good(**extra):
    return {"format": 1, "locked_at": "2026-01-20", "actions": {"actions/checkout@v4": {"sha": SHA1, "repo_id": 7}, "a/b@" + SHA2: {"sha": SHA2}}, **extra}


def run(root, online=None, options=None):
    found = []
    lint_lock.check(root, lambda rule, file, line, detail="", kind="": found.append((file, detail, kind)), options, online, TODAY)
    return found


class Lockfile(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def test_a_file_that_matches_gives_nothing(self):
        self.assertEqual(run(repo(self.folder.name, good(), "/.github/ @acme/owners\n")), [])

    def test_every_difference_is_named(self):
        root = repo(self.folder.name, None)
        self.assertEqual(run(root), [(lint_lock.NAME, "", "missing")])
        repo(self.folder.name, "{not json")
        self.assertEqual(run(root), [(lint_lock.NAME, "", "unreadable")])
        data = good()
        del data["actions"]["actions/checkout@v4"]
        data["actions"]["a/b@" + SHA2]["sha"] = SHA1
        repo(self.folder.name, data)
        self.assertEqual(sorted(run(root, options={"lock_max_age_days": 5})), sorted([(".github/workflows/ci.yml", "actions/checkout@v4", "unlocked"), (".github/workflows/ci.yml", "a/b@" + SHA2, "sha_mismatch"),
                                                                                      (lint_lock.NAME, "locked_at", "stale"), (lint_lock.NAME, lint_lock.NAME, "unowned")]))

    def test_codeowners_that_covers_the_file_or_the_folder_counts(self):
        for owners, expected in (("/.github/ @a/b\n", []), ("* @a/b\n", []), (".github/workflows.lock.json @a/b\n", []), ("/.github/ \n", [(lint_lock.NAME, lint_lock.NAME, "unowned")]), ("/src/ @a/b\n", [(lint_lock.NAME, lint_lock.NAME, "unowned")])):
            self.assertEqual(run(repo(self.folder.name, good(), owners)), expected, owners)

    def test_the_numbers_of_the_repositories_are_asked_with_a_limit(self):
        asked = []

        def read(endpoint):
            asked.append(endpoint)
            if endpoint == "repos/actions/checkout":
                return {"id": 99}
            if endpoint == "repos/actions/checkout/commits/v4":
                return {"sha": good()["actions"]["actions/checkout@v4"]["sha"]}      # the tag has not moved
            raise RuntimeError("HTTP 404: Not Found")
        root = repo(self.folder.name, good(), "* @a/b\n")
        online = lint_online.Online(read, 40, 14, TODAY)
        self.assertEqual(run(root, online), [(lint_lock.NAME, "actions/checkout@v4", "repo_changed")])
        self.assertEqual(asked, ["repos/actions/checkout", "repos/actions/checkout/commits/v4"])      # the number, and what the tag means today, once each
        self.assertEqual(run(root, lint_online.Online(read, 0, 14, TODAY)), [])      # the limit: nothing asked, nothing said
        self.assertEqual(run(root, None), [])

    def test_a_repository_that_is_gone(self):
        def read(endpoint):
            raise RuntimeError("HTTP 404: Not Found")
        self.assertEqual(run(repo(self.folder.name, good(), "* @a/b\n"), lint_online.Online(read, 40, 14, TODAY)), [(lint_lock.NAME, "actions/checkout@v4", "repo_gone")])

    def test_no_external_action_needs_no_file(self):
        self.assertEqual(run(repo(self.folder.name, None, workflow="on: push\njobs:\n  t:\n    steps:\n      - uses: ./local\n")), [])

    def test_the_rule_is_off_by_default_and_runs_with_the_other_rules_of_files(self):
        self.assertFalse(lw.settings(None)["rules"]["workflow_lockfile"]["enabled"])
        root = repo(self.folder.name, None)
        rules = lw.settings(None)["rules"]
        self.assertEqual(lw.repository_findings(root, rules), [])
        rules["workflow_lockfile"]["enabled"] = True
        self.assertEqual([(f["rule"], f["kind"]) for f in lw.repository_findings(root, rules)], [("workflow_lockfile", "missing")])
        self.assertEqual(lw.settings({"lint": {"lock_max_age_days": 30}})["rules"]["_options"]["lock_max_age_days"], 30)
        self.assertNotIn("_options", lw.settings({"lint": {"lock_max_age_days": 0}})["rules"])


class Make(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = repo(self.folder.name)

    def test_a_commit_locks_to_itself_and_the_rest_needs_a_source(self):
        data, missing = lint_lock.make(self.root, today=TODAY)
        self.assertEqual((data["format"], data["locked_at"], data["actions"], missing), (1, "2026-02-01", {"a/b@" + SHA2: {"sha": SHA2}}, ["actions/checkout@v4"]))
        data, missing = lint_lock.make(self.root, {"actions/checkout@v4": SHA1}, today=TODAY)
        self.assertEqual((sorted(data["actions"]), missing), (["a/b@" + SHA2, "actions/checkout@v4"], []))

    def test_github_gives_the_commit_and_the_number_with_a_limit(self):
        def read(endpoint):
            if endpoint == "repos/actions/checkout/commits/v4":
                return {"sha": SHA1.upper()}
            return {"id": 5}
        data, missing = lint_lock.make(self.root, online=lint_online.Online(read, 40, 14, TODAY), today=TODAY)
        self.assertEqual((data["actions"]["actions/checkout@v4"], data["actions"]["a/b@" + SHA2], missing), ({"sha": SHA1, "repo_id": 5}, {"sha": SHA2, "repo_id": 5}, []))
        data, missing = lint_lock.make(self.root, online=lint_online.Online(read, 0, 14, TODAY), today=TODAY)
        self.assertEqual(missing, ["actions/checkout@v4"])

    def test_what_is_made_is_what_is_checked(self):
        data, _missing = lint_lock.make(self.root, {"actions/checkout@v4": SHA1}, today=TODAY)
        repo(self.folder.name, data, "* @a/b\n")
        self.assertEqual(run(self.root), [])

    def test_the_command_prints_the_file_and_says_what_it_could_not_lock(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = lw.main(["--make-lock", str(self.root)])
        self.assertEqual(code, lw.EXIT_NOT_READ)
        self.assertEqual(json.loads(out.getvalue())["actions"], {"a/b@" + SHA2: {"sha": SHA2}})
        self.assertIn("actions/checkout@v4", err.getvalue())
        log = Path(self.folder.name) / "run.txt"
        log.write_text("Download action repository 'actions/checkout@v4' (SHA:" + SHA1 + ")\n", encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = lw.main(["--make-lock", str(self.root), "--log", str(log)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["actions"]["actions/checkout@v4"], {"sha": SHA1})

    def test_the_command_refuses_a_folder_that_has_no_workflows(self):
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(lw.main(["--make-lock", self.folder.name + "/nothing"]), lw.EXIT_NOT_READ)
        self.assertTrue(err.getvalue())


class Guide(unittest.TestCase):
    def test_the_format_is_declared_in_the_guide_in_the_eight_languages(self):
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            text = (HERE / "docs" / f"CONSOLE_TOOLS{suffix}.md").read_text(encoding="utf-8")
            for word in ("workflows.lock.json", "repo_id", "locked_at", "`lint.rules.workflow_lockfile.enabled`", "`--make-lock PATH`", "`--resolve`"):
                self.assertIn(word, text, (suffix, word))


if __name__ == "__main__":
    unittest.main()
