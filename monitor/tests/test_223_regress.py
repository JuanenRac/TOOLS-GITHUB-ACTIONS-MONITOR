# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Regression tests of behaviour that had none of its own: crossed updates, the rescue of an old lock, the page of the updater during its own update, the notice of a version without a signature,
the guide for who comes from 2.1.x, the paths of the About panel for the network, the sign-in page for the screens and the checks of what is watched or hidden."""
import json
import os
import sys
import time
import types
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE / "tools"))

import _testenv  # noqa: F401,E402
import monitor_updater as mu  # noqa: E402
from test_66_updater_engine import Base, config_from_defaults, make_install, tree_hash  # noqa: E402

from github_actions_monitor.app import actions_monitor as am  # noqa: E402
from github_actions_monitor.families import actions as actions_family  # noqa: E402
from github_actions_monitor.families import fleet as fleet_family  # noqa: E402
from github_actions_monitor.security import auth_http  # noqa: E402

LANGUAGES = ("en", "es", "de", "fr", "it", "ja", "zh", "pt")
GUIDES = ("UPDATE.md", "UPDATE_spa.md", "UPDATE_deu.md", "UPDATE_fra.md", "UPDATE_ita.md", "UPDATE_jpn.md", "UPDATE_zho.md", "UPDATE_por.md")


class CrossedUpdates(Base):
    def setUp(self):
        super().setUp()
        self.root = make_install(self.tmp / "i", "2.0.1", config_from_defaults("2.0.1"))
        self.up = self.updater(self.root)

    def test_an_update_that_finished_first_stops_the_other_and_the_way_back_stays_true(self):
        first = self.updater(self.root)
        take = self.up._take_lock
        seen = {}

        def after_the_other(lock):
            seen["first"] = first.apply("2.0.8", {})["ok"]
            seen["copies"] = sorted(c["name"] for c in first.copies())
            seen["tree"] = tree_hash(self.root)
            return take(lock)

        self.up._take_lock = after_the_other
        report = self.up.apply("2.0.8", {})
        self.assertTrue(seen["first"])
        self.assertFalse(report["ok"], report)
        self.assertEqual(report["code"], mu.BLOCKED)
        self.assertEqual(tree_hash(self.root), seen["tree"], "the old plan changes nothing")
        self.assertEqual(sorted(c["name"] for c in self.up.copies()), seen["copies"], "and leaves no copy that the way back could take")
        self.assertFalse((self.up.backups / ".lock").exists())
        self.assertTrue(self.up.go_back(confirm=lambda entry: True)["ok"])
        self.assertEqual(mu.read_tool_version(self.root), "2.0.1")


class RescueOfAnOldLock(Base):
    def test_a_lock_that_somebody_else_has_just_rescued_is_given_back(self):
        up = self.updater(make_install(self.tmp / "i", "2.0.1"))
        lock = self.tmp / "copies" / ".lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        theirs = json.dumps({"pid": os.getpid(), "time": time.time()})
        lock.write_text(theirs, encoding="utf-8")
        up.lock_state = lambda: None      # it was judged old a moment before the other updater put its new one there
        with self.assertRaises(mu.UpdaterError):
            up._take_lock(lock)
        self.assertEqual(lock.read_text(encoding="utf-8"), theirs)
        self.assertEqual(sorted(p.name for p in lock.parent.iterdir()), [".lock"], "no temporary or set aside file stays")


class PageOfTheUpdater(unittest.TestCase):
    def test_the_page_refuses_to_undo_or_discard_while_it_is_applying(self):
        up = mock.Mock()
        app = mu.WebApp(lambda source: up)
        app.job["running"] = True
        for path in ("/api/rollback", "/api/discard"):
            self.assertEqual(app.handle("POST", path, {}, {"name": "x"}), (409, {"error": "busy"}), path)
        up.go_back.assert_not_called()
        up.discard.assert_not_called()


class WhatTheTextsSay(unittest.TestCase):
    def test_the_notice_of_an_unsigned_version_says_which_updater_comes_back(self):
        self.addCleanup(mu.set_language, "en")
        for lang in LANGUAGES:
            mu.set_language(lang)
            text = mu.tr("c.sig_unsigned", version="2.1.8")
            self.assertIn("monitor_updater.py", text, lang)
            self.assertIn("2.2.0", text, lang)

    def test_every_guide_warns_who_comes_from_2_1(self):
        for name in GUIDES:
            path = HERE / "docs" / name
            if not path.is_file():
                self.skipTest("the guides are not in this copy")
            found = [line for line in path.read_text(encoding="utf-8").splitlines() if "2.1.x" in line and "monitor_updater.py" in line]
            self.assertTrue(found, name)


class PathsOfAbout(unittest.TestCase):
    def test_a_client_of_the_network_gets_names_and_not_folders(self):
        local, remote = am.about_payload()["paths"], am.about_payload(remote=True)["paths"]
        self.assertEqual(set(local), set(remote))
        for key, value in remote.items():
            self.assertEqual(value, Path(local[key]).name, key)
            self.assertNotIn("/", value)
            self.assertNotIn("\\", value)


class SignInOfTheScreens(unittest.TestCase):
    def _gate(self, path, accept="text/html"):
        answers = []
        handler = types.SimpleNamespace(path=path, command="GET", headers={"Accept": accept})
        with mock.patch.object(auth_http.auth, "settings", return_value={"enabled": True}), mock.patch.object(auth_http.auth, "get_storage", return_value=object()), \
                mock.patch.object(auth_http, "_users_exist", return_value=True), mock.patch.object(auth_http, "presented_token", return_value=("", "")), \
                mock.patch.object(auth_http.auth, "audit"), mock.patch.object(auth_http, "_address", return_value="192.0.2.1"), \
                mock.patch.object(auth_http, "_send", side_effect=lambda h, c, status, headers, **kw: answers.append((status, headers.get("Location")))), \
                mock.patch.object(auth_http, "fail", side_effect=lambda h, code, status, *a: answers.append((status, code)) or False):
            self.assertFalse(auth_http.gate(handler, {}))
        return answers

    def test_a_screen_or_a_group_page_leads_to_the_sign_in_page(self):
        for path in ("/screen/fleet", "/g/web-apps", "/screen/overview/?lang=es"):
            self.assertEqual(self._gate(path), [(302, "/login")], path)

    def test_a_script_still_gets_the_refusal(self):
        self.assertEqual(self._gate("/screen/fleet", accept="application/json"), [(401, "auth_required")])


class OnlyWhatIsWatched(unittest.TestCase):
    def test_the_facts_environments_and_form_of_an_unwatched_repository_are_refused(self):
        engine = mock.Mock()
        engine.active.return_value = True
        engine.settings.return_value = {"forks_help": True}
        request = types.SimpleNamespace(config={}, query={"repo": "secret-lab", "run": "1", "workflow": "ci.yml"})
        with mock.patch.object(actions_family, "_engine", return_value=engine), mock.patch.object(actions_family, "_monitor_data", return_value={"repos": [{"name": "demo/app"}]}):
            for route in (actions_family._form, actions_family._environments, actions_family._facts):
                self.assertEqual(route(request), (404, {"ok": False, "reason": "not_watched"}), route.__name__)
        engine.dispatch_form.assert_not_called()
        engine.environments_of.assert_not_called()
        engine.fork_facts.assert_not_called()


class NamesOfAGroup(unittest.TestCase):
    def test_a_private_name_is_not_in_the_answer_of_a_group(self):
        views = fleet_family._views()
        before = views.snapshot()
        self.addCleanup(views.remember, before["runs"], before["repos"])
        views.remember([{"repo": "hidden-thing", "name": "CI", "path": ".github/workflows/ci.yml", "status": "completed", "conclusion": "failure",
                         "url": "https://github.com/demo/hidden-thing/actions/runs/1"}], ["hidden-thing"])
        data = {"repos": ["hidden-thing"], "repo_meta": {"hidden-thing": {"private": True}}}
        request = types.SimpleNamespace(config={"screens": {"show_repo_names": "public"}}, query={"slug": views.slug_of(views.group_of("hidden-thing"))})
        with mock.patch.object(fleet_family, "_monitor", return_value=types.SimpleNamespace(STATE={"data": data})):
            answer = fleet_family._group(request)
        self.assertEqual(answer["repos"], 1)
        self.assertNotIn("hidden-thing", json.dumps(answer))
        self.assertIn("private-", json.dumps(answer))


if __name__ == "__main__":
    unittest.main()
