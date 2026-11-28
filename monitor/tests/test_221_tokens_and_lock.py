# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A login variable is never sent to another server, a preview of an action takes no writer lock, and each account has its own."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

from github_actions_monitor.integrations import ghactions
from github_actions_monitor.integrations.external_ci import extci_engine
from github_actions_monitor.security import secret_backends


class Logins(unittest.TestCase):
    def test_another_login_is_never_the_token_of_a_source(self):
        for name in ("GH_ENTERPRISE_TOKEN", "VAULT_TOKEN", "aws_secret_access_key", "SOPS_AGE_KEY", "Azure_Client_Secret"):
            self.assertEqual(extci_engine.parse(f"gitlab;repo=app;url=https://ci.example.org;project=g/a;token_env={name}"), (None, "token_env"))

    def test_vault_never_gets_the_token_of_github(self):
        cfg = {"vault": {"addr": "https://vault.example.org", "path": "secret/data/m", "field": "k", "token_env": "GH_TOKEN"}}
        with self.assertRaises(secret_backends.BackendError):
            secret_backends.read_vault(cfg, {"GH_TOKEN": "x"}, opener=mock.Mock())


class Preview(unittest.TestCase):
    def test_a_look_at_the_lock_leaves_no_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ghactions.LOCK_NAME
            self.assertEqual(ghactions.writer_state({}, env={}, lock_path=path, take=False), ("writer", ""))
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
