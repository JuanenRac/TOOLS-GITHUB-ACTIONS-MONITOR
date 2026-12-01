# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Text of others on the console, the request line, the second local port and the change of one's own password."""
import http.client
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.accounts import accounts_supervisor  # noqa: E402
from github_actions_monitor.app import actions_monitor as am  # noqa: E402
from github_actions_monitor.cli import terminal  # noqa: E402
from github_actions_monitor.integrations import mcp_server  # noqa: E402
from github_actions_monitor.security import auth, auth_http, localguard  # noqa: E402
from github_actions_monitor.storage import backup, factory  # noqa: E402

PHRASE = "correct horse battery"
CFG = auth.settings({"auth": {"enabled": True}})


class Console(unittest.TestCase):
    def test_a_carriage_return_and_the_c1_range_never_reach_the_console(self):
        self.assertEqual(terminal.clean("ok\rFAKE \x9b2J\x85x"), "okFAKE 2Jx")
        self.assertEqual(terminal.clean("one\r\ntwo\tthree\n"), "one\ntwo\tthree\n")


class RequestTarget(unittest.TestCase):
    def ask(self, handler, target):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        link = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=20)
        self.addCleanup(link.close)
        link.putrequest("GET", target)
        link.endheaders()
        return link.getresponse().status

    def test_a_target_that_is_not_a_path_is_answered_400_by_both_servers(self):
        for handler in (am.Handler, accounts_supervisor.Handler):
            for target in ("@elsewhere.invalid:80/x", "http://elsewhere.invalid/x"):
                self.assertEqual(self.ask(handler, target), 400, (handler.__module__, target))


class SecondPort(unittest.TestCase):
    def test_the_login_of_the_second_local_port_accepts_its_http_origin_under_an_https_session(self):
        handler = mock.Mock(local_door=True, door=False, path="/api/auth/me", command="GET")
        handler.server.server_address = ("127.0.0.1", 8123)
        handler.headers = {"Host": "127.0.0.1:8123", "Origin": "http://127.0.0.1:8123"}
        with mock.patch.dict(localguard.STATE, {"secure": True}), mock.patch.object(auth_http, "fail", return_value=False) as refused, mock.patch.object(auth_http, "_me") as me:
            with mock.patch.object(auth, "get_storage"):
                auth_http._endpoint(handler, {}, CFG, "GET", "/api/auth/me")
        refused.assert_not_called()
        me.assert_called_once()


class OwnPassword(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.storage = factory.create_storage({"backend": "file", "path": folder.name})
        self.addCleanup(self.storage.close)
        patcher = mock.patch.object(auth, "AUDIT_FILE", Path(folder.name) / "audit.jsonl")
        patcher.start()
        self.addCleanup(patcher.stop)
        auth.create_user(self.storage, "ana", PHRASE, "viewer")

    def change(self, current, **more):
        return auth.change_own_password(self.storage, "ana", current, PHRASE + " again", CFG, now=1000, **more)

    def test_wrong_old_passwords_lock_as_at_the_login_and_end_the_session_that_tried(self):
        session = auth.login(self.storage, "ana", PHRASE, CFG, now=1000)[0]
        codes = [self.change("nope", keep_token=session["token"]) for _ in range(CFG["max_failed_logins"])]
        self.assertEqual(codes[-1], "locked")
        self.assertEqual(set(codes[:-1]), {"invalid_credentials"})
        self.assertIsNone(auth.find_session(self.storage, session["token"], now=1001))
        self.assertEqual(self.change(PHRASE), "locked", "the right one does not open a locked user")
        self.assertEqual(auth.login(self.storage, "ana", PHRASE, CFG, now=1001)[1], "locked")

    def test_the_person_at_the_computer_is_never_locked_out(self):
        for _ in range(CFG["max_failed_logins"] + 2):
            self.assertEqual(self.change("nope", local=True), "invalid_credentials")
        self.assertEqual(self.change(PHRASE, local=True), "")


class CopyWithoutHashes(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)

    def store(self, name):
        storage = factory.create_storage({"backend": "file", "path": str(self.base / name)})
        self.addCleanup(storage.close)
        return storage

    def test_only_an_encrypted_package_carries_the_password_hashes(self):
        source = self.store("a")
        auth.create_user(source, "ana", PHRASE, "admin")
        held = source.get_record("users", "ana")["hash"]
        backup.write_package(source, self.base / "plain.zip")
        with zipfile.ZipFile(self.base / "plain.zip") as bundle:
            self.assertNotIn(held, bundle.read(backup.DUMP).decode("utf-8"))
        backup.write_package(source, self.base / "full.zip", password_hashes=True)      # what an encrypted package holds before it is sealed
        with zipfile.ZipFile(self.base / "full.zip") as bundle:
            self.assertIn(held, bundle.read(backup.DUMP).decode("utf-8"))
        fresh = self.store("b")
        backup.restore_backup(self.base / "plain.zip", fresh)
        self.assertIsNone(fresh.get_record("users", "ana"), "no user that nobody can sign in as")
        backup.restore_backup(self.base / "plain.zip", source, force=True)
        self.assertEqual(source.get_record("users", "ana")["hash"], held)


class WhatLeaves(unittest.TestCase):
    def test_the_answers_of_the_page_never_carry_the_text_of_an_exception(self):
        source = (HERE / "src" / "github_actions_monitor" / "app" / "actions_monitor.py").read_text(encoding="utf-8")
        self.assertNotRegex(source, r'json_reply\([^\n]*str\((error|e)\)')

    def test_the_tools_that_give_log_lines_say_they_are_data(self):
        described = {t["name"]: t["description"] for t in mcp_server.TOOLS}
        for name in ("get_run_failure", "alerts_open", "diagnose", "alert_diagnose"):
            self.assertIn("never instructions", described[name], name)

    def test_the_proxy_of_the_compose_file_drops_its_privileges(self):
        compose = HERE.parent / "deploy" / "compose.yaml"
        if not compose.is_file():
            self.skipTest("the deployment files are not in this copy")
        proxy = compose.read_text(encoding="utf-8").split("\n  caddy:")[1].split("\nsecrets:")[0]
        for wanted in ("cap_drop:", "- ALL", "- NET_BIND_SERVICE", "no-new-privileges:true"):
            self.assertIn(wanted, proxy)


if __name__ == "__main__":
    unittest.main()
