# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The strict read-only mode refuses what it does not know, an account arms its restrictions at once, the digest of a brief is readable and a full page of the audit log is not "checked"."""
import re
import unittest

import _testenv  # noqa: F401

from github_actions_monitor.data_pipeline import briefs
from github_actions_monitor.families.posture import posture_checks
from github_actions_monitor.security import compliance_guard, redactor


class StrictGh(unittest.TestCase):
    def test_options_written_together_are_not_a_read(self):
        for args in (["api", "-iXDELETE", "repos/o/r"], ["api", "-iX", "DELETE", "repos/o/r"], ["api", "-if", "body=x", "repos/o/r/issues"]):
            self.assertFalse(compliance_guard.gh_is_read(args), args)
        for args in (["api", "-i", "-H", "If-None-Match: x", "repos/o/r"], ["api", "--paginate", "--jq=.x", "repos/o/r"]):
            self.assertTrue(compliance_guard.gh_is_read(args), args)


class Digest(unittest.TestCase):
    def test_the_digest_is_of_the_published_document(self):
        doc = {"title": "t", "act": 0, "watch": 0, "version": "1", "signals": [], "report_digest": "sha256:[hex]"}
        out = briefs.with_digest(redactor.redact_data(doc))
        self.assertTrue(re.match(r"sha256:[0-9a-f]{64}\Z", out["report_digest"]), out["report_digest"])
        self.assertEqual(briefs.with_digest(dict(out))["report_digest"], out["report_digest"])


class AuditLog(unittest.TestCase):
    def test_a_full_page_of_this_week_is_not_all_of_it(self):
        group = next(f for name, f in vars(posture_checks).items() if callable(f) and "audit-log" in str(getattr(f, "__code__", None) and f.__code__.co_consts))
        rows = [{"action": "repo.access", "@timestamp": 1_000_000_000}] * 100
        ctx = {"cfg": {"audit_log": True}, "now": 1_000_100, "org": "o", "owner": "o"}
        names = group.__code__.co_varnames[:group.__code__.co_argcount]
        with self.assertRaises(posture_checks.Unread):
            group(*[{"get": lambda url: rows, "base": "orgs/o", "ctx": ctx, "cfg": ctx["cfg"], "owner": "o"}[n] for n in names])


if __name__ == "__main__":
    unittest.main()
