# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The demo monitor (tools/demo_monitor.py) says it is fit to serve. It has no refresh loop, and its deep health check read that as a dead loop: the supervisor of the accounts demo then drew every
account as "stuck (cycle not advancing)" in the pictures of the documentation."""
import json
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DEMO = HERE.parent / "tools" / "demo_monitor.py"
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402


@unittest.skipUnless(DEMO.is_file(), "the tools of the repository are not in this copy")
class TheDemoIsNotStuck(unittest.TestCase):
    def test_the_deep_health_check_of_the_demo_answers_200_with_a_cycle_that_is_not_stuck(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        child = subprocess.Popen([sys.executable, "-I", str(DEMO), str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(120):
                try:
                    socket.create_connection(("127.0.0.1", port), 0.5).close()
                    break
                except OSError:
                    time.sleep(0.5)
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health?deep=1", timeout=20) as reply:
                    status, body = reply.status, json.loads(reply.read())
            except urllib.error.HTTPError as error:
                status, body = error.code, json.loads(error.read() or b"{}")
        finally:
            child.terminate()
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                child.kill()
        self.assertEqual(status, 200, body)
        self.assertTrue(body["ok"])
        self.assertFalse(body["cycle"]["stuck"] or body["cycle"]["dead"] or body["cycle"]["blocked"], body["cycle"])


if __name__ == "__main__":
    unittest.main()
