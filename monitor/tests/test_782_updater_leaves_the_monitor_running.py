# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""No way out of an update or of a way back leaves the monitor stopped, `--json` does not confirm for the person, and planning leaves no download behind."""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE / "tools"))

import _testenv  # noqa: F401,E402
import monitor_updater as mu  # noqa: E402
from test_66_updater_engine import Base, config_from_defaults, make_install  # noqa: E402


class Stopped(Base):
    def setUp(self):
        super().setUp()
        self.root = make_install(self.tmp / "i", "2.0.1", config_from_defaults("2.0.1"))
        self.up = self.updater(self.root)
        self.started = []

    def start(self, plan, to, journal, holder, opts):
        self.started.append(to)

    def test_a_second_download_that_fails_starts_the_installed_version_again(self):
        with mock.patch.object(self.up, "handover_wait", return_value=True), mock.patch.object(self.up, "_start", self.start), \
                mock.patch.object(self.up, "_execute", side_effect=OSError("network cut")):
            report = self.up.apply("2.0.8", {"handover": True})
        self.assertEqual((report["ok"], report["code"]), (False, mu.FETCH_FAILED))
        self.assertEqual(self.started, ["2.0.1"])

    def test_a_network_cut_while_planning_for_the_page_starts_the_monitor_again(self):
        with mock.patch.object(self.up, "handover_wait", return_value=True), mock.patch.object(self.up, "_start", self.start), \
                mock.patch.object(self.up, "plan", side_effect=OSError("network cut")):
            report = self.up.apply("2.0.8", {"handover": True})
        self.assertFalse(report["ok"])
        self.assertEqual(self.started, ["2.0.1"])

    def test_planning_and_a_dry_run_leave_no_download_behind(self):
        self.up.apply("2.0.8", {"dry_run": True})
        self.assertEqual([p for name in ("_staging", "downloads") for p in (self.up.backups / name).rglob("*") if p.is_file()], [])

    def test_saying_no_to_a_way_back_stops_nothing(self):
        self.assertTrue(self.up.apply("2.0.8", {})["ok"])
        calls = []
        with mock.patch.object(mu, "unit_foreign", return_value=""), mock.patch.object(mu, "systemctl_user", side_effect=lambda *a: calls.append(a) or (0, "")):
            report = self.up.go_back(confirm=lambda entry: False, systemd_unit="monitor.service")
        self.assertEqual(report["code"], mu.NOT_CONFIRMED)
        self.assertEqual(calls, [])

    def test_the_unit_of_another_installation_is_never_stopped(self):
        self.assertTrue(self.up.apply("2.0.8", {})["ok"])
        with mock.patch.object(mu, "unit_foreign", return_value="/elsewhere"), mock.patch.object(mu, "systemctl_user") as ctl:
            report = self.up.go_back(confirm=lambda entry: True, systemd_unit="monitor.service")
        self.assertEqual(report["code"], mu.BLOCKED)
        ctl.assert_not_called()

    def test_a_monitor_that_does_not_come_back_is_not_reported_as_ok(self):
        self.assertTrue(self.up.apply("2.0.8", {})["ok"])
        with mock.patch.object(self.up, "handover_wait", return_value=True), mock.patch.object(self.up, "_start", side_effect=RuntimeError("it did not start")):
            report = self.up.go_back(confirm=lambda entry: True, handover=True)
        self.assertFalse(report["ok"])
        self.assertIn("it did not start", report["error"])


class Json(Base):
    def test_json_without_yes_does_not_apply(self):
        root = make_install(self.tmp / "i", "2.0.1", config_from_defaults("2.0.1"))
        seen = []

        def apply(updater, target=None, options=None, confirm=None):
            seen.append(confirm({}))
            return {"code": mu.NOT_CONFIRMED, "ok": False, "error": "not confirmed", "plan": None}

        with mock.patch.object(mu.Updater, "apply", apply), contextlib.redirect_stdout(io.StringIO()):
            mu.main(["apply", "--dir", str(root), "--json"])
            mu.main(["apply", "--dir", str(root), "--json", "--yes"])
        self.assertEqual(seen, [False, True])


if __name__ == "__main__":
    unittest.main()
