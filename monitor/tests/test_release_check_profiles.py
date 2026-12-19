# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The check of release files adapts to the project: checksum and signature files can stop being required, a release without files can be accepted, tags with a prefix are compared and the
betas of one day of a calendar version are one version. Synthetic releases, no network."""
import unittest

import _testenv  # noqa: F401
from github_actions_monitor.app import settings_api as sa  # noqa: E402
from github_actions_monitor.app import surface  # noqa: E402


def cfg(**release):
    base = surface.settings({})
    base["checks"]["release_assets"].update(release)
    return base


class Assets(unittest.TestCase):
    def test_defaults_ask_for_what_they_always_asked(self):
        self.assertEqual(surface.asset_template("firmware-build.yml", cfg()), ["sha256", "sig"])
        self.assertEqual(surface.asset_template("apk-build.yml", cfg()), ["sha256"])
        self.assertEqual(surface.missing_assets(None, ["sha256", "sig"]), ["assets"])
        self.assertEqual(surface.missing_assets({"sha256": True, "sig": False}, ["sha256", "sig"]), ["sig"])

    def test_no_signature_required(self):
        self.assertEqual(surface.asset_template("firmware-build.yml", cfg(require_signature=False)), ["sha256"])

    def test_no_checksum_required(self):
        self.assertEqual(surface.asset_template("firmware-build.yml", cfg(require_sha256=False)), ["sig"])
        self.assertEqual(surface.asset_template("apk-build.yml", cfg(require_sha256=False)), [])

    def test_a_project_that_asks_for_nothing_is_never_missing_anything(self):
        required = surface.asset_template("firmware-build.yml", cfg(require_sha256=False, require_signature=False))
        self.assertEqual(required, [])
        self.assertEqual(surface.missing_assets({"sha256": False, "sig": False}, required), [])
        self.assertEqual(surface.missing_assets(None, required), [])

    def test_a_release_without_files_can_be_accepted(self):
        self.assertEqual(surface.missing_assets(None, ["sha256", "sig"], allow_empty=True), [])
        self.assertEqual(surface.missing_assets({"sha256": True, "sig": False}, ["sha256", "sig"], allow_empty=True), ["sig"])      # a release WITH files still has to be complete

    def test_the_bad_types_of_a_configuration_keep_the_defaults(self):
        merged = surface.settings({"sentinel": {"surface": {"checks": {"release_assets": {"require_sha256": "no", "allow_empty": 1}, "tag_vs_version": {"prefixes": "cli-"}}}}})
        self.assertTrue(merged["checks"]["release_assets"]["require_sha256"])
        self.assertFalse(merged["checks"]["release_assets"]["allow_empty"])
        self.assertEqual(merged["checks"]["tag_vs_version"]["prefixes"], [])


class SitesAndRepositories(_testenv.Spanish, unittest.TestCase):
    """A release with no files is the normal result of a repository whose site is published by its own workflow, and one repository is judged once, not once per workflow."""

    def test_a_workflow_that_publishes_a_site_asks_for_no_files(self):
        self.assertEqual(surface.asset_template("site-build.yml", cfg()), [])
        self.assertEqual(surface.asset_template("pages.yml", cfg()), [])
        self.assertEqual(surface.missing_assets(None, surface.asset_template("pages.yml", cfg())), [])

    def test_an_empty_list_of_the_configuration_is_an_answer_not_a_missing_value(self):
        mine = cfg()
        mine["checks"]["release_assets"]["required"] = {"default": ["sha256"], "docs.yml": []}
        self.assertEqual(surface.asset_template("docs.yml", mine), [])
        self.assertEqual(surface.asset_template("other.yml", mine), ["sha256"])

    def build(self, workflows, flags):
        inp = {"now": "2026-12-10T00:00:00Z", "cfg": surface.settings({}), "repos": ["R"], "eco": {}, "alerts": {}, "perms": {}, "runs": {"R": []}, "branches": {}, "scans": {}, "raw": {},
               "globals": {}, "red": [], "issues": [], "prs": [], "queue": [],
               "repo_info": {"R": {"release": {"tagName": "v1.0.0", "publishedAt": "2026-12-09T00:00:00Z", "asset_flags": flags}}},
               "states": [{"repo": "R", "workflow": w, "published": False, "trusted": False} for w in workflows]}
        from datetime import datetime, timezone
        inp["now"] = datetime(2026, 12, 10, tzinfo=timezone.utc)
        out = surface.build(inp)
        return {s["key"]: s["rows"] for s in out["sections"]}["release_assets"], out

    def test_a_site_repository_with_a_release_without_files_is_not_reported(self):
        rows, out = self.build(["site-build.yml"], None)
        self.assertEqual(rows, [])
        self.assertNotIn("release_incomplete", {e["kind"] for e in out["events"].values()})

    def test_a_repository_that_also_builds_files_is_still_judged_by_them(self):
        rows, out = self.build(["site-build.yml", "firmware-build.yml"], None)
        self.assertEqual(len(rows), 1)      # one row for the repository, not one per workflow
        self.assertEqual(rows[0][2], "assets")
        self.assertEqual(len([e for e in out["events"].values() if e["kind"] == "release_incomplete"]), 1)

    def test_two_workflows_of_one_repository_make_one_row(self):
        rows, _ = self.build(["firmware-build.yml", "apk-build.yml"], {"sha256": True, "sig": False})
        self.assertEqual(rows, [["R", "v1.0.0", "sig"]])

    def test_one_repository_may_say_what_its_releases_carry(self):
        only = surface.settings({"sentinel": {"surface": {"checks": {"release_assets": {"required": {"default": ["sha256", "sig"], "repo:R": []}}}}}})
        inp = {"cfg": only, "repos": ["R"], "eco": {}, "alerts": {}, "perms": {}, "runs": {"R": []}, "branches": {}, "scans": {}, "raw": {},
               "globals": {}, "red": [], "issues": [], "prs": [], "queue": [],
               "repo_info": {"R": {"release": {"tagName": "v1.0.0", "publishedAt": "2026-12-09T00:00:00Z", "asset_flags": None}}},
               "states": [{"repo": "R", "workflow": w, "published": False, "trusted": False} for w in ("ci.yml", "pages.yml")]}
        from datetime import datetime, timezone
        inp["now"] = datetime(2026, 12, 10, tzinfo=timezone.utc)
        rows = {s["key"]: s["rows"] for s in surface.build(inp)["sections"]}["release_assets"]
        self.assertEqual(rows, [])


class Tags(unittest.TestCase):
    def test_prefixes(self):
        self.assertEqual(surface.strip_tag_prefix("cli-v1.2.0", ["server-", "cli-"]), "v1.2.0")
        self.assertEqual(surface.strip_tag_prefix("v1.2.0", ["cli-"]), "v1.2.0")
        self.assertEqual(surface.strip_tag_prefix("cli-v1.2.0", []), "cli-v1.2.0")
        self.assertTrue(surface.is_version_tag(surface.strip_tag_prefix("cli-v1.2.0", ["cli-"])))
        self.assertFalse(surface.is_version_tag("cli-v1.2.0"))      # without the prefix named, it is not a version tag at all (nothing is compared)

    def test_calendar_betas_of_one_day_are_one_version(self):
        self.assertEqual(surface.compare_versions("2026.11.16-beta.2", "2026.11.16"), 1)      # the false alarm of "tag after manifest"
        self.assertEqual(surface.compare_versions(surface.release_part("2026.11.16-beta.2"), surface.release_part("2026.11.16")), 0)
        self.assertEqual(surface.release_part("v2026.11.16b3"), "2026.11.16")
        self.assertEqual(surface.release_part("1.2.3.4-rc1"), "1.2.3.4")
        self.assertEqual(surface.release_part("nightly"), "nightly")

    def snapshot_rows(self, tag, manifest, **tag_cfg):
        import test_surface
        case = test_surface.SurfaceInTheSnapshot("test_every_section_finds_its_case")
        inp = case.inp()
        inp["cfg"]["checks"]["tag_vs_version"].update(tag_cfg)
        inp["repo_info"]["R"]["release"]["tagName"] = tag
        inp["scans"]["R"]["manifest"]["version"] = manifest
        inp["scans"]["R"]["changelog_top"] = manifest
        return {s["key"]: s["rows"] for s in surface.build(inp)["sections"]}["tag_vs_version"]

    def test_in_the_panel(self):
        self.assertEqual(len(self.snapshot_rows("v2026.11.16-beta.2", "2026.11.16")), 1)      # default: reported
        self.assertEqual(self.snapshot_rows("v2026.11.16-beta.2", "2026.11.16", prerelease_ok=True), [])
        self.assertEqual(self.snapshot_rows("cli-v1.0.0", "1.0.0"), [])      # a prefixed tag is not compared by default
        self.assertEqual(len(self.snapshot_rows("cli-v2.0.0", "1.0.0", prefixes=["cli-"])), 1)
        self.assertEqual(self.snapshot_rows("cli-v1.0.0", "1.0.0", prefixes=["cli-"]), [])


class Page(unittest.TestCase):
    def test_the_settings_are_on_the_surface_tab(self):
        for key in ("release_assets.require_sha256", "release_assets.require_signature", "release_assets.allow_empty", "tag_vs_version.prefixes", "tag_vs_version.prerelease_ok"):
            full = "sentinel.surface.checks." + key
            self.assertEqual(sa.FIELDS[full][0], "surface", key)
        self.assertTrue(sa.check_value("sentinel.surface.checks.tag_vs_version.prefixes", ["cli-"])[0])
        self.assertFalse(sa.check_value("sentinel.surface.checks.tag_vs_version.prefixes", ["a b"])[0])
        self.assertFalse(sa.check_value("sentinel.surface.checks.release_assets.allow_empty", "yes")[0])


if __name__ == "__main__":
    unittest.main()
