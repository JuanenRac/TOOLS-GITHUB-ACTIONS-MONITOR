# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What a sentinel could not read is never "fixed", "off" or "all in order", and one failing part never takes the others with it."""
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.sentinels import alert_center, sentinel_collab, sentinel_local, sentinel_panels, sentinel_registry, sentinel_security  # noqa: E402


class Quota(unittest.TestCase):
    def test_a_limit_is_not_a_refusal(self):
        self.assertFalse(sentinel_local.is_denied(RuntimeError("API rate limit exceeded (HTTP 403)")))
        self.assertTrue(sentinel_local.is_denied(RuntimeError("HTTP 403: Resource not accessible")))

    def alerts_of(self, code_error, secret_error):
        def gh(*args, **kwargs):
            raise RuntimeError(code_error if "code-scanning" in args[1] else secret_error)
        old = {"codeql": [{"severity": "critical"}], "secret": 2, "at": 1}
        fake = mock.Mock(alerts={"demo": old}, cfg={"alerts_hot_seconds": 600, "alerts_cold_seconds": 3600}, _gh=gh)
        fake._hot.return_value = False
        return sentinel_local.Sentinel._fetch_alerts(fake, "demo")[1]

    def test_a_limit_keeps_the_known_alerts(self):
        res = self.alerts_of("rate limit exceeded (HTTP 403)", "rate limit exceeded (HTTP 403)")
        self.assertEqual((len(res["codeql"]), res["secret"]), (1, 2))

    def test_no_secret_scanning_is_an_answer(self):
        res = self.alerts_of("HTTP 404 Not Found", "HTTP 404 Not Found")
        self.assertEqual((res["secret"], res["read_at"]), (None, res["at"]))      # read now, asked again at the normal pace


class Protection(unittest.TestCase):
    def test_a_secondary_limit_is_not_an_answer(self):
        guard = mock.Mock(ctx={"run_gh": lambda args: (1, 'HTTP/2.0 403 Forbidden\n\n{"message":"You have exceeded a secondary rate limit"}', "")})
        with self.assertRaises(RuntimeError):
            sentinel_security.SentinelSecurity.fetch(guard, "repos/a/b/branches/main/protection")


class Registry(unittest.TestCase):
    def test_one_sentinel_that_fails_leaves_the_others(self):
        registry = sentinel_registry.SentinelRegistry()
        good = mock.Mock(enabled=True, get_alerts=lambda: [{"id": "x", "level": "warning", "sentinel": "good"}])
        bad = mock.Mock(enabled=True, get_alerts=mock.Mock(side_effect=ValueError("boom")))
        registry.items = {"good": good, "bad": bad}
        with mock.patch.object(registry, "names", return_value=["good", "bad"]):
            rows = registry.alerts()
            listed = alert_center.collect(registry)
        self.assertEqual({r["sentinel"] for r in rows}, {"good", "system"})
        self.assertTrue(any(r["id"] == "x" for r in listed))


class Queue(unittest.TestCase):
    def test_the_ones_that_fail_do_not_block_the_rest(self):
        fake = mock.Mock(state={"alerts": {}, "per_repo": {f"bad{i}": {"tried": 1000, "fails": 1} for i in range(10)}}, refresh_seconds=300)
        order = sentinel_collab.SentinelCollab._order(fake, [f"bad{i}" for i in range(10)] + ["good"])
        self.assertEqual(order[0], "good")


class Panels(unittest.TestCase):
    def test_every_repository_gets_its_alert(self):
        rows = [sentinel_panels._row(f"r{i:02d}", "x", level="warn" if i < 41 else "bad", key=f"k{i}") for i in range(42)]
        panel = sentinel_panels._panel("a6", "A6", "bad", "", rows)
        self.assertEqual((len(panel["rows"]), panel["more"]), (40, 2))
        self.assertEqual(panel["rows"][0]["repo"], "r41")
        self.assertEqual(len(sentinel_panels.alert_rows([panel])), 42)


if __name__ == "__main__":
    unittest.main()
