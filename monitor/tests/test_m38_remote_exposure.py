# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Exposure of the network mode: the verdict of the doctor, the address list, the written refusals, and that the token is only ever measured."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.app import settings_api  # noqa: E402
from github_actions_monitor.cli import doctor  # noqa: E402
from github_actions_monitor.security import exposure, localguard  # noqa: E402

STRONG = "Zq7-Rk2_Tm9xWb4LcV8pHs3NfY6uEdJa5GoXi1KtBw0"      # 43 characters, many different ones
ACCESS = "T" * 24


class Headers(dict):
    def get(self, key, default=None):
        for k, v in self.items():
            if k.lower() == key.lower():
                return v
        return default


def listen(**more):
    base = {"network": True, "host": "10.0.0.2", "proxy_public_host": "monitor.example.org"}
    base.update(more)
    return {"listen": base}


class TheVerdict(unittest.TestCase):
    def test_the_token_is_judged_by_length_and_variety(self):
        self.assertEqual(exposure.token_problem(""), "")
        self.assertEqual(exposure.token_problem("a" * 15), "short")
        self.assertEqual(exposure.token_problem("abcdefghij" * 2), "weak")      # 20 characters
        self.assertEqual(exposure.token_problem("ab" * 20), "weak")      # long, but only two different characters
        self.assertEqual(exposure.token_problem(STRONG), "")

    def test_the_network_mode_off_has_nothing_to_judge(self):
        self.assertEqual(exposure.findings({}), [])
        self.assertEqual(exposure.findings({"listen": {"network": False, "query_access": True}}), [])
        self.assertEqual(exposure.verdict({}, {}), ("ok", []))

    def test_a_good_setup_is_ok(self):
        self.assertEqual(exposure.verdict(listen(), {"MONITOR_ACCESS_TOKEN": STRONG}), ("ok", []))
        self.assertEqual(exposure.summary(listen(), {"MONITOR_ACCESS_TOKEN": STRONG}), "verdict: OK")

    def test_every_weakness_has_its_code(self):
        env = {"MONITOR_ACCESS_TOKEN": STRONG}
        self.assertEqual(exposure.findings({"listen": {"network": True}}, env), ["network_no_tls"])
        self.assertEqual(exposure.findings(listen(), {"MONITOR_ACCESS_TOKEN": "short-token"}), ["token_short_ignored"])
        self.assertEqual(exposure.findings(listen(), {"MONITOR_ACCESS_TOKEN": "abcdefghij" * 2}), ["token_weak"])
        self.assertEqual(exposure.findings(listen(max_failed_attempts=21), env), ["lockout_loose"])
        self.assertEqual(exposure.findings(listen(max_failed_attempts=20), env), [])
        self.assertEqual(exposure.findings(listen(query_access=True), env), ["query_access_on"])
        self.assertEqual(exposure.findings(listen(noindex=False), env), ["indexable"])
        self.assertEqual(exposure.findings(listen(allowed_networks=["203.0.113.0/24"]), env), ["ip_list_needs_proxy"])
        self.assertEqual(exposure.findings(listen(allowed_networks=["203.0.113.0/24"], trusted_proxy=True), env), [])
        self.assertEqual(exposure.findings(listen(secure_cookie=True, proxy_public_host=""), env), [])      # TLS ended by the proxy that the owner declared
        self.assertEqual(exposure.findings(listen(tls_cert_file="c.pem", proxy_public_host=""), env), [])
        every = exposure.findings({"listen": {"network": True, "max_failed_attempts": 99, "query_access": True, "noindex": False, "allowed_networks": ["1.2.3.4"], "secure_cookie": False}}, {"MONITOR_ACCESS_TOKEN": "x" * 20})
        self.assertEqual(every, ["network_no_tls", "token_weak", "lockout_loose", "query_access_on", "indexable"])
        self.assertTrue(set(every) <= set(exposure.CODES))

    def test_the_token_is_read_from_the_variable_or_from_its_file_and_never_shown(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "token.txt"
            path.write_text("a" * 20 + "\nsecond line\n", encoding="utf-8")
            self.assertEqual(exposure.findings(listen(), {"MONITOR_ACCESS_TOKEN_FILE": str(path)}), ["token_weak"])
            self.assertEqual(exposure.findings(listen(token_env="OTHER"), {"OTHER": "short"}), ["token_short_ignored"])
            self.assertEqual(exposure.findings(listen(), {"MONITOR_ACCESS_TOKEN_FILE": str(Path(folder) / "missing")}), [])
        text = exposure.summary(listen(), {"MONITOR_ACCESS_TOKEN": "secret-value-12"})
        self.assertNotIn("secret-value", text)

    def test_the_doctor_ends_its_exposure_text_with_the_verdict(self):
        risky = doctor.exposure_detail({}, {"network": True, "host": "0.0.0.0"})
        self.assertIn("verdict: RISK (network_no_tls", risky)
        self.assertIn("no tls", risky)
        safe = doctor.exposure_detail({"auth": {"enabled": True}}, {"network": True, "host": "10.0.0.2", "proxy_public_host": "monitor.example.org"})
        self.assertNotIn("no tls", safe)
        self.assertNotIn("network_no_tls", safe)


class TheAddressList(unittest.TestCase):
    def tearDown(self):
        localguard.configure(False)
        localguard.reset_limits()

    def test_an_empty_list_allows_every_address(self):
        localguard.configure(True, "0.0.0.0", ACCESS)
        self.assertTrue(localguard.network_allowed(("8.8.8.8", 1), Headers()))

    def test_only_the_listed_addresses_and_networks_pass(self):
        localguard.configure(True, "0.0.0.0", ACCESS, allowed_networks=["10.0.0.0/24", "203.0.113.7", "2001:db8::/32", "not a network"])
        for good in ("10.0.0.5", "203.0.113.7", "2001:db8::1"):
            self.assertTrue(localguard.network_allowed((good, 1), Headers()), good)
        for bad in ("10.0.1.5", "203.0.113.8", "8.8.8.8", "2001:db9::1", "garbage"):
            self.assertFalse(localguard.network_allowed((bad, 1), Headers()), bad)

    def test_behind_a_trusted_proxy_the_visitor_is_the_address_it_appended(self):
        localguard.configure(True, "0.0.0.0", ACCESS, trusted_proxy=True, allowed_networks=["198.51.100.0/24"])
        self.assertTrue(localguard.network_allowed(("127.0.0.1", 1), Headers({"X-Forwarded-For": "198.51.100.7"})))
        self.assertFalse(localguard.network_allowed(("127.0.0.1", 1), Headers({"X-Forwarded-For": "203.0.113.9"})))
        self.assertFalse(localguard.network_allowed(("127.0.0.1", 1), Headers({"X-Forwarded-For": "1.1.1.1, 198.51.100.7, 203.0.113.9"})), "the last one is the proxy's own")
        # without trusted_proxy every visitor looks like the proxy and the list refuses it: that is the code ip_list_needs_proxy
        localguard.configure(True, "0.0.0.0", ACCESS, allowed_networks=["198.51.100.0/24"])
        self.assertFalse(localguard.network_allowed(("127.0.0.1", 1), Headers({"X-Forwarded-For": "198.51.100.7"})))

    def test_the_network_mode_off_keeps_no_list(self):
        localguard.configure(False, allowed_networks=["10.0.0.0/24"])
        self.assertEqual(localguard.STATE["allowed_nets"], ())

    def test_the_setting_is_read_checked_and_only_changed_from_this_computer(self):
        read = localguard.settings_from({"listen": {"allowed_networks": ["10.0.0.0/24", 5, "x" * 80]}})
        self.assertEqual(read["allowed_networks"], ["10.0.0.0/24"])
        self.assertEqual(localguard.settings_from({})["allowed_networks"], [])
        self.assertIn("listen.allowed_networks", settings_api.FIELDS)
        self.assertTrue(localguard.local_only_key("listen.allowed_networks"))
        self.assertTrue(settings_api.check_value("listen.allowed_networks", ["10.0.0.0/24", "203.0.113.7"])[0])
        self.assertFalse(settings_api.check_value("listen.allowed_networks", ["bad value;"])[0])
        self.assertEqual(json.loads((HERE / "assets" / "examples" / "actions_monitor.example.json").read_text(encoding="utf-8"))["listen"]["allowed_networks"], [])


class TheTailscaleAddress(unittest.TestCase):
    def test_the_address_of_a_tailscale_device_can_be_the_listen_host(self):
        for good in ("100.64.0.1", "100.100.1.2", "100.127.255.254"):
            self.assertTrue(localguard.host_ok(good), good)
            self.assertIsNotNone(settings_api.LISTEN_HOST_RE.match(good), good)
            self.assertEqual(localguard.settings_from({"listen": {"network": True, "host": good}})["host"], good)
        for bad in ("100.63.255.255", "100.128.0.1", "100.0.0.1", "8.8.8.8", "100.64.0.1.5", "100.64.0"):
            self.assertFalse(localguard.host_ok(bad), bad)
            self.assertIsNone(settings_api.LISTEN_HOST_RE.match(bad), bad)
        self.assertEqual(settings_api.check_value("listen.host", "100.101.102.103")[0], True)
        self.assertEqual(settings_api.check_value("listen.host", "100.128.0.1")[0], False)


class TheWrittenRefusals(unittest.TestCase):
    def setUp(self):
        exposure.reset()
        self.lines = []

    def audit(self, cfg, action, **fields):
        self.lines.append((action, fields))

    def test_a_refusal_is_written_once_a_minute_per_address_and_kind(self):
        self.assertTrue(exposure.refuse("token", "203.0.113.9", "/api/alerts?access=SECRET", now=1000, audit=self.audit))
        self.assertFalse(exposure.refuse("token", "203.0.113.9", "/api/health", now=1030, audit=self.audit))
        self.assertTrue(exposure.refuse("locked", "203.0.113.9", "/api/health", now=1030, audit=self.audit))
        self.assertTrue(exposure.refuse("token", "198.51.100.1", "/api/health", now=1030, audit=self.audit))
        self.assertTrue(exposure.refuse("token", "203.0.113.9", "/api/health", now=1061, audit=self.audit))
        self.assertEqual(len(self.lines), 4)

    def test_the_line_holds_the_address_the_route_and_the_kind_and_never_the_query(self):
        exposure.refuse("token", "203.0.113.9", "/api/alerts?access=SECRET-TOKEN", now=5, audit=self.audit)
        action, fields = self.lines[0]
        self.assertEqual(action, "access_refused")
        self.assertEqual(fields, {"address": "203.0.113.9", "path": "/api/alerts", "result": "denied", "code": "token"})
        self.assertNotIn("SECRET", json.dumps(fields))

    def test_a_flood_of_addresses_cannot_grow_the_table_and_a_failing_log_never_raises(self):
        for number in range(exposure.THROTTLE_MAX + 50):
            exposure.refuse("token", f"10.1.{number // 250}.{number % 250}", "/", now=100, audit=self.audit)
        self.assertLessEqual(len(exposure._seen), exposure.THROTTLE_MAX)

        def broken(*args, **kwargs):
            raise OSError("disk full")

        self.assertFalse(exposure.refuse("token", "192.0.2.1", "/", now=9999, audit=broken))


if __name__ == "__main__":
    unittest.main()
