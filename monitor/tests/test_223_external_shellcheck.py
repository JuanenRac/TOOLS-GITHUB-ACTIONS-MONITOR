# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The adapter of shellcheck of the workflow linter: which scripts it hands over, how a `${{ }}` is hidden, what it does with the answer and with a tool that fails. The real program is never needed: the
call of the process is replaced by a double, and one test runs the real call against a small Python process that prints what shellcheck would."""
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
from github_actions_monitor.integrations import external_linters  # noqa: E402

JOB = "on: [push]\njobs:\n  t:\n    runs-on: x\n    steps:\n"


def rules(severity="warn"):
    return {"shellcheck": {"enabled": True, "severity": severity}}


def workflow(folder, steps):
    path = Path(folder) / "ci.yml"
    path.write_text(JOB + steps, encoding="utf-8")
    return path


class Scripts(unittest.TestCase):
    def test_a_block_of_run_lines_is_one_script_and_each_block_has_its_first_line(self):
        text = JOB + "      - run: |\n          echo one\n          echo two\n      - uses: a/b@v1\n      - run: echo three\n"
        self.assertEqual(external_linters.scripts(text), [(7, "echo one\necho two\n"), (10, "echo three\n")])

    def test_an_expression_is_hidden_with_the_same_length_so_columns_hold(self):
        self.assertEqual(external_linters.preprocess("echo ${{ github.ref }} done"), "echo " + "_" * 17 + " done")
        self.assertEqual(external_linters.preprocess("a ${{ x }} ${{ y }}"), "a " + "_" * 8 + " " + "_" * 8)
        text = JOB + "      - run: echo ${{ github.event.issue.title }}\n"
        (first, script), = external_linters.scripts(text)
        self.assertEqual((first, "${{" in script), (6, False))

    def test_a_workflow_without_run_has_nothing_to_hand_over(self):
        self.assertEqual(external_linters.scripts(JOB + "      - uses: actions/checkout@v4\n"), [])
        self.assertEqual(external_linters.scripts(""), [])


class Adapter(unittest.TestCase):
    def read(self, steps, answer):
        calls = []

        def fake(command, text=None):
            calls.append((command, text))
            return answer

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(external_linters, "_run", fake):
            path = workflow(folder, steps)
            return external_linters._read("shellcheck", "/usr/bin/shellcheck", path), calls

    def test_the_command_and_the_script_that_it_reads(self):
        got, calls = self.read("      - run: |\n          echo $a\n          ls\n", [])
        self.assertEqual(got, [])
        self.assertEqual(calls, [(["/usr/bin/shellcheck", "--norc", "-f", "json", "-s", "bash", "-"], "echo $a\nls\n")])

    def test_a_line_of_the_answer_is_placed_in_the_file_and_named_by_its_code(self):
        steps = "      - run: |\n          echo ok\n          echo $a\n"
        got, _calls = self.read(steps, [{"line": 2, "code": 2086, "message": "Double quote to prevent globbing"}])
        self.assertEqual(got, [(8, "SC2086: Double quote to prevent globbing")])

    def test_two_scripts_are_two_calls_and_each_has_its_own_offset(self):
        steps = "      - run: echo $a\n      - uses: a/b@v1\n      - run: echo $b\n"
        got, calls = self.read(steps, [{"line": 1, "code": 2086, "message": "m"}])
        self.assertEqual(len(calls), 2)
        self.assertEqual([line for line, _m in got], [6, 8])

    def test_a_tool_that_fails_is_none_and_a_line_missing_goes_to_the_first(self):
        self.assertIsNone(self.read("      - run: echo $a\n", None)[0])
        got, _calls = self.read("      - run: echo $a\n", [{"code": 1000, "message": "m"}])
        self.assertEqual(got, [(6, "SC1000: m")])


class Scan(unittest.TestCase):
    def test_findings_have_the_rule_the_severity_and_a_cleaned_message(self):
        secret = "ghp_" + "a" * 36
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(external_linters, "_run", lambda command, text=None: [{"line": 1, "code": 2086, "message": "token " + secret}]):
            found, failed = external_linters.scan([workflow(folder, "      - run: echo $a\n")], rules("bad"), which=lambda name: "/bin/" + name)
        self.assertEqual(failed, [])
        self.assertEqual([(f["rule"], f["severity"], f["line"]) for f in found], [("shellcheck", "bad", 6)])
        self.assertNotIn(secret, json.dumps(found))

    def test_a_tool_that_is_not_there_or_fails_is_named_and_nothing_is_invented(self):
        with tempfile.TemporaryDirectory() as folder:
            files = [workflow(folder, "      - run: echo $a\n")]
            self.assertEqual(external_linters.scan(files, rules(), which=lambda name: None), ([], ["shellcheck"]))
            with mock.patch.object(external_linters, "_run", lambda command, text=None: None):
                self.assertEqual(external_linters.scan(files, rules(), which=lambda name: "/bin/x"), ([], ["shellcheck"]))
            self.assertEqual(external_linters.scan(files, {"shellcheck": {"enabled": False}}, which=lambda name: "/bin/x"), ([], []))

    def test_the_number_of_findings_is_bounded(self):
        many = [{"line": 1, "code": 2086, "message": "m%d" % n} for n in range(external_linters.MAX_FINDINGS + 50)]
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(external_linters, "_run", lambda command, text=None: many):
            found, _failed = external_linters.scan([workflow(folder, "      - run: echo $a\n")], rules(), which=lambda name: "/bin/x")
        self.assertLessEqual(len(found), external_linters.MAX_FINDINGS)


class RealProcess(unittest.TestCase):
    def test_the_json_that_a_process_prints_is_read_and_a_broken_one_is_not_an_answer(self):
        fine = [sys.executable, "-c", "import sys; sys.stdin.read(); print('[{\"line\": 3, \"code\": 2086, \"message\": \"m\"}]')"]
        self.assertEqual(external_linters._run(fine, "echo $a\n"), [{"line": 3, "code": 2086, "message": "m"}])
        self.assertIsNone(external_linters._run([sys.executable, "-c", "print('not json')"], "x\n"))
        self.assertIsNone(external_linters._run(["/no/such/program/shellcheck"], "x\n"))


if __name__ == "__main__":
    unittest.main()
