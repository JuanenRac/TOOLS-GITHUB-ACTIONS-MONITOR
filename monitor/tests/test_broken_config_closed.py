# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A configuration file that cannot be read for a moment must not switch off what the person switched on."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.accounts import accounts_supervisor  # noqa: E402
from github_actions_monitor.app import toolconfig  # noqa: E402
from github_actions_monitor.security import auth_http  # noqa: E402

GOOD = json.dumps({"auth": {"enabled": True}, "github_owner": "acme"})


class BrokenFile(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cfg_"))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        self.file = self.tmp / "actions_monitor.json"
        patch = mock.patch.object(toolconfig, "CONFIG_FILE", self.file)
        patch.start()
        self.addCleanup(toolconfig.forget)
        self.addCleanup(patch.stop)
        toolconfig.forget()

    def read(self, text):
        self.file.write_text(text, encoding="utf-8")
        toolconfig.forget()
        return toolconfig.raw_config()

    def test_a_file_cut_in_half_keeps_the_last_good_reading(self):
        self.assertTrue(self.read(GOOD)["auth"]["enabled"])
        self.assertTrue(self.read(GOOD[:12])["auth"]["enabled"])
        self.assertFalse(toolconfig.unreadable())

    def test_never_read_is_not_the_template_and_is_said(self):
        self.assertEqual(self.read('{"auth":'), {})
        self.assertTrue(toolconfig.unreadable())

    def test_the_door_of_the_team_mode_stays_shut_for_the_network(self):
        self.read('{"auth":')
        answered = []
        handler = mock.Mock(path="/api/status", json=lambda body, code=200: answered.append(code))
        with mock.patch.object(auth_http, "at_this_computer", return_value=False), mock.patch.object(auth_http, "gate", return_value=True):
            self.assertFalse(accounts_supervisor.Handler.team_gate(handler))
        self.assertEqual(answered, [503])


if __name__ == "__main__":
    unittest.main()
