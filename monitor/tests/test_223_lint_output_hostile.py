# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Hostile text of a workflow file through every output format of the linter (text, `--details`, template, JSON, GitHub annotation): no terminal escape, no hidden or direction-changing character, no extra
line and no lone surrogate reaches the output, and the link to check a finding comes from the table of rules."""
import contextlib
import io
import json
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_output, lint_registry  # noqa: E402

HOSTILE = "v1\x1b[2J\x1b]0;owned\x07\u202e\u200b\u2028\u0085\ufeff::error::boom%0A"
FLOW = "on: [push]\njobs:\n  t:\n    runs-on: x\n    steps:\n      - uses: a/b@" + HOSTILE + "\n"


def hidden(text):
    """The first control, invisible, direction-changing or separator character of the text that is not a line feed or a tab, or None."""
    return next((c for c in text if c not in "\n\t" and unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp")), None)


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        lw.main(list(argv))
    return out.getvalue()


def folder(text=FLOW, name="ci\u202e.yml"):
    tmp = tempfile.TemporaryDirectory()
    where = Path(tmp.name) / ".github" / "workflows"
    where.mkdir(parents=True)
    try:
        (where / name).write_text(text, encoding="utf-8")
    except OSError:
        (where / "ci.yml").write_text(text, encoding="utf-8")
    return tmp


class Plain(unittest.TestCase):
    def test_hidden_characters_are_written_out_and_the_rest_is_kept(self):
        self.assertEqual(lint_output.plain("a\x1b[0mb"), "a\\u001b[0mb")
        self.assertEqual(lint_output.plain("x\u202ey"), "x\\u202ey")
        self.assertEqual(lint_output.plain("a\tb"), "a b")
        self.assertEqual(lint_output.plain("a\nb\r"), "a\\u000ab\\u000d")
        self.assertEqual(lint_output.plain("\ud800"), "\\ud800")
        self.assertEqual(lint_output.plain("ñandú 日本"), "ñandú 日本")
        self.assertEqual(lint_output.plain("x" * 1000), "x" * 300 + "...")
        self.assertEqual(lint_output.plain("\U000e0001"), "\\U000e0001")

    def test_the_link_comes_from_the_table_and_is_https(self):
        for rule in lint_registry.RULES:
            url = lint_output.link({"rule": rule})
            self.assertTrue(url == "" or url.startswith("https://"), rule)
        self.assertTrue(lint_output.link({"rule": "unpinned_uses"}).startswith("https://docs.github.com/"))
        self.assertEqual(lint_output.link({"rule": "<script>"}), "")
        self.assertEqual(lint_output.link("not a finding"), "")


class EveryFormat(unittest.TestCase):
    def setUp(self):
        self.tmp = folder()
        self.addCleanup(self.tmp.cleanup)
        self.path = self.tmp.name

    def clean(self, text, where):
        self.assertIsNone(hidden(text), where)
        text.encode("utf-8")      # a lone surrogate would raise here

    def test_text(self):
        out = run(self.path)
        self.clean(out, "text")
        self.assertIn("unpinned_uses", out + run(self.path, "--format", "json"))
        self.assertEqual(len([line for line in out.splitlines() if "[warn]" in line or "[bad]" in line]), out.count("[warn]") + out.count("[bad]"))
        self.assertIn("\\u202e", out)

    def test_details_end_with_the_page_that_explains_the_rule(self):
        out = run(self.path, "--details")
        self.clean(out, "details")
        self.assertIn("https://docs.github.com/", out)

    def test_template(self):
        out = run(self.path, "--template", "{rule}|{detail}|{file}|{link}")
        self.clean(out, "template")
        lines = [line for line in out.splitlines() if line]
        self.assertTrue(lines and all(line.count("|") == 3 for line in lines), lines)
        self.assertTrue(all(line.split("|")[3].startswith("https://") for line in lines if line.split("|")[0] in ("unpinned_uses",)))

    def test_json_is_valid_and_has_the_characters_as_escapes(self):
        out = run(self.path, "--format", "json")
        self.clean(out, "json")
        data = json.loads(out)
        self.assertTrue(any("\u202e" in f["detail"] or "\u202e" in f["file"] for f in data))
        self.assertIn("\\u202e", out)

    def test_the_annotation_is_one_line_and_never_carries_the_text_of_the_file(self):
        out = run(self.path, "--format", "github")
        self.clean(out, "github")
        lines = [line for line in out.splitlines() if line]
        self.assertTrue(lines and all(line.startswith(("::warning ", "::error ", "::notice ")) for line in lines), lines)
        self.assertNotIn("boom", out)
        self.assertNotIn("owned", out)
        self.assertTrue(all(line.split()[-1].startswith("https://docs.github.com/") for line in lines if "unpinned_uses" in line))


class Direct(unittest.TestCase):
    FINDING = {"file": "a\x1b[31m,b:c\u202e.yml", "severity": "warn", "line": 3, "end_line": 3, "col": 1, "rule": "unpinned_uses", "detail": HOSTILE, "kind": "k\n::error::x"}

    def test_text_line_has_no_hidden_character_and_one_line(self):
        line = lint_output.text_line(self.FINDING, "title")
        self.assertIsNone(hidden(line))
        self.assertNotIn("\n", line)
        self.assertTrue(line.startswith("a\\u001b[31m,b:c\\u202e.yml:3: [warn] title ("))

    def test_a_suspected_secret_is_never_named_in_the_text_line(self):
        finding = dict(self.FINDING, rule="secrets_in_clear", detail="db_password_name", kind="high_entropy")
        line = lint_output.text_line(finding, "title")
        self.assertNotIn("db_password_name", line)
        self.assertTrue(line.endswith("title (high_entropy)"), line)
        self.assertTrue(lint_output.text_line(dict(finding, kind="x\n::error::"), "title").endswith("title"))

    def test_the_annotation_escapes_the_name_of_the_file_and_has_one_line(self):
        line = lint_output.github(self.FINDING, "t")
        self.assertNotIn("\n", line)
        self.assertIsNone(hidden(line))
        self.assertIn("file=a\\u001b[31m%2Cb%3Ac\\u202e.yml", line)
        self.assertNotIn("::error::x", line)
        self.assertTrue(line.endswith("#using-third-party-actions"))

    def test_json_dump_escapes_even_a_lone_surrogate_and_stays_valid(self):
        text = lint_output.dump_json([{"detail": "a\ud800b\u202ec\x1b"}])
        text.encode("utf-8")
        self.assertEqual(json.loads(text)[0]["detail"], "a\ud800b\u202ec\x1b")

    def test_an_unknown_rule_gets_no_page_in_the_annotation(self):
        line = lint_output.github({**self.FINDING, "rule": "x\nevil"}, "t")
        self.assertNotIn("https://", line)
        self.assertNotIn("evil", line)


if __name__ == "__main__":
    unittest.main()
