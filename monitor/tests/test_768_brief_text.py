# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The brief for the AIs says the number of a panel once, and the command of the card `sha_pinning_required` stays whole with a long repository name."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.security import redactor  # noqa: E402
from github_actions_monitor.sentinels import sentinel_panels  # noqa: E402


class BriefText(unittest.TestCase):
    def test_the_number_of_a_panel_is_written_once(self):
        panel = {"id": "a2", "title": "A2 · Red CI", "level": "ok", "summary": "", "rows": []}
        self.assertIn("- A2 · Red CI: ok", sentinel_panels.brief_section([panel]))
        self.assertIn("- A2 Red CI: ok", sentinel_panels.brief_section([dict(panel, title="Red CI")]))

    def test_the_api_path_of_the_fix_command_is_not_cut(self):
        command = "gh api -X PUT repos/demo-owner/demo-a-repository-with-a-very-long-name/actions/permissions -F enabled=true"
        self.assertEqual(redactor.redact(command), command)

    def test_an_opaque_segment_is_still_hidden(self):
        self.assertNotIn("x" * 45, redactor.redact("repos/demo/" + "x" * 45 + "/actions/permissions"))


class ApiDocument(unittest.TestCase):
    def test_every_path_of_the_document_is_under_the_prefix(self):
        from github_actions_monitor.app import api_spec, api_v1
        paths = api_spec.document("0.0.0", experimental_routes=True)["paths"]
        self.assertEqual([p for p in paths if p != api_v1.PREFIX and not p.startswith(api_v1.PREFIX + "/")], [])


if __name__ == "__main__":
    unittest.main()
