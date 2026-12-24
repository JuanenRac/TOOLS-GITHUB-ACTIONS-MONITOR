# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""`ai models --refresh`, `ai test` and `ai doctor` send the one-use token the monitor asks for before a write (`session_guard`); the access token can also come from MONITOR_ACCESS_TOKEN_FILE."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import monitor_cli  # noqa: E402


class AiToken(unittest.TestCase):
    def test_the_posts_of_the_ai_models_are_guarded(self):
        with mock.patch.object(monitor_cli, "post_json", return_value=(200, {"ok": True, "checks": []})) as post:
            for path in ("/api/ai/doctor", "/api/ai/models/test", "/api/ai/models/refresh"):
                monitor_cli._post_ai({"base": "http://127.0.0.1:1", "timeout": 5, "token": ""}, path, {})
                self.assertIs(post.call_args.kwargs.get("guarded"), True, path)

    def test_the_file_of_the_service_gives_the_access_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "access"
            path.write_text("from-the-file\n", encoding="utf-8")
            path.chmod(0o600)
            env = {"MONITOR_ACCESS_TOKEN_FILE": str(path)}
            self.assertEqual(monitor_cli.resolve_token(env), "from-the-file")
            self.assertEqual(monitor_cli.resolve_token({**env, "MONITOR_ACCESS_TOKEN": "from-the-variable"}), "from-the-variable")
            self.assertEqual(monitor_cli.resolve_token({"MONITOR_ACCESS_TOKEN_FILE": str(path) + ".gone"}), "")


if __name__ == "__main__":
    unittest.main()
