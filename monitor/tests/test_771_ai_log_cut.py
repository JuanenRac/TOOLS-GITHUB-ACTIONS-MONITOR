# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What is left of a long log after it is cut for a model: the lines that show the difference (`Diff in`, `Expected:`), the real cause among many lines that only look like errors, and the same
lines after the second cut that "Explain" makes when the model takes less than the excerpt has. Nothing leaves this process."""
import tempfile
import unittest
from pathlib import Path

import _testenv  # noqa: F401
from github_actions_monitor.integrations import ai_excerpt
from github_actions_monitor.sentinels import sentinel_ai

STAMP = "2026-03-01T10:00:00.0000000Z "
CAUSE = "AssertionError: the header of the report is not the one kept"


def log_of(*messages):
    return "".join(f"build\tCheck\t{STAMP}{m}\n" for m in messages)


def filler(count, start=0):
    return [f"figure {i}: value {i * 7} ok" for i in range(start, start + count)]


def name_of(i):
    """A different word for each number: lines that only differ in digits count as one."""
    return "".join("abcdefghij"[int(d)] for d in str(i))


def noisy_log():
    """Hundreds of passing tests with "error" in their names before and after the one line that is the cause."""
    before = [f"test_error_path_{name_of(i)} (suite.Errors) ... ok" for i in range(400)]
    after = [f"test_missing_file_{name_of(i)} (suite.Missing) ... ok" for i in range(400)]
    return log_of(*before, CAUSE, *after, *filler(200), "##[error]Process completed with exit code 1.")


class Differences(unittest.TestCase):
    def test_the_difference_of_a_formatter_is_sent_from_the_middle_of_a_long_log(self):
        log = log_of(*filler(350), "Diff in /home/runner/work/alpha/alpha/src/lib.rs:12:", "-    let a = 1;", "+    let a  =  1;", *filler(900, 350),
                     "##[error]Process completed with exit code 1.")
        text = ai_excerpt.excerpt(log, 15000)
        for wanted in ("Diff in src/lib.rs:12:", "-    let a = 1;", "+    let a  =  1;"):
            self.assertIn(wanted, text)
        self.assertLessEqual(len(text), 15000)

    def test_what_was_expected_and_what_came_are_sent_from_the_middle_of_a_long_log(self):
        log = log_of(*filler(350), "  Expected: 3", "  Received: 4", "  Expected: 5", "  Received: 6", *filler(900, 350), "##[error]Process completed with exit code 1.")
        text = ai_excerpt.excerpt(log, 15000)
        for wanted in ("Expected: 3", "Received: 4", "Expected: 5", "Received: 6"):
            self.assertIn(wanted, text)

    def test_the_fingerprint_lines_are_the_same_as_before(self):
        log = log_of(CAUSE, "  Expected: 3", "Diff in src/lib.rs:12:")
        self.assertEqual([CAUSE], ai_excerpt.error_lines(log))


class Cause(unittest.TestCase):
    def test_the_cause_is_not_lost_among_lines_that_only_look_like_errors(self):
        text = ai_excerpt.excerpt(noisy_log(), 15000)
        self.assertIn(CAUSE, text)
        self.assertLessEqual(len(text), 15000)


class Explain(unittest.TestCase):
    def sent(self, limit, data):
        seen = []

        def transport(cfg, system, user):
            seen.append(user)
            return "CAUSE: x"
        cfg = sentinel_ai.ai_config({"ai": {"provider": "ollama", "model": "m", "max_input_chars": limit, "events": ["build"]}})
        with tempfile.TemporaryDirectory() as folder:
            answer = sentinel_ai.explain("build", data, cfg, sentinel_ai.Store(Path(folder) / "ai.json"), transport=transport)
        self.assertTrue(answer["ok"], answer)
        return seen[0]

    def test_a_model_that_takes_less_than_the_excerpt_still_gets_the_cause(self):
        log = log_of("starting", CAUSE, *filler(900), "##[error]Process completed with exit code 1.")
        data = "repo: alpha\nworkflow: CI\n" + ai_excerpt.excerpt(log, 14000)
        for limit in (15000 - 2000, 4000, 1000):
            user = self.sent(limit, data)
            self.assertIn(CAUSE, user, limit)
            self.assertIn("repo: alpha", user, limit)
            self.assertIn("exit code 1", user, limit)

    def test_a_log_short_enough_for_the_excerpt_but_not_for_the_model_keeps_the_cause_too(self):
        data = "repo: alpha\n" + ai_excerpt.excerpt(log_of("starting", CAUSE, *filler(200), "##[error]Process completed with exit code 1."), 14000)
        self.assertNotIn(ai_excerpt.MARK_END, data)
        user = self.sent(1000, data)
        for wanted in ("repo: alpha", CAUSE, "exit code 1"):
            self.assertIn(wanted, user)

    def test_a_text_without_the_marks_keeps_its_end_as_before(self):
        self.assertEqual("..." + "b" * 10, sentinel_ai.sanitize_text("a " * 40 + "b" * 10, 10, keep="tail"))


if __name__ == "__main__":
    unittest.main()
