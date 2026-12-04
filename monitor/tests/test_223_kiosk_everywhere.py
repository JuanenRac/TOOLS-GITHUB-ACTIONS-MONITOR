# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A kiosk names the repositories the way the wall screens do on EVERY route it reads, not only on /api/data: the boxes of the other tabs (sentinels, fleet, posture, traffic, the live view) were
given the real name of a private repository. The page of a kiosk now asks every read with `kiosk=1`, and the answer of each one goes through the filter of surfaces/kiosk.py."""
import asyncio
import io
import json
import re
import os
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
sys.path.insert(0, str(HERE.parent / "tools"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.app import screens  # noqa: E402
from github_actions_monitor.security import viewer_privacy  # noqa: E402
from github_actions_monitor.surfaces import kiosk  # noqa: E402

try:
    import check_parts  # noqa: E402
except ImportError:      # the tools folder does not travel in the zip of a release
    check_parts = None

PAGE = (HERE / "assets" / "static" / "actions_monitor.html").read_text(encoding="utf-8")
DATA = {"repos": ["demo-beta-fw", "demo-alpha-core"], "repo_meta": {"demo-beta-fw": {"private": True}, "demo-alpha-core": {"private": False}}}
RAW_ON = {"kiosk": {"enabled": True}}


def names(mode="public"):
    return screens.Names(DATA["repos"], DATA["repo_meta"], mode, key="test-key")


class TheFilterOfAKiosk(unittest.TestCase):
    def setUp(self):
        self.hider = kiosk.Hider(names())

    def test_a_hidden_repository_gets_the_name_of_the_wall_screens_in_any_text(self):
        self.assertEqual(self.hider.scrub_text("red: demo-beta-fw and demo-alpha-core"), "red: private-1 and demo-alpha-core")
        self.assertEqual(self.hider.scrub_text("https://github.com/demo-owner/demo-beta-fw/actions"), "https://github.com/demo-owner/private-1/actions")

    def test_a_json_answer_keeps_its_records_but_names_and_leaves_out_what_tells_what_a_hidden_repository_holds(self):
        raw = json.dumps({"rows": [{"repo": "demo-beta-fw", "title": "secret plan", "branch": "feature-x", "n": 3}, {"repo": "demo-alpha-core", "title": "fine"}], "demo-beta-fw": {"ok": True}}).encode("utf-8")
        out = json.loads(self.hider.filter_json(raw))
        self.assertEqual(out["rows"][0], {"repo": "private-1", "title": "", "branch": "", "n": 3})
        self.assertEqual(out["rows"][1], {"repo": "demo-alpha-core", "title": "fine"})
        self.assertIn("private-1", out)
        self.assertNotIn("demo-beta-fw", json.dumps(out))

    def test_a_frame_of_a_stream_is_renamed_not_dropped_and_a_request_is_never_refused(self):
        self.assertEqual(self.hider.frame('data: {"repo": "demo-beta-fw"}\n\n'), 'data: {"repo": "private-1"}\n\n')
        self.assertFalse(self.hider.names_request("/api/run-log?repo=demo-beta-fw"))

    def test_none_is_hidden_when_every_name_may_be_shown_and_every_name_is_when_none_may(self):
        self.assertFalse(kiosk.Hider(names("all")))
        everything = kiosk.Hider(names("none"))
        self.assertRegex(everything.scrub_text("demo-alpha-core"), r"^repo-[12]$")

    def test_the_gate_of_a_request_sends_the_renamed_answer_with_its_true_length(self):
        body = json.dumps({"repo": "demo-beta-fw", "title": "x"}).encode("utf-8")
        head = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: " + str(len(body)).encode() + b"\r\n\r\n"
        sink = io.BytesIO()
        gate = viewer_privacy.Gate(sink, self.hider, "/api/team/fleet")
        gate.write(head + body)
        gate.finish()
        sent_head, _, sent_body = sink.getvalue().partition(b"\r\n\r\n")
        self.assertNotIn(b"demo-beta-fw", sent_body)
        self.assertIn(("Content-Length: %d" % len(sent_body)).encode(), sent_head)
        self.assertEqual(json.loads(sent_body), {"repo": "private-1", "title": ""})

    def test_a_viewer_still_loses_a_frame_that_names_a_hidden_repository(self):
        sink = io.BytesIO()
        gate = viewer_privacy.Gate(sink, viewer_privacy.Hider(["demo-beta-fw"]), "/api/live-events")
        gate.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n\r\n")
        gate.write(b'data: {"repo": "demo-beta-fw"}\n\n')
        gate.write(b'data: {"repo": "demo-alpha-core"}\n\n')
        gate.finish()
        self.assertNotIn(b"demo-beta-fw", sink.getvalue())
        self.assertIn(b"demo-alpha-core", sink.getvalue())


class AMonitorThatHasNotFinishedItsFirstCycle(unittest.TestCase):
    """Without a browser: the filter of a kiosk is closed on the side of privacy. Before the first cycle there is no picture, and a filter built from nothing hid nothing: the names of the configuration
    and of the cache of runs are hidden too until their visibility has been read as public."""

    def test_with_no_picture_the_configured_repositories_are_hidden(self):
        data = kiosk.picture_with(None, ["demo-beta-fw", "demo-alpha-core"], ["demo-gamma-api"], ["demo-secret-one"])
        found = kiosk.hider(RAW_ON, "/api/compare?window=7&kiosk=1", data)
        self.assertIsNotNone(found, "an empty picture must not turn the filter off")
        body = json.dumps({"changes": {"better": [{"repo": "demo-gamma-api", "red_rate_base": 0.5}], "worse": [{"repo": "demo-secret-one"}]}}).encode("utf-8")
        out = found.filter_json(body).decode("utf-8")
        for name in ("demo-gamma-api", "demo-secret-one", "demo-beta-fw"):
            self.assertNotIn(name, out)

    def test_a_repository_read_as_public_keeps_its_name(self):
        data = kiosk.picture_with({"repos": ["demo-alpha-core", "demo-beta-fw"], "repo_meta": {"demo-alpha-core": {"private": False}}}, ["demo-beta-fw"])
        found = kiosk.hider(RAW_ON, "/api/alerts?kiosk=1", data)
        out = found.filter_json(json.dumps({"a": "demo-alpha-core", "b": "demo-beta-fw"}).encode("utf-8")).decode("utf-8")
        self.assertIn("demo-alpha-core", out)
        self.assertNotIn("demo-beta-fw", out)

    def test_the_handler_builds_the_picture_with_the_configuration_and_the_cache(self):
        source = (HERE / "src" / "github_actions_monitor" / "app" / "actions_monitor.py").read_text(encoding="utf-8")
        self.assertIn("kiosk_profile.picture_with(picture, wanted", source)


class WhenTheFilterApplies(unittest.TestCase):
    def test_only_a_data_route_asked_as_a_kiosk_with_the_profile_on_and_a_hidden_repository(self):
        data = {"repos": DATA["repos"], "repo_meta": DATA["repo_meta"]}
        self.assertIsNotNone(kiosk.hider(RAW_ON, "/api/traffic?kiosk=1", data))
        self.assertIsNotNone(kiosk.hider(RAW_ON, "/api/sentinel/security?lang=en&kiosk=1", data))
        self.assertIsNone(kiosk.hider(RAW_ON, "/api/traffic", data), "an address that does not ask is left alone")
        self.assertIsNone(kiosk.hider({"kiosk": {"enabled": False}}, "/api/traffic?kiosk=1", data), "the profile is off: a copied link changes nothing")
        self.assertIsNone(kiosk.hider(RAW_ON, "/?kiosk=1&chrome=0", data), "the page itself is not a data route")
        self.assertIsNone(kiosk.hider(RAW_ON, "/api/help/topics?kiosk=1", data), "the text the monitor writes is not renamed")
        self.assertIsNone(kiosk.hider(RAW_ON, "/api/data?kiosk=1", data), "the data of the page are named by their own route")
        self.assertIsNone(kiosk.hider(RAW_ON, "/api/settings?kiosk=1", data), "the settings are edited with the real names and saved back")
        self.assertIsNone(kiosk.hider({"kiosk": {"enabled": True}, "screens": {"show_repo_names": "all"}}, "/api/traffic?kiosk=1", data), "nothing is hidden")

    def test_the_page_of_a_kiosk_adds_kiosk_1_to_every_read_of_the_api(self):
        block = PAGE[PAGE.index("every read of the page asks as a kiosk"):]
        block = block[:block.index("return kf.call(this,u,o)")]
        self.assertIn('u.indexOf("/api/")===0', block)
        self.assertIn("kiosk=1", block)

    def test_the_reads_made_while_the_page_opens_ask_as_a_kiosk_too(self):
        """Opening the tab of the address reads from the API at once (the comparison of the charts tab): the wrapper must be in place before the first call that can read, or that read is answered with the real names."""
        installed = PAGE.index("return kf.call(this,u,o)")
        self.assertEqual(PAGE.count("return kf.call(this,u,o)"), 1)
        for first_reader in ("showTab(tabOf(", "cfgLoad();", "accTick();"):
            self.assertLess(installed, PAGE.index(first_reader), first_reader)
        before = PAGE[PAGE.index("const QS=new URLSearchParams"):installed]
        self.assertNotIn('fetch("/api/', before, "nothing reads the API between the address being known and the wrapper being installed")


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def read(port, route):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{route}", timeout=30) as reply:
            return reply.status, reply.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")


ROUTES = ("/api/data", "/api/traffic", "/api/team/fleet", "/api/team/health", "/api/sentinel", "/api/sentinel/security", "/api/sentinel/collab", "/api/score", "/api/live-status", "/api/runners", "/api/statusbar",
          "/api/alerts", "/api/compare?window=7", "/api/accounts", "/api/analytics", "/api/score/history", "/api/mode", "/api/screens/menu", "/api/discovery")
PRIVATE_NAMES = ("demo-beta-fw", "demo-gamma-api")


@unittest.skipUnless(DEMO.is_file(), "the tools of the repository are not in this copy")
class TheSettingsNeverReachTheKioskPage(unittest.TestCase):
    """Without a browser: /api/settings is left alone by the filter (it is what a person edits and saves back), so the page of a kiosk must not ask for it at all."""

    def test_the_page_of_a_kiosk_does_not_load_the_settings(self):
        start = PAGE.index("async function cfgLoad(){")
        head = PAGE[start:start + 600]
        self.assertIn('document.body.classList.contains("kiosk")', head)
        self.assertLess(head.index('classList.contains("kiosk")'), head.index('fetch("/api/settings'))

    def test_the_kiosk_class_is_put_on_the_body_before_the_settings_would_be_asked_for(self):
        self.assertLess(PAGE.index('document.body.classList.add("kiosk")'), PAGE.index("applyStatic();fillThemes();applyTheme(theme);applySide();applyGroups();setViewTitle();applyDense(DENSE);cfgLoad();"))

    def test_nothing_else_in_the_page_asks_for_the_settings_by_reading(self):
        reads = [m.start() for m in re.finditer(r'fetch\("/api/settings\?"\+qlang\(\),\{cache:"no-store"\}', PAGE)]
        self.assertEqual(len(reads), 2, "the readers of the settings (the menu and the presets) are known: a new one must be checked for a kiosk")


@unittest.skipUnless(DEMO.is_file(), "the tools of the repository are not in this copy")
class EveryRouteOfTheDemoAsAKiosk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.demo = subprocess.Popen([sys.executable, "-I", str(DEMO), str(cls.port), "--kiosk", "--parts"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

    def test_no_route_gives_the_name_of_a_private_repository_to_a_kiosk(self):
        plain_has_names = False
        for route in ROUTES:
            _, plain = read(self.port, route)
            plain_has_names = plain_has_names or any(name in plain for name in PRIVATE_NAMES)
            joined = route + ("&" if "?" in route else "?") + "kiosk=1"
            status, body = read(self.port, joined)
            for name in PRIVATE_NAMES:
                self.assertNotIn(name, body, f"{joined} answered {status} and gave away {name}")
        self.assertTrue(plain_has_names, "the check would pass for nothing: without kiosk=1 some route must hold a private name")


NEEDS_BROWSER = bool(os.environ.get("MONITOR_REQUIRE_BROWSER"))
LOCAL_ONLY = unittest.skipIf(os.environ.get("CI") and not os.environ.get("MONITOR_BROWSER_TESTS"), "the browser tests run on your computer (or with MONITOR_BROWSER_TESTS=1)")
TABS = ("now", "al", "charts", "sent", "sci", "scol", "ssec", "team", "fleet", "repos", "rep", "hist")
LOOK = r"""(async()=>{const words=%s,where=[],say=(kind,node,text,w)=>{const i=text.indexOf(w);where.push(kind+" <"+(node.tagName||"").toLowerCase()+(node.id?"#"+node.id:"")+"> ..."+text.slice(Math.max(0,i-40),i+w.length+30).replace(/\s+/g," "))};
const body=document.body.innerText||"";words.forEach(w=>{if(body.indexOf(w)>=0)say("text",document.body,body,w)});
document.querySelectorAll("*").forEach(e=>{for(const a of e.attributes){words.forEach(w=>{if(a.value.indexOf(w)>=0)say("attr "+a.name,e,a.value,w)})}});
const found=words.filter(w=>where.some(x=>x.indexOf(w)>=0));
const diag={};if(found.length){diag.requests=performance.getEntriesByType("resource").map(e=>e.name.replace(location.origin,"")).filter(n=>n.indexOf("/api/")===0).slice(0,12);
try{const t=await (await fetch("/api/compare?window=7&days=all&baseline=previous")).text();diag.compare_again_has=words.filter(w=>t.indexOf(w)>=0)}catch(e){diag.err=String(e)}
diag.fetch=String(window.fetch).slice(0,140)}
return {kiosk:document.body.classList.contains("kiosk"),found:found,where:where.slice(0,6),diag:diag}})()""" % json.dumps(list(PRIVATE_NAMES))


@LOCAL_ONLY
@unittest.skipUnless(DEMO.is_file(), "the tools of the repository are not in this copy")
class EveryTabOfTheKioskInABrowser(unittest.TestCase):
    """The page itself, in a browser: the boxes that the optional parts add to the tabs are drawn without the name of a private repository."""

    @classmethod
    def setUpClass(cls):
        if check_parts is None:
            raise unittest.SkipTest("the tools folder does not travel in the zip of a release")
        cls.browser = check_parts.browser_here()
        if not cls.browser:
            if NEEDS_BROWSER:
                raise AssertionError("no browser or no websockets package, and MONITOR_REQUIRE_BROWSER is set")
            raise unittest.SkipTest("no browser here")
        cls.port = free_port()
        cls.demo = subprocess.Popen([sys.executable, "-I", str(DEMO), str(cls.port), "--kiosk", "--parts", "--rich"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

    def test_no_tab_of_the_kiosk_shows_a_private_name(self):
        async def go():
            session = check_parts.Session(self.browser)
            found = {}
            try:
                await session.start()
                await session.size(1920, 1080)
                for tab in TABS:
                    await session.open(f"http://127.0.0.1:{self.port}/?tab={tab}&chrome=0&kiosk=1&scale=150&lang=en&theme=dark&nowizard=1", "")
                    await asyncio.sleep(6)
                    found[tab] = await session.evaluate(LOOK)
            finally:
                await session.close()
            return found
        found = asyncio.run(go())
        self.assertTrue(all(v["kiosk"] for v in found.values()), "the page did not take the kiosk profile: " + str(found))
        self.assertEqual({tab: v["found"] for tab, v in found.items() if v["found"]}, {}, "where it stands: " + str({tab: [v.get("where"), v.get("diag")] for tab, v in found.items() if v["found"]}))


if __name__ == "__main__":
    unittest.main()
