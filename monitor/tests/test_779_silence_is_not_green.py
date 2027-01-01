# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A monitor that stops answering is never drawn as "nothing red", its edition is asked for and not guessed, a call to this computer never goes through a proxy, and the journal of a database
moves with it."""
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor import i18n  # noqa: E402
from github_actions_monitor.ui import tui  # noqa: E402
from github_actions_monitor.util import exclusive, rootmigrate  # noqa: E402


class Answer(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def serving(lite):
    def fake(url, timeout=0):
        if "/api/health" in url:
            return Answer(json.dumps({"ok": True, "lite": lite, "loaded": True, "offline": False}).encode())
        if "/api/sentinel" in url:
            return Answer(json.dumps({"data": {"a2": {"red": [{"repo": "demo", "workflow": "CI", "streak": 2}]}}}).encode())
        return Answer(json.dumps({"data": {"repos": ["demo"], "active": []}}).encode())
    return fake


def gone(url, timeout=0):
    raise OSError("refused")


class TerminalView(unittest.TestCase):
    def test_a_monitor_that_stops_answering_keeps_what_was_read_and_says_since_when(self):
        picture = tui.Picture(8765, clock=lambda: 0)
        with mock.patch.object(tui.netguard, "local_open", serving(False)):
            picture.refresh()
        with mock.patch.object(tui.netguard, "local_open", gone):
            picture.refresh()
        self.assertEqual(picture.data["repos"], ["demo"])
        self.assertEqual(len(picture.snap["a2"]["red"]), 1)
        self.assertEqual(picture.silent_since, 0)
        if tui.rich_available():
            from rich.console import Console
            out = io.StringIO()
            Console(file=out, width=200).print(picture.render())
            self.assertIn(i18n.t("tui.no_answer", time="")[:20], out.getvalue())

    def test_the_edition_is_asked_for_and_not_guessed_from_the_port(self):
        with mock.patch.object(tui.netguard, "local_open", serving(False)):
            picture = tui.Picture(8766).refresh()
        self.assertFalse(picture.lite)
        self.assertEqual(len(picture.snap["a2"]["red"]), 1)


class Health(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = json.dumps({"ok": True, "version": "1", "uptime_seconds": 1, "loaded": True, "lite": False, "offline": False, "degraded": 0}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Proxy(unittest.TestCase):
    def test_a_running_monitor_is_found_with_a_proxy_in_the_environment(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Health)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        proxy = {"http_proxy": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9", "no_proxy": "", "NO_PROXY": ""}
        with mock.patch.dict(os.environ, proxy), mock.patch("urllib.request._opener", None):
            self.assertTrue(exclusive.monitor_on(server.server_address[1]))


class Journal(unittest.TestCase):
    def test_the_journal_of_a_database_moves_with_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            names = ("storage.sqlite3", "storage.sqlite3-wal", "storage.sqlite3-shm")
            for name in names:
                (Path(tmp) / name).write_bytes(b"x")
            self.assertEqual(sorted(source.name for source, _d in rootmigrate.plan(tmp)), sorted(names))


if __name__ == "__main__":
    unittest.main()
