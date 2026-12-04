# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Who the second person is when a proposal of the AI is approved: another user than the one who asked (the default), or the same one confirming again after a wait."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.app import actions_monitor  # noqa: E402
from github_actions_monitor.integrations import ai_actions  # noqa: E402

BASE = {"enabled": True, "execute": True}
OTHER = {"ai": {"actions": dict(BASE, second_person="other_user")}}
AUTO = {"ai": {"actions": dict(BASE)}}
SAME = {"ai": {"actions": dict(BASE, second_person="same_user_again", second_wait_seconds=30)}}


class Approval(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.log = Path(folder.name) / "log.jsonl"
        self.now = 1_800_000_000.0
        self.actions = ai_actions.Actions(self.log, clock=lambda: self.now, persist=True)

    def propose(self, creator=""):
        out = self.actions.propose("run gh run rerun 5 --failed", "r", OTHER, {"r"}, lambda repo, n: True, lambda repo, n: True, "o", creator=creator)
        return out[0]["id"]

    def approve(self, ident, who="", people=1, config=None, confirm="", actions=None):
        return (actions or self.actions).review(ident, "approve", who, confirm, people=people, config=config or OTHER)

    def test_the_default_keeps_the_way_of_the_previous_version(self):
        self.assertEqual(ai_actions.settings({})["second_person"], "auto")
        self.assertEqual(ai_actions.settings({"ai": {"actions": {"second_person": "anybody"}}})["second_person"], "auto")

    def test_by_default_a_single_user_approves_with_the_fingerprint_and_two_need_another_user(self):
        ident = self.propose()
        code = self.actions.listing(AUTO)[0]["hash"][:8]
        self.assertEqual(self.approve(ident, "", config=AUTO)["reason"], "confirm")
        self.assertEqual(self.approve(ident, "", config=AUTO, confirm=code)["status"], "approved")
        self.actions.pending.clear()
        self.assertEqual(self.approve(self.propose(creator="ana"), "ana", people=2, config=AUTO)["reason"], "creator")
        self.assertEqual(self.approve(self.propose(creator="vic"), "ana", people=2, config=AUTO)["status"], "approved")

    def test_with_a_single_user_it_cannot_be_approved(self):
        ident = self.propose()
        code = self.actions.listing(OTHER)[0]["hash"][:8]
        for who in ("", "ana"):
            self.assertEqual(self.approve(ident, who, confirm=code)["reason"], "alone", who)
        self.assertEqual(self.actions.listing(OTHER)[0]["status"], "pending")

    def test_the_only_administrator_approves_what_another_person_asked_but_not_his_own(self):
        self.assertEqual(self.approve(self.propose(creator="vic"), "ana")["status"], "approved")
        self.actions.pending.clear()
        self.assertEqual(self.approve(self.propose(creator="ana"), "ana")["reason"], "alone")

    def test_two_users_are_needed_when_nobody_is_known_to_have_asked(self):
        ident = self.propose()
        self.assertEqual(self.approve(ident, "ana", people=2)["reason"], "needs_second")
        self.assertEqual(self.approve(ident, "ana", people=2)["reason"], "twice")
        self.assertEqual(self.approve(ident, "ben", people=2)["status"], "approved")

    def test_the_same_user_again_after_the_wait_also_across_a_restart(self):
        ident = self.propose(creator="ana")
        self.assertEqual(self.approve(ident, "ana", people=2, config=SAME)["reason"], "needs_second")
        self.now += 10
        early = self.approve(ident, "ana", people=2, config=SAME)
        self.assertEqual((early["reason"], early["wait_s"]), ("wait", 20))
        self.assertEqual(self.approve(ident, "ben", people=2, config=SAME)["reason"], "same")
        self.assertEqual(self.approve(ident, "", people=2, config=SAME)["reason"], "who")
        self.now += 25
        again = ai_actions.Actions(self.log, clock=lambda: self.now, persist=True)
        self.assertEqual(self.approve(ident, "ana", people=2, config=SAME, actions=again)["status"], "approved")

    def test_alone_the_code_is_typed_both_times(self):
        ident = self.propose()
        code = self.actions.listing(OTHER)[0]["hash"][:8]
        self.assertEqual(self.approve(ident, config=SAME, confirm=code)["reason"], "needs_second")
        self.now += 31
        self.assertEqual(self.approve(ident, config=SAME)["reason"], "confirm")
        self.assertEqual(self.approve(ident, config=SAME, confirm=code)["status"], "approved")

    def test_a_name_claimed_by_the_request_is_not_another_user(self):
        ident = self.propose(creator="someone")
        with mock.patch.object(ai_actions, "ACTIONS", self.actions), mock.patch.object(actions_monitor.toolconfig, "raw_config", return_value=OTHER), mock.patch.object(actions_monitor, "ai_people", return_value=1):
            done = actions_monitor.handle_action_post("/api/ai/actions/review", {"id": ident, "decision": "approve", "by": "cli"}, "")
        self.assertEqual(done["reason"], "alone")

    def test_only_administrators_count_and_every_text_is_in_the_eight_languages(self):
        users = [{"active": True, "role": "admin"}, {"active": True, "role": "maintainer"}, {"active": True, "role": "viewer"}]
        with mock.patch("github_actions_monitor.security.auth.settings", return_value={"enabled": True}), mock.patch("github_actions_monitor.security.auth.get_storage"), \
                mock.patch("github_actions_monitor.security.auth.list_users", return_value=users):
            self.assertEqual(actions_monitor.ai_people({}), 1)
        locales = sorted((HERE / "assets" / "locales").glob("*.json"))
        self.assertEqual(len(locales), 8)
        for path in locales:
            texts = json.loads(path.read_text(encoding="utf-8"))
            page = json.loads((HERE / "src" / "github_actions_monitor" / "families" / "assistant" / "i18n" / path.name).read_text(encoding="utf-8"))
            for key in ("cli.proposals_reason_alone", "cli.proposals_reason_same", "cli.proposals_reason_wait", "cfg.f.ai.actions.second_person", "cfg.h.ai.actions.second_person",
                        "cfg.f.ai.actions.second_wait_seconds", "cfg.h.ai.actions.second_wait_seconds"):
                self.assertTrue(texts.get(key), f"{path.name} {key}")
            for key in ("ui.assistant.alone", "ui.assistant.wait", "ui.assistant.twice_after"):
                self.assertTrue(page.get(key), f"{path.name} {key}")


if __name__ == "__main__":
    unittest.main()
