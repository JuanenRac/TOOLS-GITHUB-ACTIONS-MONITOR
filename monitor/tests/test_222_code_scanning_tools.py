# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The code scanning alert counts by tool only when asked, from the alerts already read."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.sentinels import sentinel_security as ss  # noqa: E402


def alert(tool):
    return {"rule": {"security_severity_level": "high"}, "tool": {"name": tool}}


class ByTool(unittest.TestCase):
    def test_off_then_on(self):
        facts = {"code_scanning": {"items": [alert("CodeQL"), alert("zizmor"), alert("CodeQL")]}}
        for config, tools in ((None, None), ({"sentinels": {"security": {"signals": {"code_scanning": {"by_tool": True}}}}}, "CodeQL 2, zizmor 1")):
            found = ss.evaluate("r", facts, ss.settings(config), 0)
            self.assertEqual(found["security.code_scanning:r"]["detail"].get("tools"), tools)


if __name__ == "__main__":
    unittest.main()
