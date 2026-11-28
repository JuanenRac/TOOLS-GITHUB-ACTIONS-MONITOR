# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A hook of a runner writes where the account that watches reads, under the lock the monitor also takes."""
import argparse
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor import families  # noqa: E402,F401
from github_actions_monitor.app import toolconfig  # noqa: E402
from github_actions_monitor.families import actions as family  # noqa: E402
from github_actions_monitor.families.actions import actions_engine as engine  # noqa: E402

CONFIG = {"teamwork": {"enabled": True, "runner_hooks": True}}
ENV = {"GITHUB_REPOSITORY": "demo/app", "GITHUB_RUN_ID": "5"}


class Hook(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patch = mock.patch.object(engine, "state_file", lambda account="": self.folder / f"actions_state_{account}.json")
        patch.start()
        self.addCleanup(patch.stop)

    def test_the_command_writes_to_the_account_it_is_given(self):
        ctx = {"action": "started", "args": argparse.Namespace(account="alpha")}
        with mock.patch.object(toolconfig, "raw_config", return_value=CONFIG), mock.patch.dict(os.environ, ENV):
            self.assertEqual(family._hook_cli(ctx)[0], {"ok": True, "recorded": True})
        self.assertEqual([row["run"] for row in engine.load("alpha")["hooks"]], ["5"])
        self.assertEqual(engine.load("")["hooks"], [])

    def test_the_event_is_written_under_the_lock_of_the_system_and_never_fails_the_job(self):
        taken = []

        @contextmanager
        def lock(path, timeout=10.0):
            taken.append(Path(path).name)
            yield

        with mock.patch.object(engine.locks, "os_lock", lock):
            self.assertTrue(engine.record_hook(CONFIG, "started", ENV, account="alpha"))
        self.assertEqual(taken, ["actions_state_alpha.json"])
        with mock.patch.object(engine.locks, "os_lock", side_effect=TimeoutError):
            self.assertFalse(engine.record_hook(CONFIG, "completed", ENV, account="alpha"))


if __name__ == "__main__":
    unittest.main()
