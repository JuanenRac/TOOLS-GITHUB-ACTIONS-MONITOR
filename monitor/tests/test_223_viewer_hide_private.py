# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""`auth.hide_private_from_viewers` (off by default): a user who only looks never sees the name of a private repository. The filter is ONE place between every handler and the socket, so the test does
not trust any route: it walks EVERY GET route the monitor has (the literals of its handlers, the declared families, the contract) as a viewer and checks that the private name appears in none of the
answers, and that the same walk finds the name when the switch is off (so the walk can see what it is looking for)."""
import gzip
import http.client
import io
import json
import re
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401
from github_actions_monitor import families
from github_actions_monitor.app import actions_monitor, api_spec, settings_api
from github_actions_monitor.security import auth, auth_http, viewer_privacy

HERE = Path(__file__).resolve().parent.parent
SOURCE = HERE / "src" / "github_actions_monitor"
SECRET = "zz-secret-repo"
OPEN = "open-repo"
STREAMS = ("/api/live-events/stream", "/api/ai/stream", "/api/updates/stream")      # they never end by themselves: their frames are checked with the Gate below
PAGES = ("/", "/index.html", "/screen/1", "/screen/2", "/screen/3", "/g/alpha", "/pair", "/manifest.webmanifest", "/sw.js", "/pwa/offline", "/pwa/icon-192.png", "/robots.txt", "/favicon.ico", "/login")


def all_get_routes():
    """Every GET route the monitor has: the literals "/api/..." of its source, the families, the contract and the pages."""
    found = set(PAGES)
    for path in SOURCE.rglob("*.py"):
        found.update(re.findall(r'"(/api/[A-Za-z0-9_./-]*[A-Za-z0-9_-])"', path.read_text(encoding="utf-8")))
    found.update(route.path for route in families.routes() if route.method == "GET")
    found.update(api_spec.document("x").get("paths", {}))
    found.update("/api/v1" + p[4:] for p in list(found) if p.startswith("/api/") and not p.startswith("/api/v1"))
    return sorted(p.replace("{", "x").replace("}", "") for p in found if p not in STREAMS and not p.endswith("/stream"))


def viewer_gate(handler, config, lite=False):
    handler.auth_user = {"user": "vera", "role": "viewer", "accounts": None, "csrf": ""}
    return True


class FakeRaw:
    def __init__(self):
        self.data = b""

    def write(self, data):
        self.data += bytes(data)
        return len(data)

    def flush(self):
        pass


def answer(headers, body, hider, path="/api/x", status="HTTP/1.1 200 OK"):
    raw = FakeRaw()
    gate = viewer_privacy.Gate(raw, hider, path)
    head = status + "\r\n" + "".join(f"{n}: {v}\r\n" for n, v in headers) + "\r\n"
    gate.write(head.encode("latin-1"))
    for part in body if isinstance(body, list) else [body]:
        gate.write(part)
    gate.finish()
    head, _, rest = raw.data.partition(b"\r\n\r\n")
    return head.decode("latin-1"), rest


class TheFilter(unittest.TestCase):
    HIDER = viewer_privacy.Hider([SECRET, "Other-Private"])

    def test_the_setting_is_off_unless_it_is_a_real_true(self):
        self.assertIs(auth.settings({})["hide_private_from_viewers"], False)
        for odd in ("true", 1, "yes", None):
            self.assertIs(auth.settings({"auth": {"hide_private_from_viewers": odd}})["hide_private_from_viewers"], False)
        self.assertIs(auth.settings({"auth": {"hide_private_from_viewers": True}})["hide_private_from_viewers"], True)
        self.assertIs(actions_monitor.DEFAULTS["auth"]["hide_private_from_viewers"], False)
        self.assertNotIn("token", "auth.hide_private_from_viewers")
        self.assertEqual(settings_api.FIELDS["auth.hide_private_from_viewers"][2], "bool")

    def test_only_a_viewer_with_the_switch_on_is_filtered(self):
        on = {"auth": {"hide_private_from_viewers": True}}

        def who(role, **extra):
            return mock.Mock(auth_user={"user": "u", "role": role, "accounts": None, "csrf": "", **extra})
        self.assertTrue(viewer_privacy.applies(who("viewer"), on))
        self.assertFalse(viewer_privacy.applies(who("viewer"), {}))
        self.assertFalse(viewer_privacy.applies(who("maintainer"), on))
        self.assertFalse(viewer_privacy.applies(who("admin"), on))
        self.assertFalse(viewer_privacy.applies(mock.Mock(auth_user=None), on))      # the individual mode
        self.assertTrue(viewer_privacy.applies(who("viewer", hide=True), {}))      # an account process is told by its supervisor
        self.assertFalse(viewer_privacy.applies(who("viewer", hide=False), on))

    def test_the_signed_context_carries_the_switch_to_the_account_process(self):
        key = "k" * 40
        context = {"user": "vera", "role": "viewer", "accounts": ["alpha"]}
        with mock.patch.object(actions_monitor.toolconfig, "raw_config", return_value={"auth": {"hide_private_from_viewers": True}}):
            value = auth_http.sign_context(key, context, "alpha")
        self.assertIs(auth_http.read_context(key, value, "alpha")["hide"], True)
        with mock.patch.object(actions_monitor.toolconfig, "raw_config", return_value={}):
            self.assertNotIn("hide", auth_http.read_context(key, auth_http.sign_context(key, context, "alpha"), "alpha"))
            self.assertNotIn("hide", auth_http.read_context(key, auth_http.sign_context(key, dict(context, role="admin"), "alpha"), "alpha"))

    def test_records_maps_and_text_of_a_hidden_repository_are_taken_out(self):
        data = {"repos": [SECRET, OPEN], "runs": [{"repo": SECRET, "id": 1}, {"repo": OPEN, "id": 2}, {"repository": "owner/" + SECRET.upper()}],
                "by_repo": {SECRET: {"red": 3}, "owner/" + SECRET: {"red": 4}, OPEN: {"red": 1}},
                "note": f"see https://github.com/o/{SECRET}/actions and {SECRET}.", "deep": {"a": [{"x": [{"name": SECRET}]}], "line": f"{SECRET}-x stays"}}
        out = json.dumps(self.HIDER.clean(data))
        self.assertNotIn(SECRET, out.lower().replace(SECRET + "-x", ""))
        cleaned = json.loads(out)
        self.assertEqual([r["id"] for r in cleaned["runs"] if "id" in r], [2])
        self.assertEqual(list(cleaned["by_repo"]), [OPEN])
        self.assertEqual(cleaned["repos"], [OPEN])
        self.assertIn(viewer_privacy.alias(SECRET), cleaned["note"])
        self.assertEqual(cleaned["deep"]["a"][0]["x"], [])
        self.assertIn(OPEN, out)
        self.assertEqual(cleaned["deep"]["line"], SECRET + "-x stays")      # a longer name that only starts like it is another repository

    def test_the_alias_is_stable_and_does_not_show_the_name(self):
        self.assertEqual(viewer_privacy.alias(SECRET), viewer_privacy.alias(SECRET.upper()))
        self.assertTrue(viewer_privacy.alias(SECRET).startswith("private-"))
        self.assertNotIn(SECRET[:6], viewer_privacy.alias(SECRET))

    def test_a_request_that_names_a_hidden_repository_is_refused(self):
        for path in (f"/api/repo/{SECRET}", f"/api/runs?repo={SECRET}", f"/api/x/y/{SECRET}/z", f"/api/runs?repo=OWNER%2F{SECRET.upper()}", "/api/runs?q=a+" + SECRET):
            self.assertTrue(self.HIDER.names_request(path), path)
        for path in ("/api/data", f"/api/{OPEN}", "/api/alerts?limit=5", "/"):
            self.assertFalse(self.HIDER.names_request(path), path)

    def test_a_text_answer_goes_out_clean_with_its_true_length(self):
        body = json.dumps({"runs": [{"repo": SECRET}, {"repo": OPEN}], "t": SECRET}).encode()
        head, rest = answer([("Content-Type", "application/json"), ("Content-Length", str(len(body))), ("Content-Disposition", f"inline; filename={SECRET}.json")], [body[:10], body[10:]], self.HIDER)
        self.assertNotIn(SECRET, head + rest.decode())
        self.assertIn(f"Content-Length: {len(rest)}", head)
        self.assertEqual(json.loads(rest)["runs"], [{"repo": OPEN}])
        html = f"<a href='/r/{SECRET}'>{SECRET}</a>".encode()
        head, rest = answer([("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(html)))], html, self.HIDER)
        self.assertNotIn(SECRET, rest.decode())
        self.assertIn(f"Content-Length: {len(rest)}", head)

    def test_a_compressed_answer_is_read_cleaned_and_compressed_again(self):
        body = gzip.compress(json.dumps({"repo": SECRET, "a": SECRET + " " + OPEN}).encode())
        head, rest = answer([("Content-Type", "application/json"), ("Content-Encoding", "gzip"), ("Content-Length", str(len(body)))], body, self.HIDER)
        self.assertIn("Content-Encoding: gzip", head)
        text = gzip.decompress(rest).decode()
        self.assertNotIn(SECRET, text)
        self.assertEqual(json.loads(text), {})      # the record IS about the hidden repository

    def test_a_frame_of_a_stream_about_a_hidden_repository_is_not_sent(self):
        frames = [b"event: hello\ndata: {}\n\n", f"event: live\ndata: {json.dumps({'repo': SECRET})}\n\n".encode(), f"event: live\ndata: {json.dumps({'repo': OPEN})}\n\n".encode()]
        head, rest = answer([("Content-Type", "text/event-stream; charset=utf-8")], frames, self.HIDER)
        self.assertNotIn(SECRET, rest.decode())
        self.assertIn(OPEN, rest.decode())
        self.assertIn("hello", rest.decode())

    def test_an_answer_that_cannot_be_filtered_is_refused_and_not_sent(self):
        pdf = b"%PDF-1.4 " + SECRET.encode() + b" \x00\x01"
        head, rest = answer([("Content-Type", "application/pdf"), ("Content-Length", str(len(pdf))), ("Content-Disposition", "inline; filename=monitor-report.pdf")], pdf, self.HIDER, "/api/report/tab.pdf")
        self.assertIn(" 403 ", head.splitlines()[0])
        self.assertNotIn(b"%PDF", rest)
        for kind in ("application/octet-stream", "application/zip", "image/png"):
            head, rest = answer([("Content-Type", kind), ("Content-Length", "3")], b"abc", self.HIDER, "/api/export")
            self.assertIn(" 403 ", head.splitlines()[0], kind)
        head, rest = answer([("Content-Type", "image/png"), ("Content-Length", "3")], b"abc", self.HIDER, "/api/screens/logo")      # the logo holds no name
        self.assertEqual(rest, b"abc")

    def test_an_answer_with_no_body_keeps_its_head(self):
        head, rest = answer([("Cache-Control", "max-age=86400")], [], self.HIDER, "/favicon.ico", "HTTP/1.1 204 No Content")
        self.assertIn("204", head)
        self.assertEqual(rest, b"")


class Served:
    def __init__(self, case, hide, viewer=True):
        import _testenv as env
        env.guard(case)
        self.server = actions_monitor.QuietServer(("127.0.0.1", 0), actions_monitor.Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        case.addCleanup(self.server.server_close)
        case.addCleanup(self.server.shutdown)
        config = {"repos": [SECRET, OPEN], "auth": {"hide_private_from_viewers": hide}}
        data = {"repos": [SECRET, OPEN], "repo_meta": {SECRET: {"private": True}, OPEN: {"private": False}},
                "runs": [{"repo": SECRET, "id": 1, "name": "build", "status": "completed", "conclusion": "failure", "started": "2026-01-01T00:00:00Z", "url": f"https://github.com/o/{SECRET}/actions/runs/1"},
                         {"repo": OPEN, "id": 2, "name": "build", "status": "completed", "conclusion": "success", "started": "2026-01-01T00:00:00Z", "url": f"https://github.com/o/{OPEN}/actions/runs/2"}],
                "failing": [{"repo": SECRET, "name": "build"}], "active": []}
        patches = [mock.patch.object(actions_monitor.toolconfig, "raw_config", return_value=config), mock.patch.object(actions_monitor, "LITE", {"on": False}),
                   mock.patch.dict(actions_monitor.STATE, {"data": data}), mock.patch.object(actions_monitor, "PRIVATE", {SECRET}),
                   mock.patch.dict(actions_monitor.VISIBILITY, {"known": {OPEN, SECRET}}), mock.patch.object(actions_monitor, "LIVE_EVENTS", [{"event": "workflow_run", "repo": SECRET}, {"event": "workflow_run", "repo": OPEN}])]
        if viewer:
            patches.append(mock.patch.object(auth_http, "gate", viewer_gate))
        for patcher in patches:
            patcher.start()
            case.addCleanup(patcher.stop)
        self.port = self.server.server_address[1]

    def get(self, path, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            connection.request("GET", path, None, {"Host": f"127.0.0.1:{self.port}", **(headers or {})})
            answer_ = connection.getresponse()
            body = answer_.read()
            return answer_.status, body, str(answer_.getheaders())
        except (OSError, http.client.HTTPException) as error:
            return 0, str(error).encode(), ""
        finally:
            connection.close()


class EveryRoute(unittest.TestCase):
    def test_the_walk_knows_the_routes_of_the_monitor(self):
        routes = all_get_routes()
        self.assertGreater(len(routes), 150)
        for must in ("/api/data", "/api/live-events", "/api/health", "/api/report/tab.pdf", "/api/v1/repos", "/screen/1", "/api/alerts"):
            self.assertIn(must, routes)

    def test_no_get_route_shows_a_private_name_to_a_viewer_and_the_walk_finds_it_without_the_switch(self):
        routes = all_get_routes()
        seen_without = []
        served = Served(self, hide=False)
        for path in routes:
            status, body, head = served.get(path)
            if SECRET.encode() in body or SECRET in head:
                seen_without.append(path)
        self.assertIn("/api/data", seen_without, "the walk must be able to see the name when nothing hides it")
        hidden_everywhere = []
        served = Served(self, hide=True)
        leaks = []
        for path in routes:
            for variant in (path, path + "?lang=es&kiosk=1&repo=" + OPEN):
                status, body, head = served.get(variant)
                if SECRET.encode() in body or SECRET in head or SECRET.upper().encode() in body.upper():
                    leaks.append((variant, status))
                else:
                    hidden_everywhere.append(variant)
        self.assertEqual(leaks, [])
        status, body, _ = served.get("/api/data")
        self.assertEqual(status, 200)
        self.assertIn(OPEN, body.decode())
        self.assertEqual([r["id"] for r in json.loads(body)["data"]["runs"]], [2])
        status, body, _ = served.get("/api/live-events")
        self.assertEqual([e["repo"] for e in json.loads(body)["events"]], [OPEN])

    def test_a_hidden_name_answers_like_a_missing_one_and_the_report_pdf_is_never_sent(self):
        served = Served(self, hide=True)
        for path in ("/api/data?repo={}", "/api/runs/{}/x", "/api/v1/repos?q={}"):
            status, body, _ = served.get(path.format(SECRET))
            self.assertEqual(status, served.get(path.format("zz-no-such-repo"))[0], path)
            self.assertNotIn(SECRET.encode(), body)
        status, body, _ = served.get("/api/report/tab.pdf")
        self.assertNotIn(b"%PDF", body)

    def test_a_maintainer_and_a_switch_off_see_everything_as_before(self):
        served = Served(self, hide=True, viewer=False)      # the gate of the individual mode: no role
        status, body, _ = served.get("/api/data")
        self.assertIn(SECRET.encode(), body)

        def maintainer_gate(handler, config, lite=False):
            handler.auth_user = {"user": "mia", "role": "maintainer", "accounts": None, "csrf": ""}
            return True
        with mock.patch.object(auth_http, "gate", maintainer_gate):
            status, body, _ = served.get("/api/data")
        self.assertIn(SECRET.encode(), body)

    def test_the_routes_of_the_page_hide_it_too_in_the_other_files_that_ship(self):
        for name in ("actions_monitor.example.json",):
            example = json.loads((HERE / "assets" / "examples" / name).read_text(encoding="utf-8"))
            self.assertIs(example["auth"]["hide_private_from_viewers"], False)


if __name__ == "__main__":
    unittest.main()
