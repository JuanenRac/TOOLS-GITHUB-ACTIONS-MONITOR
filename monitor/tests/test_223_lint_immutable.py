# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A tag of an immutable release counts as pinned: off by default, asked from the command line only, with a hard limit of calls; what could not be read stays a finding."""
import datetime
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_online  # noqa: E402

SHA = "a" * 40
WORKFLOW = "on: push\njobs:\n  t:\n    runs-on: x\n    steps:\n      - uses: a/b@v4\n      - uses: c/d@v1\n"


def reader(asked):
    def read(endpoint):
        asked.append(endpoint)
        if endpoint == "repos/a/b/releases/tags/v4":
            return {"tag_name": "v4", "immutable": True}
        if endpoint == "repos/c/d/releases/tags/v1":
            return {"tag_name": "v1", "immutable": False}
        if endpoint == "repos/e/f/releases/tags/v2":
            return {"tag_name": "v2"}
        if endpoint == "repos/g/h/releases/tags/v3":
            raise RuntimeError("HTTP 404: Not Found")
        raise RuntimeError("HTTP 500: boom")
    return read


def findings(*specs):
    rules = lw.settings(None)["rules"]
    text = "on: push\njobs:\n  t:\n    runs-on: x\n    steps:\n" + "".join("      - uses: %s\n" % spec for spec in specs)
    return [f for f in lw.lint_text(text, "ci.yml", rules) if f["rule"] == "unpinned_uses"]


class Immutable(unittest.TestCase):
    def test_the_release_says_whether_it_is_immutable(self):
        online = lint_online.Online(reader([]), 40, 14, datetime.date(2026, 1, 10))
        self.assertEqual([online.immutable(*item) for item in (("a", "b", "v4"), ("c", "d", "v1"), ("e", "f", "v2"), ("g", "h", "v3"), ("x", "y", "v9"))], [True, False, False, False, None])

    def test_only_a_tag_of_an_immutable_release_is_accepted(self):
        asked = []
        online = lint_online.Online(reader(asked), 40, 14, datetime.date(2026, 1, 10))
        found = findings("a/b@v4", "c/d@v1", "e/f@v2", "g/h@v3", "x/y@v9", "a/b@v4", "z/w@main")
        kept, accepted = lint_online.accept_immutable(found, online)
        self.assertEqual(accepted, 2)
        self.assertEqual(sorted(f["detail"] for f in kept), ["c/d@v1", "e/f@v2", "g/h@v3", "x/y@v9", "z/w@main"])
        self.assertEqual(asked.count("repos/a/b/releases/tags/v4"), 1)      # one call for each question

    def test_the_limit_of_calls_keeps_the_finding(self):
        online = lint_online.Online(reader([]), 1, 14, datetime.date(2026, 1, 10))
        kept, accepted = lint_online.accept_immutable(findings("a/b@v4", "c/d@v1"), online)
        self.assertEqual(accepted, 1)
        self.assertEqual([f["detail"] for f in kept], ["c/d@v1"])
        kept, accepted = lint_online.accept_immutable(findings("e/f@v2", "a/b@v4"), lint_online.Online(reader([]), 1, 14, datetime.date(2026, 1, 10)))
        self.assertEqual((accepted, len(kept)), (0, 2))

    def test_a_finding_of_another_rule_is_left_alone(self):
        online = lint_online.Online(reader([]), 40, 14, datetime.date(2026, 1, 10))
        other = {"rule": "permissions", "detail": "a/b@v4"}
        self.assertEqual(lint_online.accept_immutable([other], online), ([other], 0))

    def test_off_by_default_and_read_from_the_settings(self):
        self.assertFalse((lw.settings(None)["rules"].get("_options") or {}).get("immutable_release_ok", False))
        self.assertTrue(lw.settings({"lint": {"immutable_release_ok": True}})["rules"]["_options"]["immutable_release_ok"])
        self.assertNotIn("_options", lw.settings({"lint": {"immutable_release_ok": "yes"}})["rules"])

    def test_the_command_drops_the_accepted_finding_and_says_how_many(self):
        import contextlib
        import io
        import tempfile
        rules = lw.settings(None)["rules"]
        rules["_options"] = {"immutable_release_ok": True}
        original_settings, original_read = lw.settings, lw._gh_json
        lw.settings, lw._gh_json = (lambda config: {"rules": rules, "ignore": []}), reader([])
        try:
            with tempfile.TemporaryDirectory() as folder:
                (Path(folder) / ".github" / "workflows").mkdir(parents=True)
                (Path(folder) / ".github" / "workflows" / "ci.yml").write_text(WORKFLOW, encoding="utf-8")
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    lw.main(["--use-settings", folder])
        finally:
            lw.settings, lw._gh_json = original_settings, original_read
        self.assertIn("c/d@v1", out.getvalue())
        self.assertNotIn("a/b@v4", out.getvalue())
        self.assertIn("1", err.getvalue())

    def test_the_guide_and_the_settings_name_it(self):
        from github_actions_monitor.app import settings_api as sa
        self.assertIn("lint.immutable_release_ok", sa.FIELDS)
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            self.assertIn("lint.immutable_release_ok", (HERE / "docs" / f"SETTINGS{suffix}.md").read_text(encoding="utf-8"), suffix)


if __name__ == "__main__":
    unittest.main()
