# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The log that reaches the diagnosis and the AI: no repeated prefixes, and a run that was run again is read from the attempt that failed."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from github_actions_monitor.integrations import ai_alerts  # noqa: E402

LINE = "Build job\tRun the tests\t2026-01-02T03:04:05.1234567Z {}"
URL = "https://github.com/me/repo/actions/runs/55"


class CleanLog(unittest.TestCase):
    def test_the_job_and_the_step_are_written_once(self):
        out = ai_alerts.clean_log("\n".join([LINE.format("first"), LINE.format("\x1b[31msecond\x1b[0m"), LINE.format("##[group]noise")]))
        self.assertEqual(out, "## Build job / Run the tests\nfirst\nsecond")

    def test_a_line_without_columns_is_kept(self):
        self.assertEqual(ai_alerts.clean_log("2026-01-02T03:04:05Z plain"), "plain")


class Rerun(unittest.TestCase):
    def runner(self, attempt):
        def run(args, _timeout):
            path = args[1]
            if args[:2] == ["run", "view"]:
                return 0, LINE.format("error: it broke") if "--attempt" in args else "", ""
            if "/attempts/1/jobs" in path:
                return 0, json.dumps({"jobs": [{"name": "Build job", "steps": [{"name": "Run the tests", "conclusion": "failure"}]}]}), ""
            if "/jobs" in path:
                return 0, json.dumps({"jobs": [{"name": "Build job", "steps": [{"name": "Run the tests", "conclusion": "success"}]}]}), ""
            return 0, json.dumps({"run_attempt": attempt}), ""
        return run

    def test_the_failed_attempt_is_read(self):
        found = ai_alerts.diagnose("me", "repo", URL, self.runner(2))
        self.assertEqual((found["step"], found["lines"], found["attempt"]), ("Build job: Run the tests", ["error: it broke"], 1))

    def test_a_run_with_one_attempt_stays_empty(self):
        found = ai_alerts.diagnose("me", "repo", URL, self.runner(1))
        self.assertEqual((found["step"], found["lines"]), ("", []))
        self.assertNotIn("attempt", found)


if __name__ == "__main__":
    unittest.main()
