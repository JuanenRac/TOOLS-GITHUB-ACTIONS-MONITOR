# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The wider checks of the workflow linter: every one is off until it is switched on, finds its case and leaves a correct file alone."""
import base64
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.integrations import action_inputs, external_linters  # noqa: E402
from github_actions_monitor.security import lint_validity, lint_expr, lint_reach, lint_uses  # noqa: E402

SHA = "a" * 40
HIDDEN = chr(0x202E)


def rules_with(*names, **extra):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name in names
    rules.update(extra)
    return rules


def job(steps, head="on: [push]\n"):
    return head + "jobs:\n  t:\n    runs-on: x\n    steps:\n" + steps


def repo(files):
    folder = tempfile.TemporaryDirectory()
    for name, text in files.items():
        path = Path(folder.name) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return folder


class Scripts(unittest.TestCase):
    FILES = {".github/workflows/ci.yml": job("      - run: ./tools/build.sh && python ../outside.py\n"), "tools/build.sh": "echo a" + HIDDEN + "\n",
             ".github/scripts/ok.py": "print(1)\n", "other.sh": HIDDEN + "\n"}

    def test_only_when_switched_on(self):
        with repo(self.FILES) as folder:
            self.assertEqual(lw.lint_path(folder, rules_with("hidden_unicode")), [])
            found = lw.lint_path(folder, rules_with("hidden_unicode", _scripts=True))
        self.assertEqual([(f["file"], f["rule"]) for f in found], [("tools/build.sh", "hidden_unicode")])

    def test_the_setting(self):
        self.assertNotIn("_scripts", lw.settings(None)["rules"])
        self.assertTrue(lw.settings({"lint": {"scripts": {"enabled": True}}})["rules"]["_scripts"])


class ActionUpdates(unittest.TestCase):
    WORKFLOW = job("      - uses: actions/checkout@v4\n")

    def found(self, files, *names):
        with repo({".github/workflows/ci.yml": self.WORKFLOW, **files}) as folder:
            return [f["rule"] for f in lw.lint_path(folder, rules_with(*names))]

    def test_missing_and_present(self):
        self.assertEqual(self.found({}), [])
        self.assertEqual(self.found({}, "no_actions_updates"), ["no_actions_updates"])
        self.assertEqual(self.found({".github/dependabot.yml": "updates:\n  - package-ecosystem: npm\n"}, "no_actions_updates"), ["no_actions_updates"])
        self.assertEqual(self.found({".github/dependabot.yml": "updates:\n  - package-ecosystem: \"github-actions\"\n"}, "no_actions_updates"), [])
        self.assertEqual(self.found({"renovate.json": "{}"}, "no_actions_updates"), [])


class Shape(unittest.TestCase):
    BAD = {"unknown_key": (job("      - run: a\n        timeout: 3\n"), "on: [push]\njob: {}\njobs:\n  t:\n    runs-on: x\n", job("      - uses: a/b@v1\n        run: x\n")),
           "invalid_matrix": ("on: [push]\njobs:\n  t:\n    strategy:\n      matrix:\n        os: []\n    runs-on: x\n",
                              "on: [push]\njobs:\n  t:\n    strategy:\n      matrix:\n        os: [a]\n        exclude:\n          - py: 3\n    runs-on: x\n"),
           "invalid_glob": ("on:\n  push:\n    branches: ['a[']\njobs:\n  t:\n    runs-on: x\n", "on:\n  push:\n    paths:\n      - '!docs/**'\njobs:\n  t:\n    runs-on: x\n",
                            "on:\n  push:\n    tags: [v1]\n    tags-ignore: [v2]\njobs:\n  t:\n    runs-on: x\n")}
    GOOD = ("on:\n  push:\n    branches:\n    - main\n    - 'v[0-9]+.*'\n    - '!old/**'\njobs:\n  t:\n    runs-on: x\n    strategy:\n      matrix:\n        os: [a, b]\n        py: ${{ fromJSON(vars.P) }}\n"
            "    steps:\n      - name: s\n        run: |\n          timeout: 3\n        env:\n          anything: 1\n")

    def test_shape(self):
        for rule, texts in self.BAD.items():
            self.assertEqual(lw.lint_text(texts[0], "ci.yml", rules_with()), [], rule)
            for text in texts:
                self.assertEqual({f["rule"] for f in lw.lint_text(text, "ci.yml", rules_with(rule))}, {rule}, text)
        self.assertEqual(lw.lint_text(self.GOOD, "ci.yml", rules_with(*self.BAD)), [])

class OwnAction(unittest.TestCase):
    def test_metadata(self):
        files = {".github/workflows/ci.yml": job("      - uses: ./.github/actions/a\n"),
                 ".github/actions/a/action.yml": "name: a\nruns:\n  using: composite\n  steps:\n    - run: x\n",
                 "action.yml": "name: r\ndescription: d\nruns:\n  using: node16\n  main: i.js\n"}
        with repo(files) as folder:
            self.assertEqual(lw.lint_path(folder, rules_with()), [])
            found = lw.lint_path(folder, rules_with("action_metadata"))
        self.assertEqual(sorted((f["file"], f["detail"]) for f in found), [(".github/actions/a/action.yml", "description"), (".github/actions/a/action.yml", "shell"), ("action.yml", "node16")])


class Contexts(unittest.TestCase):
    def test_contexts_and_functions(self):
        bad = "on: [push]\njobs:\n  t:\n    runs-on: ${{ env.X }}\n    steps:\n      - if: secrets.A != ''\n        run: echo ${{ always() }} ${{ lower('a') }}\n"
        good = ("on: [push]\nenv:\n  A: ${{ secrets.A }}\njobs:\n  t:\n    runs-on: ${{ matrix.os }}\n    if: github.ref == 'refs/heads/env.x' && !cancelled()\n    steps:\n"
                "      - if: env.A != '' && hashFiles('a') != ''\n        run: echo ${{ secrets.A }} ${{ format('{0}', steps.a.outputs.b) }}\n")
        on = rules_with("context_unavailable", "unknown_function")
        self.assertEqual(sorted(f["detail"] for f in lw.lint_text(bad, "ci.yml", on)), ["always", "env", "lower", "secrets"])
        self.assertEqual(lw.lint_text(good, "ci.yml", on), [])
        self.assertEqual(lw.lint_text(bad, "ci.yml", rules_with()), [])

class Evaluator(unittest.TestCase):
    def test_values(self):
        for text, value in (("true && !false", True), ("'A' == 'a'", True), ("github.ref == 'x' && false", False), ("github.ref == 'x' || 1 == 1", True), ("contains('abc', 'B')", True),
                            ("github.ref == 'x'", lint_expr.UNKNOWN), ("failure()", lint_expr.UNKNOWN), ("(", lint_expr.UNKNOWN), ("always()", True)):
            self.assertEqual(lint_expr.evaluate(text), value, text)

    def test_only_when_on_and_only_what_cannot_happen(self):
        head = "on: [issues]\njobs:\n  t:\n    runs-on: x\n    strategy:\n      matrix:\n        v: [a, b]\n    steps:\n"
        dead = head + "      - if: false\n        run: echo ${{ github.event.issue.title }}\n"
        live = head + "      - run: echo ${{ github.event.issue.title }}\n"
        on = rules_with("injection", _evaluate=True)
        self.assertTrue(lw.lint_text(dead, "ci.yml", rules_with("injection")))
        self.assertEqual(lw.lint_text(dead, "ci.yml", on), [])
        self.assertTrue(lw.lint_text(live, "ci.yml", on))
        self.assertTrue(lw.settings({"lint": {"evaluate": {"enabled": True}}})["rules"]["_evaluate"])


class Unreachable(unittest.TestCase):
    def test_dead_jobs(self):
        text = ("on: [push]\njobs:\n  a:\n    if: github.event_name == 'release'\n    runs-on: x\n  b:\n    needs: a\n    runs-on: x\n  c:\n    needs: a\n    if: always()\n    runs-on: x\n"
                "  d:\n    if: github.ref == 'x'\n    runs-on: x\n")
        found = lw.lint_text(text, "ci.yml", rules_with("unreachable_job"))
        self.assertEqual([(f["detail"], f["kind"]) for f in found], [("a", "condition"), ("b", "needs")])
        self.assertEqual(lw.lint_text(text, "ci.yml", rules_with()), [])


class AttackPath(unittest.TestCase):
    TEXT = ("on: [pull_request_target]\npermissions: write-all\njobs:\n  t:\n    runs-on: x\n    steps:\n      - uses: actions/checkout@v4\n        with:\n          ref: ${{ github.event.pull_request.head.sha }}\n"
            "      - run: make\n        env:\n          K: ${{ secrets.KEY }}\n")

    def test_a_path_and_a_gate(self):
        on = rules_with("attack_path")
        found = lw.lint_text(self.TEXT, "ci.yml", on)
        self.assertEqual([(f["detail"], f["severity"], f["kind"]) for f in found], [("pull_request_target > checkout > secrets,write", "bad", "proven")])
        gated = self.TEXT.replace("    runs-on: x\n", "    runs-on: x\n    if: github.event.pull_request.head.repo.fork == false\n")
        self.assertEqual(lw.lint_text(gated, "ci.yml", on), [])
        self.assertEqual(lw.lint_text(self.TEXT.replace("pull_request_target]", "push]"), "ci.yml", on), [])

class Gates(unittest.TestCase):
    def test_only_behind_a_proven_gate(self):
        text = "on: [issue_comment]\njobs:\n  t:\n    if: github.event.comment.author_association == 'OWNER'\n    runs-on: x\n    steps:\n      - run: echo ${{ github.event.comment.body }}\n"
        on = rules_with("injection", _simulate=True)
        self.assertEqual([f["severity"] for f in lw.lint_text(text, "ci.yml", rules_with("injection"))], ["warn"])
        self.assertEqual([f["severity"] for f in lw.lint_text(text, "ci.yml", on)], ["info"])
        self.assertEqual([f["severity"] for f in lw.lint_text(text.replace("    if: github.event.comment.author_association == 'OWNER'\n", ""), "ci.yml", on)], ["warn"])
        self.assertTrue(lw.settings({"lint": {"simulate": {"enabled": True}}})["rules"]["_simulate"])

class Questions(unittest.TestCase):
    def test_three_answers_per_job(self):
        text = "on: [pull_request_target]\njobs:\n  open:\n    runs-on: x\n    steps:\n      - run: a\n  shut:\n    if: false\n    runs-on: x\n"
        rows = lint_reach.questions(text)
        self.assertEqual([(r["job"], r["gate"]["answer"], r["runs"]["answer"]) for r in rows], [("open", "open", "yes"), ("shut", "closed", "no")])
        with repo({".github/workflows/ci.yml": text}) as folder:
            self.assertEqual(lw.main(["--questions", folder]), 0)

class Calls(unittest.TestCase):
    def test_caller_against_called(self):
        called = ("on:\n  workflow_call:\n    inputs:\n      who:\n        required: true\n        type: string\n    secrets:\n      KEY:\n        required: false\njobs:\n  t:\n    runs-on: x\n"
                  "    steps:\n      - run: echo ${{ inputs.who }} ${{ inputs.whom }} ${{ secrets.OTHER }} ${{ secrets.KEY }}\n")
        caller = "on: [push]\njobs:\n  a:\n    uses: ./.github/workflows/called.yml\n    with:\n      wh: x\n  b:\n    uses: ./.github/workflows/none.yml\n"
        with repo({".github/workflows/ci.yml": caller, ".github/workflows/called.yml": called}) as folder:
            self.assertEqual(lw.lint_path(folder, rules_with()), [])
            found = lw.lint_path(folder, rules_with("reusable_call", "undeclared_reference"))
        self.assertEqual(sorted((f["rule"], f["detail"], f["kind"]) for f in found), [
            ("reusable_call", "none.yml", "no_file"), ("reusable_call", "wh", "unknown_input"), ("reusable_call", "who", "missing_input"),
            ("undeclared_reference", "OTHER", "secret"), ("undeclared_reference", "whom", "input")])

class WithInputs(unittest.TestCase):
    ACTION = "name: a\ndescription: d\ninputs:\n  who:\n    default: x\nruns:\n  using: composite\n  steps: []\n"

    def test_local_and_remote(self):
        text = job("      - uses: ./a\n        with:\n          who: 1\n          wha: 2\n      - uses: o/r@" + SHA + "\n        with:\n          nope: 1\n")
        with repo({".github/workflows/ci.yml": text, "a/action.yml": self.ACTION}) as folder:
            self.assertEqual([f["detail"] for f in lw.lint_path(folder, rules_with("unknown_with"))], ["wha"])
        asked = []

        def read(endpoint):
            asked.append(endpoint)
            return {"content": base64.b64encode(self.ACTION.encode()).decode()}

        with tempfile.TemporaryDirectory() as folder:
            reader = action_inputs.Reader(read, Path(folder))
            self.assertEqual(reader.text("o/r@" + SHA), self.ACTION)
            self.assertEqual(action_inputs.Reader(read, Path(folder)).text("o/r@" + SHA), self.ACTION)
            self.assertIsNone(reader.text("o/../r@v1"))
        self.assertEqual(len(asked), 1)

class UsesRecords(unittest.TestCase):
    def test_every_form(self):
        text = job("".join("      - uses: %s\n" % u for u in ("a/b@" + SHA + " # v1.2.3", "a/b/c@main", "./local", "docker://alpine:3", "o/r/.github/workflows/x.yml@v1", "a/b")))
        got = [(r["form"], r["ref_kind"], r["version_note"]) for r in lint_uses.records(text)]
        self.assertEqual(got, [("action", "sha", "v1.2.3"), ("action", "name", ""), ("local_action", "local", ""), ("docker", "name", ""), ("reusable_workflow", "name", ""), ("action", "none", "")])
        self.assertEqual([lint_uses.classify(t) for t in (text, "name: a\nruns:\n  using: composite\n", "version: 2\nupdates: []\n", "a: 1\n")], list(lint_uses.KINDS))
        with repo({".github/workflows/ci.yml": text}) as folder:
            self.assertEqual(lw.main(["--uses", folder]), 0)

class Composite(unittest.TestCase):
    def test_only_when_on(self):
        files = {".github/workflows/ci.yml": job("      - uses: ./a\n"), "a/action.yml": "name: a\nruns:\n  using: composite\n  steps:\n    - uses: x/y@v1\n"}
        with repo(files) as folder:
            self.assertEqual(lw.lint_path(folder, rules_with("unpinned_uses")), [])
            found = lw.lint_path(folder, rules_with("unpinned_uses", _local_actions=True))
        self.assertEqual([(f["file"], f["rule"]) for f in found], [("a/action.yml", "unpinned_uses")])
        self.assertTrue(lw.settings({"lint": {"local_actions": {"enabled": True}}})["rules"]["_local_actions"])

class ActionsTable(unittest.TestCase):
    def test_the_person_table(self):
        with repo({"t.json": '{"version": 1, "oldest_major": {"Me/Tool": 3}}', "bad.json": '{"version": 1, "oldest_major": {"x": "1"}}'}) as folder:
            table = lint_validity.user_table(Path(folder) / "t.json")
            self.assertEqual(lint_validity.user_table(Path(folder) / "bad.json"), {})
            self.assertEqual(lint_validity.user_table(Path(folder) / "none.json"), {})
        text = job("      - uses: me/tool@v2\n")
        self.assertEqual(lw.lint_text(text, "ci.yml", rules_with("outdated_action")), [])
        self.assertEqual([f["rule"] for f in lw.lint_text(text, "ci.yml", rules_with("outdated_action", _actions=table))], ["outdated_action"])

class External(unittest.TestCase):
    def test_preprocess_and_missing_tool(self):
        text = job("      - run: |\n          echo ${{ github.ref }}\n          ls\n")
        self.assertEqual(external_linters.scripts(text), [(7, "echo " + "_" * 17 + "\nls\n")])
        with repo({".github/workflows/ci.yml": text}) as folder:
            files = lw.workflow_files(folder)
            self.assertEqual(external_linters.scan(files, rules_with(), which=lambda name: None), ([], []))
            self.assertEqual(external_linters.scan(files, rules_with("actionlint"), which=lambda name: None), ([], ["actionlint"]))

class Startup(unittest.TestCase):
    def test_only_validity_rules(self):
        rules = lw.startup_rules()
        found = lw.lint_text("on: [push]\njobs:\n  t:\n    needs: gone\n    runs-on: x\n    steps:\n      - uses: a/b@v1\n", "ci.yml", rules)
        self.assertEqual([f["rule"] for f in found], ["unknown_needs"])

class StrictConfig(unittest.TestCase):
    def test_names_what_is_not_applied(self):
        config = {"lint": {"ignore": ["a:b:c", "typo"], "own_owners": ["ok", "not ok"]}, "ai_alerts": {"transient_patterns": ["timeout", "(a+)+$", "("]}}
        self.assertEqual(lw.strict_problems(config), [])
        config["lint"]["strict_config"] = {"enabled": True}
        self.assertEqual([(k.split(".")[-1], w) for k, _e, w in lw.strict_problems(config)], [("ignore", "invalid"), ("own_owners", "invalid"), ("transient_patterns", "runaway"), ("transient_patterns", "invalid")])


if __name__ == "__main__":
    unittest.main()
