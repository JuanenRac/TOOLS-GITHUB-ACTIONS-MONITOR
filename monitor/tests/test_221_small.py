# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Smaller corrections: small-order keys, credentials in addresses, links of others, tokens without TLS, hosts judged by their address and an export that never writes into the monitor."""
import unittest

import _testenv  # noqa: F401

from github_actions_monitor.integrations import ai_report, compliance_audit_export
from github_actions_monitor.ops import egress
from github_actions_monitor.security import audit_log, keyring, netguard, redactor


class Small(unittest.TestCase):
    def test_a_key_of_small_order_is_refused(self):
        with self.assertRaises(keyring.KeyringError):
            keyring.clean_entry({"id": "a", "public": "01" + "00" * 31, "scopes": ["plugins"]})

    def test_a_password_that_begins_with_digits_is_hidden(self):
        self.assertNotIn("12/abc", redactor.redact("see http://user:12/abc@host/x"))
        self.assertIn("8765/@me", redactor.redact("see http://localhost:8765/@me"))

    def test_a_link_of_somebody_else_is_text(self):
        self.assertTrue(ai_report._line("![x](https://example.org/a.png)").startswith("`"))

    def test_without_tls_only_a_written_private_address(self):
        self.assertTrue(netguard.literal_private("http://192.168.1.5/x"))
        self.assertTrue(netguard.literal_private("http://localhost:8010/x"))
        self.assertFalse(netguard.literal_private("http://ci.internal.example/x"))
        self.assertFalse(netguard.literal_private("http://8.8.8.8/x"))

    def test_a_name_that_begins_like_a_private_address_is_remote(self):
        self.assertTrue(egress._is_remote("10.example.org"))
        self.assertFalse(egress._is_remote("10.0.0.5"))

    def test_the_export_never_writes_into_the_log(self):
        self.assertTrue(compliance_audit_export.own_file(audit_log.path()))


if __name__ == "__main__":
    unittest.main()
