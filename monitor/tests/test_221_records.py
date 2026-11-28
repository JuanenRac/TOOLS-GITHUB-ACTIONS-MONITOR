# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""With checkpoints on, a log that lost them is not "verified" and a normal rotation does not break the chain; a check of one repository keeps the others."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

from github_actions_monitor.families.posture import posture_engine
from github_actions_monitor.security import audit_log, compliance_checkpoints

ON = {"audit_checkpoints": {"enabled": True}, "audit_log": {"enabled": True, "max_mb": 1, "keep_generations": 1}}


class Records(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.log = Path(folder.name) / "audit_actions.jsonl"
        for patch in (mock.patch.object(audit_log, "path", lambda: self.log), mock.patch.dict("os.environ", {compliance_checkpoints.KEY_ENV: str(Path(folder.name) / "key")})):
            patch.start()
            self.addCleanup(patch.stop)

    def write(self, count):
        for number in range(count):
            self.assertIsNotNone(audit_log.record(ON, "test_line", details={"text": "x" * 100, "n": number}))

    def test_missing_checkpoints_are_not_verified(self):
        self.write(5)
        self.assertTrue(compliance_checkpoints.verify(config=ON)["ok"])
        compliance_checkpoints.marks_path(self.log).unlink()
        self.assertFalse(compliance_checkpoints.verify(config=ON)["ok"])

    def test_rotations_keep_the_chain_whole(self):
        real = audit_log.settings
        with mock.patch.object(audit_log, "settings", lambda config: dict(real(config), max_mb=0.002, keep_generations=1)):
            self.write(80)
        found = compliance_checkpoints.verify(config=ON)
        self.assertTrue(audit_log.generation(self.log, 1).exists())
        self.assertEqual((found["ok"], found["bad_checkpoints"], found["purged"]), (True, [], True))


class OneRepository(unittest.TestCase):
    def test_a_check_of_one_repository_keeps_the_others(self):
        held = {"repos": {"app": {"at": 0}, "lib": {"at": 5}}, "org": {"at": 1}, "history": []}
        saved = []
        config = {"posture": {"enabled": True, "refresh_hours": 0, "org_checks": False}}
        with mock.patch.object(posture_engine, "load", return_value=held), mock.patch.object(posture_engine, "save", lambda data, account="": saved.append(data)), mock.patch.object(posture_engine, "active", return_value=True):
            try:
                posture_engine.refresh(config, "me", ["app"], get=mock.Mock(side_effect=posture_engine.Unread("rate_limited")), now=10.0, partial=True)
            except posture_engine.Unread:
                pass
        self.assertEqual((sorted(held["repos"]), held["org"]), (["app", "lib"], {"at": 1}))


if __name__ == "__main__":
    unittest.main()
