# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""With several accounts, each one exports its own log of actions with its own cursor and takes its own writer lock, and the process that serves them holds their restrictions before anything else.
Each account is a process of its own, as in the supervisor, and none of these tests touches the network."""
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.accounts import accounts_supervisor  # noqa: E402
from github_actions_monitor.app import actions_monitor as am  # noqa: E402

PREAMBLE = ("import json, sys\nsys.path.insert(0, sys.argv[1])\nfrom github_actions_monitor.accounts import account_child\n"
            "account_child.redirect(sys.argv[2], sys.argv[3])\n")


class Accounts(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)

    def command(self, body, account, *more):
        return [sys.executable, "-c", PREAMBLE + body, str(HERE / "src"), account, str(self.base / "accounts"), *more]

    def run_as(self, body, account, *more):
        done = subprocess.run(self.command(body, account, *more), capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr[-800:])
        return done.stdout.strip().splitlines()[-1]

    def test_two_accounts_export_to_one_place_without_sending_a_line_twice(self):
        out = self.base / "export.jsonl"
        body = ("from github_actions_monitor.security import audit_log\nfrom github_actions_monitor.integrations import compliance_audit_export as export\n"
                "for i in range(int(sys.argv[5])):\n    audit_log.record({}, 'settings_change', user='u', account=sys.argv[2], target=f't{i}')\n"
                "state = export.run({'audit_export': {'enabled': True, 'target': 'file', 'path': sys.argv[4]}})\nprint(json.dumps(state))\n")
        states = [json.loads(self.run_as(body, account, str(out), str(lines))) for account, lines in (("alpha", 3), ("beta", 3), ("alpha", 0), ("beta", 0), ("alpha", 0), ("beta", 0))]
        self.assertEqual([(s["sent"], s["lost"], s["last_error"]) for s in states], [(3, 0, "")] * 6)
        sent = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sorted((e["account"], e["target"]) for e in sent), [(a, f"t{i}") for a in ("alpha", "beta") for i in range(3)])

    def test_each_account_has_its_own_writer_and_one_account_has_only_one(self):
        body = "from github_actions_monitor.integrations import ghactions\nprint(ghactions.writer_state({}, env={})[0], flush=True)\n"
        holder = subprocess.Popen(self.command(body + "sys.stdin.read()\n", "alpha"), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        guard = threading.Timer(300, holder.kill)      # never leaves the suite waiting
        guard.start()
        try:
            self.assertEqual(holder.stdout.readline().strip(), "writer")
            self.assertEqual(self.run_as(body, "beta"), "writer")
            self.assertEqual(self.run_as(body, "alpha"), "observer")
        finally:
            guard.cancel()
            holder.communicate(timeout=120)


class SupervisorStart(unittest.TestCase):
    def test_the_restrictions_of_the_accounts_are_armed_before_the_supervisor_does_anything(self):
        class Armed(Exception):
            pass

        with mock.patch.object(accounts_supervisor, "arm_union", side_effect=Armed), mock.patch.object(am, "network_setup") as listen:
            with self.assertRaises(Armed):
                am.supervisor_main([])
        listen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
