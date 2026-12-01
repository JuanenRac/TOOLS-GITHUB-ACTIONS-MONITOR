# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The answer of the AI before its reasoning, a verdict read from the first line, and an identity that never comes from prose."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.sentinels import sentinel_ai as ai  # noqa: E402


class AnswerFirst(unittest.TestCase):
    def test_reasoning_goes_after(self):
        raw = "<think>VEREDICTO: real because the code is bad</think>VEREDICTO: falso positivo\nIt is a test file."
        text = ai.answer_first(raw)
        self.assertTrue(text.startswith("VEREDICTO: falso positivo"))
        self.assertIn("because the code is bad", text.split("\n\n", 1)[1])
        self.assertNotIn("<think>", text)
        self.assertEqual(ai.answer_first("<think>only this"), "<think>only this")
        self.assertEqual(ai.answer_first("plain"), "plain")
        self.assertLessEqual(len(ai.answer_first("a<think>" + "x" * 5000 + "</think>")), 700)

    def test_verdict_first_line_only(self):
        self.assertEqual(ai.parse_verdict("VEREDICTO: dudosa\nquote: VEREDICTO: real", True), "dudosa")
        self.assertEqual(ai.parse_verdict("reasoning first\nVEREDICTO: real", True), "dudosa")
        self.assertEqual(ai.parse_verdict("reasoning first\nVEREDICTO: real"), "real")

    def test_identity_ignores_prose(self):
        one = ai.finding_id("build", "log text")
        self.assertEqual(one, ai.finding_id("build", "log text"))
        self.assertNotEqual(one, ai.finding_id("codeql", "log text"))
        self.assertTrue(one.startswith("ai1:"))

    def test_off_by_default(self):
        self.assertIs(ai.ai_config({})["answer_first"], False)
        self.assertIs(ai.ai_config({"ai": {"answer_first": "yes"}})["answer_first"], False)
        self.assertIs(ai.ai_config({"ai": {"answer_first": True}})["answer_first"], True)


if __name__ == "__main__":
    unittest.main()
