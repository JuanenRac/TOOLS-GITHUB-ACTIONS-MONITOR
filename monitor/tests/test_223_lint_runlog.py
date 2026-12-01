# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that read the log of a run: a file the person gives, no network, off by default, bounded, and "nothing found" is never "all is well"."""
import contextlib
import io
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
import _timing  # noqa: E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_runlog  # noqa: E402

SHA = "11bd71901bbe5b1630ceea73d27597364c9af683"
STAMP = "2026-01-05T10:00:00.1234567Z "
LOG = (STAMP + "Download action repository 'actions/checkout@v4' (SHA:" + SHA + ")\n"
       + STAMP + "Download action repository 'owner/tool@main' (SHA:" + "b" * 40 + ")\n"
       + STAMP + "Download action repository 'pinned/one@" + "c" * 40 + "' (SHA:" + "c" * 40 + ")\n"
       + STAMP + "Download action repository 'actions/checkout@v4' (SHA:" + SHA + ")\n")


def rules_on(*names):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name in names
    return rules


class ExecutedSha(unittest.TestCase):
    def test_off_by_default_and_a_rule_that_reads_logs_is_optional(self):
        rules = lw.settings(None)["rules"]
        for name in lint_runlog.RULES:
            self.assertFalse(rules[name]["enabled"], name)
            self.assertIn(name, lw.OPTIONAL)
        self.assertEqual(lint_runlog.lint_log(LOG, "run.txt", rules), [])

    def test_a_tag_and_a_branch_are_named_with_the_commit_they_became(self):
        found = lint_runlog.lint_log(LOG, "run.txt", rules_on("executed_sha"))
        self.assertEqual([(f["line"], f["kind"], f["detail"]) for f in found], [(1, "version", "actions/checkout@v4 " + SHA), (2, "branch_or_tag", "owner/tool@main " + "b" * 40)])
        self.assertTrue(all(f["file"] == "run.txt" and f["rule"] == "executed_sha" for f in found))
        self.assertEqual(len({f["fingerprint"] for f in found}), 2)

    def test_a_pinned_action_and_a_strange_line_give_nothing(self):
        text = ("Download action repository 'a/b@" + "d" * 40 + "' (SHA:" + "d" * 40 + ")\n"
                "Download action repository '../x@v1' (SHA:" + "e" * 40 + ")\nDownload action repository 'a/b@v1' (SHA:short)\n")
        self.assertEqual(lint_runlog.lint_log(text, "run.txt", rules_on("executed_sha")), [])

    def test_a_hostile_log_does_not_hold_the_reader(self):
        text = ("x" * 5000 + "\n") * 5000 + "Download action repository '" + "a" * 5000 + "' (SHA:" + SHA + ")\n" + LOG * 2000
        start = time.perf_counter()
        found = lint_runlog.lint_log(text, "run.txt", rules_on("executed_sha"))
        self.assertLess(time.perf_counter() - start, _timing.limit(10))
        self.assertLessEqual(len(found), 2)


class Command(unittest.TestCase):
    def run_main(self, *args):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = lw.main(list(args))
        return code, err.getvalue()

    def test_a_log_with_no_rule_on_is_said_and_is_not_clean(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.txt"
            path.write_text(LOG, encoding="utf-8")
            code, said = self.run_main("--log", str(path))
        self.assertEqual(code, lw.EXIT_NOT_READ)
        self.assertIn("executed_sha", said)

    def test_a_log_that_is_not_there_is_not_clean(self):
        code, said = self.run_main("--log", str(HERE / "no-such-log.txt"))
        self.assertEqual(code, lw.EXIT_NOT_READ)
        self.assertTrue(said)

    def test_the_file_is_read_with_the_rule_on(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.txt"
            path.write_text(LOG, encoding="utf-8")
            found, reason = lw.lint_log_file(str(path), rules_on("executed_sha"))
        self.assertIsNone(reason)
        self.assertEqual(len(found), 2)
        self.assertEqual(lw.lint_log_file(str(HERE / "no-such-log.txt"), rules_on("executed_sha")), ([], "not_found"))

    def test_the_guide_names_the_rules_of_logs_in_the_eight_languages(self):
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            text = (HERE / "docs" / f"CONSOLE_TOOLS{suffix}.md").read_text(encoding="utf-8")
            for rule in lint_runlog.RULES:
                self.assertIn(f"`lint.rules.{rule}.enabled`", text, (suffix, rule))


if __name__ == "__main__":
    unittest.main()
