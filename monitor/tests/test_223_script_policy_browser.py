# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The main page with `listen.script_policy` on, in a real browser: it draws the same as with the policy off and the browser reports no refused script. The CI runs this file in the job of the page
(MONITOR_REQUIRE_BROWSER=1: no browser is a failure there, not a skip)."""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE.parent / "tools"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.app import actions_monitor as am  # noqa: E402

try:
    import check_overflow as co  # noqa: E402
except ImportError:      # the tools folder does not travel in the zip of a release
    co = None

NEEDS_BROWSER = bool(os.environ.get("MONITOR_REQUIRE_BROWSER"))
PROBE = """<script%s>
window.__v=[];document.addEventListener('securitypolicyviolation',e=>window.__v.push(e.violatedDirective+' '+(e.blockedURI||'')));
setTimeout(()=>{const pre=document.createElement('pre');pre.id='probe';pre.textContent=JSON.stringify({elements:document.getElementsByTagName('*').length,
 text:document.body.innerText.length,violations:window.__v});document.body.appendChild(pre)},3000);
</script>"""
REAL_RENDER = am.render_page


def with_probe(nonce=""):
    return REAL_RENDER(nonce).replace("</body>", PROBE % (f' nonce="{nonce}"' if nonce else "") + "</body>", 1)


class ThePageWithTheScriptPolicy(unittest.TestCase):
    def measure(self, browser, config):
        """One measurement; a browser that gave none (it is slow to start on a loaded runner) is asked again, twice at most, before it counts as a failure."""
        for _attempt in range(3):
            found = self.measure_once(browser, config)
            if found is not None:
                return found
        return None

    def measure_once(self, browser, config):
        server = ThreadingHTTPServer(("127.0.0.1", 0), am.Handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        profile = tempfile.mkdtemp(prefix="ghamon_csp_")
        try:
            with mock.patch.object(am, "LIVE_CONFIG", config), mock.patch.object(am, "render_page", with_probe):
                child = subprocess.Popen([browser, "--headless=new", f"--user-data-dir={profile}", "--disable-gpu", *(["--no-sandbox", "--disable-dev-shm-usage"] if sys.platform.startswith("linux") else []), "--hide-scrollbars", "--virtual-time-budget=20000", "--window-size=1400,900", "--dump-dom",
                                          f"http://127.0.0.1:{server.server_address[1]}/"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
                try:
                    dom = child.communicate(timeout=120)[0].decode("utf-8", "replace")
                except subprocess.TimeoutExpired:
                    child.kill()
                    dom = child.communicate()[0].decode("utf-8", "replace")
        finally:
            shutil.rmtree(profile, ignore_errors=True)
            server.shutdown()
            server.server_close()
        found = re.search(r'<pre id="probe"[^>]*>(.*?)</pre>', dom, re.S)
        return json.loads(html.unescape(found.group(1))) if found else None

    @unittest.skipIf(os.environ.get("CI") and not os.environ.get("MONITOR_BROWSER_TESTS"), "the browser tests run on your computer (or with MONITOR_BROWSER_TESTS=1)")
    def test_the_page_draws_the_same_and_the_browser_refuses_nothing(self):
        browser = co.edge() if co else None
        if not browser:
            if NEEDS_BROWSER:
                self.fail("there is no Edge, Chrome or Chromium on this computer and MONITOR_REQUIRE_BROWSER is set")
            self.skipTest("no Edge, Chrome or Chromium on this computer")
        off = self.measure(browser, {})
        on = self.measure(browser, {"listen": {"script_policy": True}})
        if off is None and on is None and not NEEDS_BROWSER:
            self.skipTest("the browser of this computer gave no measurement")
        self.assertIsNotNone(off, "the page without the policy gave no measurement")
        self.assertIsNotNone(on, "the page with the policy gave no measurement: its scripts did not run")
        self.assertEqual(on["violations"], [])
        self.assertGreater(on["text"], 500)
        self.assertGreaterEqual(on["elements"], off["elements"] * 0.95)


if __name__ == "__main__":
    unittest.main()
