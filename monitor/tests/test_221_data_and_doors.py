# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A history that cannot be read is never written over, a declared proxy does not count as one visitor, a request that keeps dripping is cut, and the process of an account counts the people who decide."""
import json
import socket
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

from github_actions_monitor.app import actions_monitor as am
from github_actions_monitor.families.traffic import traffic_engine as traffic
from github_actions_monitor.security import auth, auth_http, localguard
from github_actions_monitor.util import exclusive


class TrafficHistory(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patch = mock.patch.object(traffic, "state_file", lambda account="": self.folder / "traffic.json")
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_damaged_history_is_kept_aside_and_never_written_over(self):
        for text in ('{"repos": {"o/a": {"days": ', json.dumps({"repos": {"o/a": {"days": []}}})):
            (self.folder / "traffic.json").write_text(text, encoding="utf-8")
            self.assertEqual(traffic.load(), {"repos": {}})
            self.assertEqual(traffic.load_to_write(), {"repos": {}})
            aside = list(self.folder.glob("traffic.json.damaged-*"))
            self.assertEqual([p.read_text(encoding="utf-8") for p in aside], [text])
            self.assertFalse((self.folder / "traffic.json").exists())
            aside[0].unlink()

    def test_a_history_that_cannot_be_read_now_is_not_replaced(self):
        with mock.patch.object(traffic.state_io, "load_json", side_effect=PermissionError("busy")):
            self.assertIsNone(traffic.load_to_write())
        (self.folder / "traffic.json").unlink(missing_ok=True)
        self.assertEqual(traffic.load_to_write(), {"repos": {}})


class Doors(unittest.TestCase):
    def test_the_declared_proxy_does_not_count_as_one_address(self):
        with mock.patch.dict(localguard.STATE, {"proxy_nets": localguard.proxy_networks(["172.29.77.250"])}):
            server = exclusive.BoundedThreads()
            self.assertFalse(server._counted_for("172.29.77.250"))
            self.assertTrue(server._counted_for("192.168.1.20"))

    def test_a_request_that_drips_is_cut_at_the_deadline(self):
        class Handler(exclusive.RequestDeadline, BaseHTTPRequestHandler):
            timeout = 5
            request_deadline = 1

            def log_message(self, *args):
                pass

        class Server(ThreadingHTTPServer):
            daemon_threads = True

        server = Server(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        client = socket.create_connection(server.server_address, timeout=5)
        self.addCleanup(client.close)
        client.sendall(b"GET / HTTP/1.1\r\n")
        client.settimeout(0.2)
        began = time.monotonic()
        closed = False
        while not closed and time.monotonic() - began < 10:
            try:
                client.sendall(b"a")      # one byte now and then: no single read ever times out
                closed = client.recv(4096) is not None      # an answer or the end of the connection: the thread was given back
            except TimeoutError:
                continue
            except OSError:
                closed = True
        self.assertTrue(closed)
        self.assertLess(time.monotonic() - began, 5)


class People(unittest.TestCase):
    def test_the_process_of_an_account_counts_the_global_users(self):
        users = [{"active": True, "role": "admin"}, {"active": True, "role": "admin"}, {"active": True, "role": "viewer"}]
        with mock.patch.dict("os.environ", {auth_http.CHILD_ENV: "1"}), mock.patch.object(auth, "list_users", return_value=users), mock.patch.object(auth, "get_storage", return_value=None):
            self.assertEqual(am.ai_people({"auth": {"enabled": False}}), 2)


if __name__ == "__main__":
    unittest.main()
