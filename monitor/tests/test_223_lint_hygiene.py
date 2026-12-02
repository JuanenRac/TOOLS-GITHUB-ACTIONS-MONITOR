# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The hygiene rules of the workflow linter: every one finds its mistake, leaves a correct file alone and is off until it is switched on."""
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
import _timing  # noqa: E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_hygiene, lint_repo  # noqa: E402

SHA = "a" * 40


def only(rule, lists=None):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    if lists is not None:
        rules["_lists"] = lists
    return rules


def job(steps, on="push"):
    return "on: [" + on + "]\njobs:\n  t:\n    runs-on: x\n    steps:\n" + steps


def run(command):
    return job("      - run: " + command + "\n")


def gate(extra):
    return "on: [push]\njobs:\n  a:\n    runs-on: x\n  all-green:\n    needs: [a]\n    if: always()\n    runs-on: x\n    steps:\n      - run: " + extra + "\n"


# rule: (texts that must be found, texts that must not)
CASES = {
    "false_green": (
        (run("make || exit 0"), run("make || :"), run("make; true"), run("flake8 --exit-zero ."), run("jest --passWithNoTests"), run("trivy --exit-code 0 ."),
         job("      - uses: a/b@v1\n        with:\n          fail_ci_if_error: false\n"), job("      - uses: a/b@v1\n        with:\n          soft_fail: true\n"), gate("echo ok")),
        (run("make"), run("exit 0"), run("test -f x || exit 1"), run("trivy --exit-code 1 ."), gate("test '${{ needs.a.result }}' = success"), gate("echo '${{ toJSON(needs) }}'"),
         job("      - uses: a/b@v1\n        with:\n          fail_ci_if_error: true\n"))),
}


def release(extra):
    return job("      - run: npm publish\n" + extra)


CASES["artifact_retention"] = (
    (release("      - uses: actions/upload-artifact@v4\n        with:\n          name: x\n"),),
    (release("      - uses: actions/upload-artifact@v4\n        with:\n          retention-days: 3\n"), job("      - uses: actions/upload-artifact@v4\n")))
CASES["image_registry"] = (
    (run("docker push registry.example.com/team/app:1"), run("docker push x/y && docker login -u a evil.example.net"),
     job("      - uses: docker/build-push-action@v6\n        with:\n          tags: |\n            quay.example.org/a/b:1\n")),
    (run("docker push ghcr.io/a/b:1"), run("docker push team/app:1.2"), run("docker push ${{ env.REGISTRY }}/a/b"),
     job("      - uses: docker/build-push-action@v6\n        with:\n          tags: a/b:latest\n")))


def merge(command, bot="if: github.actor == 'dependabot[bot]'"):
    return "on: [pull_request]\njobs:\n  t:\n    " + bot + "\n    runs-on: x\n    steps:\n      - run: " + command + "\n"


CASES["bot_automerge"] = (
    (merge("gh pr merge --merge $URL"), merge("gh pr merge --auto --squash $URL"), merge("gh pr merge --admin 1", "if: true")),
    (merge("gh pr merge --auto $URL", "if: steps.m.outputs.update-type == 'version-update:semver-patch' && github.actor == 'dependabot[bot]'"), merge("gh pr merge --squash 1", "if: true"), merge("gh pr view 1")))


def uses(spec):
    return job("      - uses: " + spec + "\n")


CASES["moving_tag"] = (
    (uses("a/b@main"), uses("a/b@latest"), uses("a/b@v2-latest")),
    (uses("a/b@v3"), uses("a/b@" + SHA), uses("./local"), uses("docker://alpine:latest"), uses("slsa-framework/slsa-github-generator/.github/workflows/x.yml@main")))
CASES["tag_pin"] = (
    (uses("a/b@v3"), uses("a/b@v3.1.2"), uses("a/b@abc1234")),
    (uses("a/b@" + SHA), uses("a/b@main"), uses("./local"), uses("slsa-framework/slsa-github-generator/.github/workflows/x.yml@v2.0.0")))


CASES["compromised_action"] = (
    (uses("tj-actions/changed-files@v45"), uses("reviewdog/action-setup@v1")),
    (uses("tj-actions/changed-files@" + SHA), uses("a/b@v1")))


class Lists(unittest.TestCase):
    def test_the_lists_of_the_person(self):
        self.assertEqual(len(lw.lint_text(uses("a/b@rolling"), rules=only("moving_tag", {"moving_tags": ["roll*"]}))), 1)
        self.assertEqual(lw.lint_text(uses("a/b/c@v1"), rules=only("tag_pin", {"tag_required": ["A/B"]})), [])


class Repository(unittest.TestCase):
    def found(self, rule, files):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in {".github/workflows/a.yml": "on: [push]\n", **files}.items():
                target = Path(folder) / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
            return [f for f in lw.lint_path(folder, only(rule)) if f["rule"] == rule]

    def test_an_owner_of_the_workflows(self):
        self.assertEqual(len(self.found("workflow_owners", {})), 1)
        self.assertEqual(len(self.found("workflow_owners", {"CODEOWNERS": "docs/ @a\n"})), 1)
        self.assertEqual(len(self.found("workflow_owners", {".github/CODEOWNERS": "* @a\n/.github/\n"})), 1)
        for text in ("* @a\n", "/.github/ @a\n", ".github/workflows/ @org/team\n"):
            self.assertEqual(self.found("workflow_owners", {".github/CODEOWNERS": text}), [], text)


class Rules(unittest.TestCase):
    def test_a_registry_of_the_list_is_allowed(self):
        text = run("docker push registry.example.com/team/app:1")
        self.assertEqual(lw.lint_text(text, rules=only("image_registry", {"allowed_registries": ["registry.example.com"]})), [])
        self.assertEqual(lw.settings({"lint": {"allowed_registries": ["a.example"]}})["rules"]["_lists"], {"allowed_registries": ["a.example"]})

    def test_each_rule_finds_and_leaves_alone(self):
        for rule, (bad, good) in CASES.items():
            for text in bad:
                self.assertTrue(lw.lint_text(text, rules=only(rule)), (rule, text))
            for text in good:
                self.assertEqual(lw.lint_text(text, rules=only(rule)), [], (rule, text))

    def test_every_rule_is_off_by_default_and_has_a_case(self):
        rules = lw.settings(None)["rules"]
        for rule in lint_hygiene.RULES + lint_repo.RULES:
            self.assertFalse(rules[rule]["enabled"], rule)
            self.assertTrue(rule in CASES or rule in lint_repo.RULES, rule)

    def test_a_hostile_file_is_fast(self):
        rules = lw.settings(None)["rules"]
        for rule in lint_hygiene.RULES:
            rules[rule]["enabled"] = True
        text = job(("      - run: " + "|| ; --exit-code https://a/" * 100 + "\n") * 300)
        start = time.time()
        lw.lint_text(text, rules=rules)
        self.assertLess(time.time() - start, _timing.limit(20))


if __name__ == "__main__":
    unittest.main()
