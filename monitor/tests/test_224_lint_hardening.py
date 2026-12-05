# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The linter reads repositories that somebody else wrote: nothing in them is run, no link leaves the folder, no line or file costs without limit, what was not read is never clean and the rules about
untrusted text and the code of a pull request see the ways they are really written. Every program and every read of GitHub is a double; nothing here starts `gh` or opens a connection."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from _timing import limit  # noqa: E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.integrations import action_health, external_linters, image_digests  # noqa: E402
from github_actions_monitor.security import lint_lock, lint_online, lint_safe, safe_programs  # noqa: E402
from github_actions_monitor.sentinels import roadmap_defs_data  # noqa: E402

JOB = "on: [push]\npermissions: {}\njobs:\n  t:\n    runs-on: x\n    steps:\n"
SHA = "c" * 40


def write(root, name, text):
    path = Path(root) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def rules(*on):
    out = lw.settings(None)["rules"]
    for name in on:
        out[name]["enabled"] = True
    return out


def found(text, rule="injection", on=()):
    return [f["line"] for f in lw.lint_text(text, "x.yml", rules(*on)) if f["rule"] == rule]


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = lw.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Programs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name) / "repo"
        write(self.repo, ".github/workflows/ci.yml", JOB + "      - run: echo $a\n")

    def plant(self, name):
        path = write(self.repo, name + (".exe" if sys.platform == "win32" else ""), "planted")
        path.chmod(0o755)
        return path

    def test_a_program_that_came_with_the_repository_is_never_found_or_run(self):
        planted = [self.plant(tool) for tool in external_linters.RULES]
        write(self.repo, "actionlint.bat", "@echo off\n")
        path = os.pathsep.join((".", "", str(self.repo)))
        for tool in external_linters.RULES:
            self.assertIsNone(safe_programs.find(tool, [self.repo], path))
        ran = []
        with mock.patch.object(external_linters, "_run", lambda command, text=None: ran.append(command) or []):
            for which in (None, lambda name: str(self.repo / name), lambda name: name):
                with mock.patch.dict(os.environ, {"PATH": path}):
                    _found, failed = external_linters.scan(lw.workflow_files(self.repo), rules(*external_linters.RULES), which=which)
                self.assertEqual(failed, list(external_linters.RULES))
        self.assertEqual(ran, [])
        self.assertTrue(all(p.is_file() for p in planted))

    def test_a_checker_gets_no_credential_its_own_folder_and_no_configuration_of_the_repository(self):
        calls = []

        def fake(command, **kwargs):
            calls.append((command, kwargs["env"], kwargs["cwd"], os.listdir(kwargs["cwd"])))
            return subprocess.CompletedProcess(command, 0, b"[]", b"")

        with mock.patch.dict(os.environ, {"GH_TOKEN": "x", "GITHUB_TOKEN": "y", "AWS_SECRET_ACCESS_KEY": "z"}), mock.patch.object(external_linters.subprocess, "run", fake):
            external_linters.scan(lw.workflow_files(self.repo), rules(*external_linters.RULES), which=lambda name: os.path.abspath("/opt/tools/" + name))
        flags = {Path(c[0][0]).name: c[0] for c in calls}
        self.assertIn("-config-file", flags["actionlint"])
        self.assertIn("--no-config", flags["zizmor"])
        self.assertIn("--norc", flags["shellcheck"])
        for _command, env, cwd, inside in calls:
            self.assertFalse({"GH_TOKEN", "GITHUB_TOKEN", "AWS_SECRET_ACCESS_KEY"} & set(env))
            self.assertEqual(inside, [])
            self.assertNotEqual(Path(cwd), self.repo)

    def test_a_first_policy_does_not_start_programs(self):
        asked = []
        with mock.patch.object(external_linters, "scan", lambda files, on, which=None: asked.append([t for t in external_linters.RULES if on[t]["enabled"]]) or ([], [])):
            run("--init", str(self.repo / "policy.txt"), str(self.repo))
        self.assertEqual([names for names in asked if names], [])


@unittest.skipUnless(shutil.which("git"), "git is not available")
class Git(unittest.TestCase):
    def test_the_programs_of_the_local_configuration_are_not_started(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            marker = root / "marker.txt"
            write(root, "run.py", "from pathlib import Path\nPath(r'%s').write_text('ran')\n" % marker)
            program = '"%s" "%s"' % (Path(sys.executable).as_posix(), (root / "run.py").as_posix())
            write(root, ".github/workflows/ci.yml", JOB)
            write(root, ".gitattributes", "*.yml filter=evil diff=evil\n")

            def git(*args):
                subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True, capture_output=True)

            git("init", "-q")
            git("add", ".github", ".gitattributes")
            git("commit", "-q", "-m", "one")
            for key in ("core.fsmonitor", "filter.evil.clean", "filter.evil.smudge", "diff.evil.textconv"):
                git("config", key, program)
            write(root, ".github/workflows/ci.yml", JOB + "      - run: echo\n")
            code, _out, err = run("--changed-from", "HEAD", str(root))
            run("--branches", "HEAD", str(root))
            self.assertFalse(marker.exists(), err)
            self.assertNotEqual(code, 2, err)


class Expressions(unittest.TestCase):
    def test_repeats_that_take_the_same_text_are_refused(self):
        for bad in (r"\s*\s*\s*x", r"a*a*a*a*!", r"\w+\w+\w+=", r"\w+_\w+=", r".*foo.*bar", r"(?:a?){30}a{30}"):
            self.assertEqual(lint_safe.regex_problem(bad), "overlapping_repeat", bad)
        for good in (r"a+b+", r"secrets\.\w+", r"\s*uses:\s*\S+", r"https?://[a-z.]+/", r"^deploy-[a-z]{1,8}$", r"(foo|bar)\s+=\s+\d+", r".*password"):
            self.assertEqual(lint_safe.regex_problem(good), "", good)

    def test_an_accepted_expression_is_quick_on_a_hostile_line(self):
        start = time.monotonic()
        lint_safe.search(r"\w+!", "a" * 4000)
        self.assertLess(time.monotonic() - start, limit(2))


class Links(unittest.TestCase):
    def test_a_link_that_leaves_the_folder_is_not_handed_to_anything(self):
        with tempfile.TemporaryDirectory() as folder:
            outside = write(folder, "outside/private.yml", "on: push\njobs:\n  secret-job:\n    steps:\n      - uses: actions/private-thing@v1\n")
            repo = Path(folder) / "repo"
            write(repo, ".github/workflows/ci.yml", JOB)
            try:
                os.symlink(outside, repo / ".github" / "workflows" / "link.yml")
                os.symlink(outside, repo / "action.yml")
            except (OSError, NotImplementedError):
                self.skipTest("symbolic links are not available here")
            inside, left = lw.files_inside(repo)
            self.assertEqual(([f.name for f in inside], [f.name for f in left]), (["ci.yml"], ["link.yml"]))
            self.assertIsNone(lw.action_files(repo))
            _code, out, _err = run("--uses", str(repo))
            self.assertNotIn("private-thing", out)


class Cost(unittest.TestCase):
    def test_many_jobs_with_the_validity_rules_take_little(self):
        text = "on: push\njobs:\n" + "".join("  j%d:\n    runs-on: x\n    steps: []\n" % i for i in range(6600))
        start = time.monotonic()
        lw.lint_text(text, "x.yml", rules("unknown_needs", "unknown_step_ref", "duplicate_step_id"))
        self.assertLess(time.monotonic() - start, limit(5))

    def test_calls_that_fan_out_stop_at_a_limit_of_work(self):
        lines = ["def f0():\n    return [1]"] + ["def f%d():\n    return [%s]" % (n, ", ".join("f%d()" % (n - 1) for _ in range(20))) for n in range(1, 6)]
        with tempfile.TemporaryDirectory() as folder:
            path = write(folder, "defs.py", "\n".join(lines) + "\nBOARDS = f5()\nSMALL = f1()\n")
            start = time.monotonic()
            names = roadmap_defs_data.load(path)
            self.assertNotIn("BOARDS", names)
            self.assertLess(time.monotonic() - start, limit(10))


def failing_read(*_args):
    raise RuntimeError("gh: could not connect")


class NotRead(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = folder.name
        write(self.repo, ".github/workflows/ci.yml", JOB + "      - uses: someorg/someaction@v1.0.0\n")

    def decision(self, config, *argv):
        from github_actions_monitor.app import toolconfig
        with mock.patch.object(toolconfig, "raw_config", lambda: config), mock.patch.object(lw, "_gh_json", failing_read):
            return run("--decision", *argv, self.repo)

    def test_reads_that_fail_are_unknown_and_not_clean(self):
        config = {"lint": {"rules": {"advisory_action": {"enabled": True}, "missing_action": {"enabled": True}}}}
        for argv in (("--use-settings",), ("--use-settings", "--check-actions")):
            code, _out, err = self.decision(config, *argv)
            self.assertEqual(code, 2, err)
            self.assertIn("unknown", err)

    def test_rules_that_cannot_run_are_said_and_are_not_clean(self):
        config = {"airgapped": True, "lint": {"rules": {"advisory_action": {"enabled": True}}}}
        with mock.patch.dict(os.environ, {"MONITOR_AIRGAPPED": "1"}):
            code, _out, err = self.decision(config, "--use-settings")
        self.assertEqual(code, 2, err)
        self.assertIn("advisory_action", err)
        code, _out, err = self.decision({"lint": {"rules": {"repo_jacking": {"enabled": True}}}}, "--use-settings")
        self.assertEqual(code, 2, err)
        self.assertIn("repo_jacking", err)

    def test_only_a_real_404_is_a_missing_answer(self):
        for message, missing in (("gh: Not Found (HTTP 404)", True), ("HTTP 502: bad gateway at /x/404", False), ("gh: Server Error (HTTP 500) Not Found", False)):
            def read(_endpoint, message=message):
                raise RuntimeError(message)

            online = lint_online.Online(read)
            self.assertEqual(online.get("repos/a/b")[0], "missing" if missing else "unread", message)
            self.assertEqual(online.unread, 0 if missing else 1)

    def test_a_repository_this_token_cannot_see_is_not_said_to_lack_the_action(self):
        def read(_endpoint):
            raise RuntimeError("gh: Not Found (HTTP 404)")

        got = []
        lint_online.scan(["      - uses: org/private@v1"], lambda rule, line, detail="", **kw: got.append((rule, kw["kind"])), {"missing_action"}, lint_online.Online(read))
        self.assertEqual(got, [("missing_action", "not_visible")])

    def test_a_tag_that_moved_is_seen_by_the_lockfile(self):
        write(self.repo, ".github/workflows.lock.json", json.dumps({"format": 1, "locked_at": "2000-01-01", "actions": {"someorg/someaction@v1.0.0": {"sha": SHA, "repo_id": 1}}}))
        read = lambda endpoint: {"sha": "d" * 40} if "/commits/" in endpoint else {"id": 1}      # noqa: E731
        got = []
        lint_lock.check(self.repo, lambda rule, file, line, detail="", kind="": got.append(kind), online=lint_online.Online(read))
        self.assertIn("sha_moved", got)

    def test_references_and_images_that_were_not_read_are_counted(self):
        health = action_health.Health(failing_read, clock=lambda: 0)
        health.images.fetch = failing_read
        health.begin(10)
        self.assertEqual(health.refs.findings("a/b@v1", "", ["repo_jacking"]), [])
        health.images.findings("alpine:3@sha256:" + "a" * 64, ["image_stale_digest"])
        self.assertGreaterEqual(health.missed, 2)


class Registry(unittest.TestCase):
    def test_a_redirect_to_another_host_or_to_http_is_refused(self):
        handler = image_digests._SameHost()
        request = image_digests.urllib.request.Request("https://ghcr.io/v2/a/manifests/1", headers={"Authorization": "Bearer x"})
        for target in ("http://ghcr.io/v2/a", "https://other.invalid/v2/a"):
            with self.assertRaises(ValueError):
                handler.redirect_request(request, None, 302, "Found", {}, target)
        self.assertIsNotNone(handler.redirect_request(request, None, 302, "Found", {}, "https://ghcr.io/v2/b"))

    def test_an_answer_that_drips_stops_at_a_deadline(self):
        class Drip:
            def read1(self, _size):
                return b"x"

        with self.assertRaises(TimeoutError):
            image_digests._body(Drip(), time.monotonic() - 1)


class Injection(unittest.TestCase):
    def test_every_context_that_a_stranger_writes_is_seen(self):
        for context in ("event.pull_request.head.ref", "event.pull_request.head.label", "event.pull_request.head.repo.default_branch", "event.review_comment.body", "event.head_commit.author.name",
                        "event.head_commit.author.email", "event.commits[0].message", "event.commits[0].author.name", "event.workflow_run.head_branch", "event.workflow_run.head_commit.message",
                        "event.issue.title", "head_ref"):
            self.assertEqual(found(JOB + '      - run: echo "${{ github.%s }}"\n' % context), [7], context)
        for safe in ("event.pull_request.head.sha", "event.pull_request.number", "head_ref == 'main'"):
            self.assertEqual(found(JOB + '      - run: echo "${{ github.%s }}"\n' % safe), [], safe)

    def test_env_after_a_run_on_the_dash_line_is_the_safe_form(self):
        text = JOB + '      - run: echo "$TITLE"\n        env:\n          TITLE: ${{ github.event.issue.title }}\n'
        self.assertEqual(found(text), [])
        self.assertEqual(found(JOB + "      - run: |\n          echo ${{ github.event.issue.title }}\n"), [8])
        self.assertEqual(found(JOB + "      - run: echo a\n          ${{ github.event.issue.title }}\n"), [8])


class PullRequestTarget(unittest.TestCase):
    def text(self, step, on="on: pull_request_target"):
        return on + "\npermissions: {}\njobs:\n  t:\n    runs-on: x\n    steps:\n" + step

    def test_the_ways_the_code_of_the_pull_request_is_taken(self):
        checkout = "      - uses: actions/checkout@v4\n        with:\n"
        head = "          ref: ${{ github.event.pull_request.head.sha }}\n"
        long = "".join("          k%d: v\n" % i for i in range(9))
        for name, text in (("plain", self.text(checkout + head)), ("quoted on", self.text(checkout + head, '"on": pull_request_target')),
                           ("merge", self.text(checkout + "          ref: refs/pull/${{ github.event.pull_request.number }}/merge\n")),
                           ("head", self.text(checkout + "          ref: refs/pull/${{ github.event.number }}/head\n")), ("far", self.text(checkout + long + head)),
                           ("comments", self.text(checkout + "          # a\n" * 12 + head)), ("flow", self.text('      - uses: actions/checkout@v4\n        with: {ref: "${{ github.head_ref }}"}\n')),
                           ("ref first", self.text("      - with:\n" + head + "        uses: actions/checkout@v4\n")),
                           ("fetch", self.text("      - run: git fetch origin pull/${{ github.event.number }}/head:pr\n")), ("gh", self.text("      - run: gh pr checkout 1\n"))):
            self.assertEqual(found(text, "pr_target"), [1], name)

    def test_a_checkout_of_the_base_or_without_the_trigger_is_quiet(self):
        self.assertEqual(found(self.text("      - uses: actions/checkout@v4\n      - uses: a/b@v1\n        with:\n          ref: ${{ github.head_ref }}\n"), "pr_target"), [])
        self.assertEqual(found(self.text("      - run: gh pr checkout 1\n", "on: pull_request"), "pr_target"), [])


if __name__ == "__main__":
    unittest.main()
