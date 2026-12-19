# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Four readings of the sentinel that said something false: the actions card judging the working tree of a clone, a required check called missing when only pull requests run it, an artifact list cut at
one page shown as whole, and a roadmap board "never reconciled" because the filtered listing of its runs was empty."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import _testenv  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from github_actions_monitor.app import surface  # noqa: E402
from github_actions_monitor.sentinels import roadmap_a9  # noqa: E402

GIT = shutil.which("git")
WITH_CRON = "name: codeql\non:\n  push:\n    branches: [main]\n  schedule:\n    - cron: '5 6 * * 1'\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n"
NO_CRON = "name: codeql\non:\n  push:\n    branches: [main]\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@" + "a" * 40 + "\n"
PATHS = """name: zizmor
on:
  pull_request:
  push:
    branches:
      - main
    paths:
      - ".github/workflows/**"
  workflow_dispatch:
jobs:
  zizmor:
    name: zizmor
    uses: o/r/.github/workflows/zizmor.yml@main
"""
EVERY_PUSH = "name: ci\non: [push, pull_request]\njobs:\n  test:\n    name: Tests (${{ matrix.os }})\n    runs-on: x\n  lint:\n    runs-on: x\n    steps:\n      - name: not a job name\n        run: true\n"


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *args], cwd=cwd, check=True, capture_output=True)


@unittest.skipUnless(GIT, "git is needed")
class CloneBehindMain(unittest.TestCase):
    def test_the_card_judges_main_not_the_working_tree(self):
        tmp = Path(tempfile.mkdtemp(prefix="t243_"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        origin, clone = tmp / "origin.git", tmp / "repo-a"
        git(tmp, "init", "-q", "--bare", "-b", "main", str(origin))
        git(tmp, "clone", "-q", str(origin), str(clone))
        git(clone, "checkout", "-q", "-b", "main")
        (clone / ".github" / "workflows").mkdir(parents=True)
        workflow = clone / ".github" / "workflows" / "codeql.yml"
        workflow.write_text(WITH_CRON, encoding="utf-8", newline="")
        git(clone, "add", ".")
        git(clone, "commit", "-q", "-m", "with a schedule")
        old = subprocess.run(["git", "rev-parse", "HEAD"], cwd=clone, check=True, capture_output=True, text=True).stdout.strip()
        workflow.write_text(NO_CRON, encoding="utf-8", newline="")
        (clone / ".github" / "dependabot.yml").write_text("version: 2\n", encoding="utf-8")
        (clone / "package.json").write_text("{}", encoding="utf-8")
        git(clone, "add", ".")
        git(clone, "commit", "-q", "-m", "no schedule")
        git(clone, "push", "-q", "origin", "main")
        git(clone, "reset", "-q", "--hard", old)      # the clone is one commit behind what it has fetched
        self.assertIn("cron", workflow.read_text(encoding="utf-8"))
        scan = surface.scan_clone(clone)
        self.assertEqual([(w["file"], w["cron"], w["unpinned"]) for w in scan["workflows"]], [("codeql.yml", [], [])])
        self.assertTrue(scan["dependabot_yml"])
        self.assertEqual(scan["stacks"], ["node"])


class RequiredChecks(unittest.TestCase):
    def scan(self, **files):
        return surface.scan_remote(files)

    def test_job_names(self):
        self.assertEqual(surface.job_names(EVERY_PUSH), ["Tests (${{ matrix.os }})", "lint"])
        self.assertEqual(surface.job_names(PATHS), ["zizmor"])

    def test_a_check_that_only_pull_requests_get_is_not_missing_on_main(self):
        scan = self.scan(**{"zizmor.yml": PATHS, "ci.yml": EVERY_PUSH})
        self.assertTrue(surface.served_elsewhere("zizmor / Analyze the workflows", scan))
        for context in ("lint", "Tests (ubuntu-latest)", "Codecov"):      # run by every push, or by nobody we know: still missing
            self.assertFalse(surface.served_elsewhere(context, scan), context)

    def test_no_pull_request_or_a_filtered_one_keeps_the_row(self):
        push_only = PATHS.replace("  pull_request:\n", "")
        both_filtered = PATHS.replace("  pull_request:\n", "  pull_request:\n    paths: ['x/**']\n")
        for text in (push_only, both_filtered):
            self.assertFalse(surface.served_elsewhere("zizmor / Analyze the workflows", self.scan(**{"zizmor.yml": text})))
        self.assertFalse(surface.served_elsewhere("zizmor / Analyze the workflows", None))

    def test_the_card_leaves_the_row_out(self):
        cfg = surface.settings({"sentinel": {"surface": {"enabled": True}}})
        out = surface.build({"now": datetime(2026, 1, 1, tzinfo=timezone.utc), "cfg": cfg, "repos": ["R"], "eco": {}, "repo_info": {}, "alerts": {}, "runs": {},
                             "scans": {"R": self.scan(**{"zizmor.yml": PATHS})}, "raw": {"R": {"required": ["zizmor / Analyze the workflows", "other"], "check_runs": []}}})
        rows = next(s for s in out["sections"] if s["key"] == "required_checks")["rows"]
        self.assertEqual([r[1] for r in rows], ["other"])


class Artifacts(unittest.TestCase):
    def collect(self, total, pages_of=100):
        calls = []

        def gh(*args, **kw):
            calls.append(args[1])
            page = int(args[1].split("&page=")[1]) if "&page=" in args[1] else 1
            here = max(0, min(pages_of, total - (page - 1) * pages_of))
            return {"total_count": total, "artifacts": [{"size_in_bytes": 1 << 20, "expired": False}] * here}

        cfg = surface.settings({"sentinel": {"surface": {"enabled": True, "checks": {"secret_resolved": {"enabled": False}, "required_checks": {"enabled": False},
                                                                                    "commit_state": {"enabled": False}}}}})
        collector = surface.Collector(gh, tempfile.gettempdir(), cfg)
        entry, spent = collector.fetch_repo("A")
        asked = [c for c in calls if "artifacts?" in c]
        self.assertEqual(spent, len(asked))      # every page is counted in the budget
        return entry["artifacts"], asked

    def test_every_page_is_read(self):
        summary, calls = self.collect(297)
        self.assertEqual((summary["count"], summary["bytes"], len(calls)), (297, 297 << 20, 3))
        self.assertNotIn("partial", summary)

    def test_a_list_longer_than_the_limit_says_so(self):
        summary, calls = self.collect(100 * surface.ARTIFACT_PAGES + 5)
        self.assertEqual((summary["count"], len(calls)), (100 * surface.ARTIFACT_PAGES, surface.ARTIFACT_PAGES))
        self.assertTrue(summary["partial"])


class SeedingRuns(unittest.TestCase):
    def test_the_listing_is_not_filtered_by_status_and_unfinished_runs_are_skipped(self):
        def gh(*args, **kw):
            if "/jobs" in args[1]:
                return {"jobs": [{"name": "Seed (urtc)", "conclusion": "success"}]}
            if "status=" in args[1]:
                return {"total_count": 0, "workflow_runs": []}      # what GitHub answered for a switched off workflow
            return {"workflow_runs": [{"id": 2, "status": "queued", "created_at": "2026-01-02T00:00:00Z"},
                                      {"id": 1, "status": "completed", "conclusion": "success", "created_at": "2026-01-01T00:00:00Z"}]}

        per_board, last_any, error = roadmap_a9.last_runs(gh, datetime(2026, 1, 3, tzinfo=timezone.utc))
        self.assertIsNone(error)
        self.assertEqual((last_any["age_days"], sorted(per_board)), (2.0, ["urtc"]))


if __name__ == "__main__":
    unittest.main()
