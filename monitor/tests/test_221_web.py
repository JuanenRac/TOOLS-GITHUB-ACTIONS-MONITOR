# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A group name makes a working address, a merge is bound to the head that was shown, and traffic of a repository no longer chosen is trimmed."""
import json
import re
import unittest

import _testenv  # noqa: F401

from github_actions_monitor.families.fleet import fleet_views
from github_actions_monitor.integrations import ghactions


class Group(unittest.TestCase):
    def test_any_group_name_makes_an_address_that_is_served(self):
        for key in ("My.Ecosystem", "A" * 60, "ñandú"):
            self.assertTrue(re.fullmatch(r"[a-z0-9_-]{1,40}", fleet_views.slug_of(key)), key)


class Head(unittest.TestCase):
    def test_a_push_after_the_plan_makes_it_stale(self):
        item = {"action": "merge_pr", "owner": "me", "repo": "app", "number": "7", "fields": {"sha": "a" * 40}}
        for sha, fits in (("a" * 40, True), ("b" * 40, False)):
            self.assertEqual(ghactions.still_fits(item, lambda args, timeout: (0, json.dumps({"state": "open", "head": {"sha": sha}}), "")), fits)


if __name__ == "__main__":
    unittest.main()
