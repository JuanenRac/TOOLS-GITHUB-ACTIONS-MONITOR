# GitHub Actions Monitor - a batch fires only what was asked for, once.
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""`gha_dispatch_all.py dispatch` with a double of `gh`: an empty selection, no answer to the question, a cut read after the dispatch and an interrupted batch."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401 - makes the package importable and keeps the tests away from the real files

from github_actions_monitor.cli import gha_dispatch_all as gd

NAMES = list(gd.TARGETS)[:3]
SHA = "a" * 40


class FakeGh:
    """`gh run list` and `gh workflow run`. `run_error` is raised by the dispatch; `accepted` says whether GitHub took it all the same; `list_errors` are raised by the
    reads made after a dispatch."""

    def __init__(self, run_error=None, accepted=True, list_errors=0):
        self.run_error, self.accepted, self.list_errors = run_error, accepted, list_errors
        self.fired, self.runs = [], []

    def gh(self, *args, check=True):
        if args[:2] == ("workflow", "run"):
            self.fired.append(args)
            if self.accepted:
                self.runs.insert(0, {"databaseId": 100 + len(self.fired), "event": "workflow_dispatch", "headSha": SHA, "attempt": 1})
            if self.run_error:
                raise self.run_error
            return ""
        if self.fired and self.list_errors:
            self.list_errors -= 1
            raise RuntimeError("HTTP 502")
        return json.dumps(self.runs)


def quiet():
    return contextlib.redirect_stdout(io.StringIO())


class Batch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for patch in (mock.patch.object(gd, "BATCH_DIR", self.folder), mock.patch.object(gd.time, "sleep"),
                      mock.patch.object(gd, "local_head", return_value=(SHA, "")), mock.patch.object(gd, "ci_green", return_value=(True, [], 0)),
                      mock.patch.object(gd, "preflight", return_value=[]), mock.patch.object(gd, "rate_remaining", return_value=5000)):
            patch.start()
            self.addCleanup(patch.stop)

    def run_batch(self, fake, names=None):
        with mock.patch.object(gd, "gh", fake.gh), quiet():
            return gd.run_batch(names or NAMES[:1], False, True, sleep_fn=lambda _s: None)

    def dispatch(self, fake, answer=None, **over):
        args = mock.Mock(**{"only": NAMES, "ecosystem": None, "profile": None, "go": True, "real": False, "min_rate": None, "no_canary": True, "confirm": None, **over})
        closed = EOFError() if answer is None else None
        with mock.patch.object(gd, "gh", fake.gh), mock.patch("builtins.input", side_effect=closed, return_value=answer), quiet():
            return gd.cmd_dispatch(args)

    def saved(self):
        return json.loads(next(self.folder.glob("batch_*.json")).read_text(encoding="utf-8"))["targets"]

    # an empty selection
    def test_an_empty_only_is_not_everything(self):
        with self.assertRaises(SystemExit):
            gd.pick([])
        self.assertEqual(gd.pick(None), list(gd.TARGETS))

    def test_the_command_line_refuses_only_without_values(self):
        with mock.patch.object(sys, "argv", ["x", "dispatch", "--only", "--go"]), mock.patch.object(gd.workspace, "workspace_root"), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            gd.main()
        self.assertEqual(raised.exception.code, 2)

    # nothing without a yes
    def test_a_closed_input_fires_nothing(self):
        fake = FakeGh()
        self.assertEqual(self.dispatch(fake), 3)
        self.assertEqual(fake.fired, [])

    def test_the_wrong_number_fires_nothing(self):
        for over in ({"answer": "y"}, {"answer": "2"}, {"confirm": 2}):
            fake = FakeGh()
            self.assertEqual(self.dispatch(fake, **over), 3, over)
            self.assertEqual(fake.fired, [], over)

    def test_the_right_number_fires_and_records(self):
        fake = FakeGh()
        self.assertIsNone(self.dispatch(fake, answer="3"))
        self.assertEqual(len(fake.fired), 3)
        self.assertEqual(sorted(self.saved()), sorted(NAMES))

    def test_without_a_profile_the_first_goes_alone(self):
        fake = FakeGh()
        with mock.patch.object(gd, "wait_canary", return_value="failure"):
            self.assertEqual(self.dispatch(fake, confirm=3, no_canary=False), 1)
        self.assertEqual(len(fake.fired), 1)

    # once issued, never again without looking
    def test_a_failed_read_after_the_dispatch_does_not_fire_twice(self):
        fake = FakeGh(list_errors=1)
        info = self.run_batch(fake)["targets"][NAMES[0]]
        self.assertEqual((len(fake.fired), info["run"]), (1, 101))

    def test_a_time_limit_after_github_accepted_it_does_not_fire_twice(self):
        fake = FakeGh(run_error=subprocess.TimeoutExpired("gh", 90))
        info = self.run_batch(fake)["targets"][NAMES[0]]
        self.assertEqual((len(fake.fired), info["run"]), (1, 101))

    def test_when_it_cannot_be_checked_it_is_unknown_and_left_alone(self):
        fake = FakeGh(run_error=subprocess.TimeoutExpired("gh", 90), list_errors=1000)
        info = self.run_batch(fake)["targets"][NAMES[0]]
        self.assertTrue(info["unknown"])
        self.assertEqual(len(fake.fired), 1)

    def test_a_refusal_with_no_run_is_retried_once(self):
        fake = FakeGh(run_error=RuntimeError("HTTP 422"), accepted=False)
        info = self.run_batch(fake)["targets"][NAMES[0]]
        self.assertEqual((len(fake.fired), "failed" in info), (2, True))

    def test_the_retry_takes_a_run_that_appeared_late(self):
        fake = FakeGh(run_error=RuntimeError("HTTP 502"), accepted=False)

        def late(_seconds):
            fake.runs.insert(0, {"databaseId": 7, "event": "workflow_dispatch", "headSha": SHA, "attempt": 1})

        with mock.patch.object(gd, "gh", fake.gh), quiet():
            info = gd.run_batch(NAMES[:1], False, True, sleep_fn=late)["targets"][NAMES[0]]
        self.assertEqual((len(fake.fired), info["run"]), (1, 7))

    # a cut in the middle
    def test_an_interrupted_batch_keeps_what_was_fired(self):
        fake = FakeGh()
        with mock.patch.object(gd, "ci_green", side_effect=[(True, [], 0), KeyboardInterrupt()]), self.assertRaises(KeyboardInterrupt):
            self.dispatch(fake, confirm=3)
        self.assertEqual(self.saved()[NAMES[0]]["run"], 101)

    def test_a_failed_read_of_the_ci_skips_that_target_only(self):
        fake = FakeGh()
        with mock.patch.object(gd, "ci_green", side_effect=[RuntimeError("HTTP 502"), (True, [], 0)]):
            targets = self.run_batch(fake, NAMES[:2])["targets"]
        self.assertIn("skipped", targets[NAMES[0]])
        self.assertEqual(targets[NAMES[1]]["run"], 101)

    def test_the_wait_for_the_first_survives_a_failed_read(self):
        states = [RuntimeError("HTTP 502"), ("completed", "success", "u", [])]

        def state(_repo, _run):
            value = states.pop(0)
            if isinstance(value, Exception):
                raise value
            return value

        self.assertEqual(gd.wait_canary("R", 1, 100, state_fn=state, sleep_fn=lambda _s: None, clock=lambda: 0), "success")


if __name__ == "__main__":
    unittest.main()
