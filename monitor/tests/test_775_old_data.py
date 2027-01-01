# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Old or missing data are never shown as fine: the commands for cron, the public status, the posture of the command line and of the organization, the roles view, the advisor and the proposals."""
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import export_status, monitor_cli  # noqa: E402
from github_actions_monitor.families import posture  # noqa: E402
from github_actions_monitor.families.actions import actions_engine  # noqa: E402
from github_actions_monitor.families.advisor import advisor_engine  # noqa: E402
from github_actions_monitor.families.fleet import fleet_views  # noqa: E402
from github_actions_monitor.families.posture import posture_engine  # noqa: E402


def stamp(seconds_ago):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - seconds_ago))


class Cron(unittest.TestCase):
    def ask(self, data, command=monitor_cli.cmd_metrics, **ctx):
        def fetch(base, path, *args, **kwargs):
            return {"/api/health": {"version": "1"}, "/api/data": {"data": data}, "/api/alerts": {"alerts": []}}[path]
        with mock.patch.object(monitor_cli, "fetch", fetch):
            return command(dict({"base": "", "account": "", "timeout": 1, "token": "", "if_problem": True}, **ctx))

    def test_hours_old_zero_reds_is_a_problem(self):
        figures, lines, code = self.ask({"updated": stamp(5 * 3600), "figures": {"red": 0}})
        self.assertEqual(code, monitor_cli.EXIT_DEGRADED)
        self.assertTrue(any(line.startswith("data_age_seconds=") for line in lines))
        self.assertEqual(self.ask({"updated": stamp(5 * 3600), "figures": {"red": 0}}, monitor_cli.cmd_alerts, fail_on="error")[2], monitor_cli.EXIT_DEGRADED)

    def test_a_red_figure_that_is_missing_is_not_zero(self):
        self.assertNotEqual(self.ask({"updated": stamp(10), "figures": {}})[2], monitor_cli.EXIT_OK)
        self.assertEqual(self.ask({"updated": stamp(10), "figures": {"red": 0}})[1:], ([], monitor_cli.EXIT_OK))


class PublicStatus(unittest.TestCase):
    def test_only_public_repositories_are_named(self):
        snapshot = {"public": ["open"], "a2": {"level": "bad", "red": [{"repo": "open", "workflow": "ci"}, {"repo": "secret-plans", "workflow": "ci"}]}}
        status = export_status.public_status(snapshot)
        self.assertEqual([r["repo"] for r in status["red"]], ["open"])
        self.assertEqual(status["not_named"], 1)
        self.assertNotIn("secret-plans", export_status.public_markdown(status))

    def test_nothing_is_written_without_red_ci_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(export_status.write_public_status({"generated": "x"}, tmp), [])
        self.assertFalse(export_status.public_status({"a2": {"level": "unknown", "red": []}})["complete"])


class Posture(unittest.TestCase):
    def test_the_command_says_not_read_and_reads_the_asked_account(self):
        asked = []

        def report(config, account=""):
            asked.append(account)
            return {"ok": True, "repos": [], "org": {"kind": "", "findings": [], "unread": {}}}
        ctx = {"action": "status", "args": SimpleNamespace(account="second", repo_name="")}
        with mock.patch.object(posture_engine, "report", report):
            _payload, _lines, code = posture._cli(ctx)
        self.assertEqual((asked, code), (["second"], 4))

    def test_an_organization_group_that_cannot_be_read_keeps_its_findings(self):
        entry = {"findings": [{"check": "org.two_factor", "item": "", "level": "error"}], "memory": {}}
        name = posture_engine.catalogue.CHECKS["org.two_factor"][2] if "org.two_factor" in posture_engine.catalogue.CHECKS else None
        if name is None:
            check = next(c for c, v in posture_engine.catalogue.CHECKS.items() if v[2] in posture_engine.ORG_GROUPS)
            entry["findings"][0]["check"], name = check, posture_engine.catalogue.CHECKS[check][2]
        with mock.patch.object(posture_engine, "read_groups", return_value=([], {name: "forbidden"})), mock.patch.object(posture_engine, "_filtered", lambda found, cfg, kind: found):
            posture_engine.check_org(lambda path: {}, "org", posture_engine.settings({}), entry, 100)
        self.assertEqual(len(entry["findings"]), 1)


class Roles(unittest.TestCase):
    def test_a_branch_of_a_bot_does_not_hide_a_red_main(self):
        runs = [{"repo": "app", "name": "ci", "path": "ci.yml", "branch": branch, "status": "completed", "conclusion": conclusion, "started": started}
                for branch, conclusion, started in (("main", "failure", "2026-01-01T10:00:00Z"), ("dependabot/x", "success", "2026-01-01T11:00:00Z"))]
        self.assertEqual(fleet_views.projects(runs)[0]["lastBuildStatus"], "Failure")


class Advisor(unittest.TestCase):
    def test_without_the_feed_the_reds_are_not_zero(self):
        facts = advisor_engine.facts_of_day({}, [])
        self.assertEqual((facts["known"], facts["open_red"]), (False, None))


class Proposals(unittest.TestCase):
    def test_nothing_is_proposed_from_a_reading_of_yesterday(self):
        now = time.time()
        pull = {"repo": "app", "number": 3, "bot": True, "failing": True, "behind": False, "draft": False, "title": "bump", "group": "patch"}
        cfg = actions_engine.settings({})
        for age, count in ((86400, 0), (3600, 1)):
            repos = {"app": {"at": now - age, "pulls": [pull], "workflows": []}}
            runs, pulls, policy, workflows = actions_engine.fresh_for_proposals({}, repos, [dict(pull, read_at=now - age)], cfg, now)
            self.assertEqual(len(actions_engine.views.proposals(runs, pulls, policy, workflows, cfg, now)), count, age)


if __name__ == "__main__":
    unittest.main()
