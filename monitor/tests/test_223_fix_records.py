# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Checkpoints taken away are seen, the process that serves several accounts holds their restrictions, an account holds its own from its start, the export waits for its lock, an alias of git given on
the line is refused and the digest of a report covers the approved summary."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.accounts import accounts, accounts_supervisor  # noqa: E402
from github_actions_monitor.integrations import compliance_audit_export as export  # noqa: E402
from github_actions_monitor.reporting import report_builder, report_service  # noqa: E402
from github_actions_monitor.security import audit_log, compliance_checkpoints as marks, compliance_guard  # noqa: E402

SIGNED = {"audit_checkpoints": {"enabled": True}}
NOW = 1_800_000_000


class Witness(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.log = root / "log" / "audit_actions.jsonl"
        self.log.parent.mkdir()
        audit_log.FILE = self.log
        audit_log._last.update(path=None, hash="")
        self.addCleanup(lambda: (setattr(audit_log, "FILE", None), audit_log._last.update(path=None, hash="")))
        patch = mock.patch.dict(os.environ, {marks.KEY_ENV: str(root / "keys" / "audit.key")})
        patch.start()
        self.addCleanup(patch.stop)
        marks._SINCE.clear()

    def write(self, count, start=0, step=1):
        for i in range(start, start + count):
            audit_log.record(SIGNED, "settings_change", "root", "admin", "alpha", "settings", details={"settings": [f"a.b{i}"]}, now=NOW + i * step)

    def why(self):
        return [item["why"] for item in marks.verify(config=SIGNED)["bad_checkpoints"]]

    def test_a_normal_log_verifies(self):
        self.write(4, step=4000)
        self.assertEqual(self.why(), [])
        self.assertTrue(marks.witness_path(self.log).is_file())
        self.assertNotEqual(marks.witness_path(self.log).parent, self.log.parent)

    def test_taking_away_the_tail_of_the_checkpoints_is_seen_even_after_newer_lines(self):
        self.write(4, step=4000)
        path = marks.marks_path(self.log)
        kept = path.read_text(encoding="utf-8").splitlines()
        self.assertGreater(len(kept), 1)
        path.write_text(kept[0] + "\n", encoding="utf-8")
        self.assertIn("checkpoints_cut", self.why())
        self.write(1, start=10, step=4000)
        self.assertIn("checkpoints_cut", self.why())


class Supervisor(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        before = dict(compliance_guard.STATE, addresses=set(compliance_guard.STATE["addresses"]))
        self.addCleanup(lambda: compliance_guard.STATE.update(before))
        compliance_guard.reset()

    def account(self, name, security):
        path = accounts.config_path(name, self.base)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"security": security}), encoding="utf-8")

    def test_the_union_of_the_accounts(self):
        self.account("alpha", {"read_only_strict": True})
        self.account("beta", {"egress_policy": "github_only"})
        with mock.patch.object(compliance_guard, "install"):
            self.assertTrue(accounts_supervisor.arm_union(self.base))
        self.assertEqual((compliance_guard.STATE["strict"], compliance_guard.STATE["policy"]), (True, "github_only"))

    def test_nothing_restricted_changes_nothing(self):
        self.account("alpha", {})
        with mock.patch.object(compliance_guard, "install") as install:
            self.assertFalse(accounts_supervisor.arm_union(self.base))
        install.assert_not_called()

    def test_an_account_holds_its_own_from_its_start(self):
        self.account("alpha", {"read_only_strict": True})
        script = ("import sys; sys.path.insert(0, sys.argv[1])\nfrom github_actions_monitor.accounts import account_child\nfrom github_actions_monitor.security import compliance_guard as g\n"
                  "account_child.redirect('alpha', sys.argv[2])\nprint(g.status()['enforced'], g.status()['read_only_strict'])\n")
        done = subprocess.run([sys.executable, "-c", script, str(HERE / "src"), str(self.base)], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr[-800:])
        self.assertEqual(done.stdout.split()[-2:], ["True", "True"])


class Export(unittest.TestCase):
    def test_the_state_is_read_and_written_under_its_lock(self):
        held, seen = [], []

        @contextmanager
        def lock(path, timeout=None):
            held.append(Path(path))
            try:
                yield
            finally:
                held.pop()

        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder) / "state.json"
            real = export.load_state
            with mock.patch.object(export.locks, "os_lock", lock), mock.patch.object(export, "load_state", lambda where=None: seen.append(list(held)) or real(where)):
                config = {"compliance_export": {"enabled": True, "target": "file", "path": str(Path(folder) / "out.jsonl")}}
                export.run(config, where=state, log=Path(folder) / "none.jsonl", now=NOW)
        self.assertTrue(seen and seen[0] == [state], seen)


class GitAlias(unittest.TestCase):
    def test_an_alias_on_the_line_is_refused_while_strict(self):
        with mock.patch.dict(compliance_guard.STATE, {"strict": True, "policy": "default"}):
            self.assertEqual(compliance_guard.command_refusal(["git", "-c", "alias.up=push", "up"]), "read_only_strict")
            self.assertEqual(compliance_guard.command_refusal(["git", "status"]), "")


class Digest(unittest.TestCase):
    def test_the_digest_covers_the_approved_summary(self):
        seen = []
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            with mock.patch.object(report_service, "pending_summary", lambda account, base=None: {"text": "all well", "origin": "edited", "at": 1}), \
                    mock.patch.object(report_service.render, "page", lambda doc, language: seen.append(doc) or "x"), \
                    mock.patch.object(report_service.render, "markdown", lambda doc, language: "x"):
                report_service.run({}, "alpha", {}, [], {}, now=NOW, base=base, lang="en")
        doc = seen[0]
        self.assertEqual(doc["report_digest"], report_builder.digest_of(doc))
        self.assertNotEqual(doc["report_digest"], report_builder.digest_of({k: v for k, v in doc.items() if k != "summary"}))


if __name__ == "__main__":
    unittest.main()
