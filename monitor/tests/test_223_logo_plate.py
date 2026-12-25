# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The logo of the organization on a wall screen: a logo drawn for a dark wall (light letters) was lost on a light screen. The page now measures how much of the logo would vanish against the
background and puts the logo on a plate of the opposite tone; a logo that already reads well keeps no plate. The static part runs everywhere; the part in a real browser (Edge, Chrome or Chromium,
against the demo with invented data) runs on your computer or with MONITOR_BROWSER_TESTS=1."""
import asyncio
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE.parent / "tools"))

import _testenv  # noqa: F401,E402

try:
    import check_parts  # noqa: E402
except ImportError:      # the tools folder does not travel in the zip of a release
    check_parts = None

PAGE = (HERE / "assets" / "static" / "screens.html").read_text(encoding="utf-8")
NEEDS_BROWSER = bool(os.environ.get("MONITOR_REQUIRE_BROWSER"))
LOCAL_ONLY = unittest.skipIf(os.environ.get("CI") and not os.environ.get("MONITOR_BROWSER_TESTS"), "the browser tests run on your computer (or with MONITOR_BROWSER_TESTS=1)")


def logo(letters):
    """An invented logo: a blue mark and a name drawn in the colour `letters`."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 64"><rect x="2" y="12" width="40" height="40" rx="8" fill="#2563eb"/>'
            '<text x="50" y="42" font-family="Arial,sans-serif" font-size="18" font-weight="700" fill="%s">Acme Corp</text></svg>' % letters).encode("utf-8")


FOR_A_DARK_WALL = logo("#e2e8f0")
FOR_A_LIGHT_WALL = logo("#0f172a")
READ = ("new Promise(r=>{const t0=Date.now();(function tick(){const i=document.querySelector('.orglogo:not([hidden])');if(i&&i.complete&&i.naturalWidth>0){setTimeout(()=>r('plate='+(i.dataset.plate||'')),700);return}if(Date.now()-t0>12000){r(i?'not loaded':'no logo');return}setTimeout(tick,200)})()})")      # waits for the CONDITION (the logo is drawn), not for a fixed time: a slow runner draws it late


class ThePageMeasuresTheLogo(unittest.TestCase):
    def test_the_page_holds_the_measure_and_the_two_plates(self):
        self.assertIn("function logoPlate(img)", PAGE)
        self.assertIn(".orglogo[data-plate=dark]", PAGE)
        self.assertIn(".orglogo[data-plate=light]", PAGE)
        self.assertIn("LOGO_LOST=0.15", PAGE, "15 percent of the logo lost against the screen is the limit")

    def test_the_measure_runs_every_time_the_logo_is_painted_and_never_stops_the_screen(self):
        paint = PAGE[PAGE.index("function logoPaint(kind)"):]
        paint = paint[:paint.index("\n}\n")]
        self.assertIn("logoPlate(img)", paint)
        self.assertIn('addEventListener("load"', paint)
        plate = PAGE[PAGE.index("function logoPlate(img)"):PAGE.index("function logoPaint(kind)")]
        self.assertIn("catch(e)", plate, "a browser that cannot read the picture leaves the logo as it is")


@LOCAL_ONLY
class TheLogoInABrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if check_parts is None:
            raise unittest.SkipTest("the tools folder does not travel in the zip of a release")
        cls.browser = check_parts.browser_here()
        if not cls.browser:
            if NEEDS_BROWSER:
                raise AssertionError("no browser or no websockets package, and MONITOR_REQUIRE_BROWSER is set")
            raise unittest.SkipTest("no browser here")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            cls.port = probe.getsockname()[1]
        data = tempfile.TemporaryDirectory(prefix="ghamon_logo_", ignore_cleanup_errors=True)      # the logos uploaded here stay here: the data folder of the run is shared with the other tests
        cls.addClassCleanup(data.cleanup)
        cls.demo = subprocess.Popen([sys.executable, "-I", str(HERE.parent / "tools" / "demo_monitor.py"), str(cls.port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    env={**os.environ, "MONITOR_DATA_DIR": data.name})
        for _ in range(120):
            try:
                socket.create_connection(("127.0.0.1", cls.port), 0.5).close()
                break
            except OSError:
                time.sleep(0.5)

    @classmethod
    def tearDownClass(cls):
        cls.demo.terminate()
        try:
            cls.demo.wait(timeout=15)
        except subprocess.TimeoutExpired:
            cls.demo.kill()

    def upload(self, svg):
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/screens/logo", data=svg, method="POST", headers={"Content-Type": "image/svg+xml"})
        urllib.request.urlopen(request, timeout=15).read()

    def plates(self, svg, themes):
        self.upload(svg)

        async def go():
            session = check_parts.Session(self.browser)
            found = {}
            try:
                await session.start()
                await session.size(1920, 1080)
                for theme in themes:
                    for _attempt in range(3):      # the first page of a fresh demo may be asked before it is ready: the page is opened again, three times at most, before it counts as a failure
                        await session.open(f"http://127.0.0.1:{self.port}/screen/overview?lang=en&theme={theme}&monitor=1", "")
                        found[theme] = await session.evaluate(READ)
                        if str(found[theme]).startswith("plate="):
                            break
            finally:
                await session.close()
            return found
        return asyncio.run(go())

    def test_a_logo_of_light_letters_gets_a_dark_plate_on_a_light_screen_and_none_on_a_dark_one(self):
        found = self.plates(FOR_A_DARK_WALL, ("light", "dark"))
        self.assertEqual(found, {"light": "plate=dark", "dark": "plate="})

    def test_a_logo_of_dark_letters_gets_a_light_plate_on_a_dark_screen_and_none_on_a_light_one(self):
        found = self.plates(FOR_A_LIGHT_WALL, ("light", "dark"))
        self.assertEqual(found, {"light": "plate=", "dark": "plate=light"})


if __name__ == "__main__":
    unittest.main()
