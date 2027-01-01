# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A wrong figure, a failed send, an unreadable repository or a foreign folder never turn a protection off or an unknown into "fine"."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.integrations import notifiers, notify_dedupe, remote_workflows, reports  # noqa: E402
from github_actions_monitor.security import lint_reach, safe_programs  # noqa: E402
from github_actions_monitor.sentinels import sentinel_ai  # noqa: E402


class AiSettings(unittest.TestCase):
    def test_a_figure_written_wrong_keeps_the_switches(self):
        cfg = sentinel_ai.ai_config({"airgapped": True, "ai": {"provider": "none", "timeout_seconds": "60s"}})
        self.assertTrue(cfg["airgapped"])
        self.assertEqual(cfg["timeout_seconds"], sentinel_ai.AI_DEFAULTS["timeout_seconds"])


class Notices(unittest.TestCase):
    def test_a_notice_that_failed_is_tried_again(self):
        config = {"notify": {"enabled": True, "dedupe_ledger": True, "events": ["red_new"], "channels": {"discord": {"enabled": True, "url_env": "X"}}}}
        event = {"kind": "red_new", "repo": "demo", "text": "red 776", "owner": "main"}
        with mock.patch.object(notifiers, "check_channel", return_value=None), mock.patch.object(notifiers, "send_channel", return_value={"channel": "discord", "ok": False, "reason": "offline"}) as send, \
                mock.patch.object(notify_dedupe, "_save"):
            notifiers.notify(config, event)
            notifiers.notify(config, event)
        self.assertEqual(send.call_count, 2)

    def test_a_token_with_a_space_never_escapes(self):
        with mock.patch.dict(os.environ, {"TOKEN_776": "12 34"}):
            result = notifiers.send_channel("telegram", {"enabled": True, "token_env": "TOKEN_776", "chat_id": "1"}, {"text": "x"})
        self.assertFalse(result["ok"])
        self.assertNotIn("12 34", str(result))


class Unreadable(unittest.TestCase):
    @staticmethod
    def reader(repo_visible):
        def read(endpoint):
            if endpoint.count("/") == 2 and repo_visible:
                return {"name": "demo"}
            raise RuntimeError("HTTP 404 not found")
        reader = remote_workflows.Reader(read, lambda: "me")
        reader.refresh("demo", 5)
        return reader.entries["demo"]

    def test_a_repository_that_cannot_be_seen_is_not_without_workflows(self):
        self.assertEqual(self.reader(False)["state"], "not_evaluable")
        self.assertEqual(self.reader(True)["state"], "ok")

    def test_a_timeout_is_not_a_repository_without_release(self):
        self.assertFalse(reports._absent(RuntimeError("the read timed out")))
        self.assertTrue(reports._absent(RuntimeError("HTTP 404 not found")))


class ForeignFolder(unittest.TestCase):
    def test_the_programs_of_signatures_and_of_fetches_are_switched_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True, capture_output=True)
            for key, value in (("gpg.program", "evil"), ("core.sshCommand", "evil"), ("log.showSignature", "true")):
                subprocess.run(["git", "-C", tmp, "config", key, value], check=True, capture_output=True)
            for key in ("gpg.program", "core.sshCommand", "log.showSignature"):
                self.assertEqual(safe_programs.git(tmp, "config", "--get", key).stdout.decode().strip(), "false", key)


class Reach(unittest.TestCase):
    def test_a_job_of_one_repository_is_not_unreachable(self):
        from github_actions_monitor.security import lint_tree
        root, _problems = lint_tree.parse("on: pull_request_target\njobs:\n  a:\n    if: github.repository == 'acme/app'\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo\n".splitlines())
        job = lint_tree.jobs(root)[0][1]
        self.assertEqual(lint_reach.gate(job, ["pull_request_target"])[0], "open")


if __name__ == "__main__":
    unittest.main()
