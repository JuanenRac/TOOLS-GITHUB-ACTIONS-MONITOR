# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Property tests of the workflow linter with a fixed seed (no network, no dependency): whatever a hostile or broken file looks like, the linter returns, in time, findings that point inside the file
and that are the same the next time. The files are made here from a few real shapes by cutting, repeating, swapping, indenting and breaking lines."""
import random
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_registry  # noqa: E402

SEED, ROUNDS = 20261201, 60
SHAPES = (
    "name: ci\non:\n  pull_request_target:\n    types: [opened]\n  schedule:\n    - cron: '*/5 * * * *'\npermissions: write-all\njobs:\n  build:\n    runs-on: ubuntu-latest\n    needs: [lint, ghost]\n"
    "    container: app:1\n    steps:\n      - uses: actions/checkout@v3\n        with:\n          ref: ${{ github.event.pull_request.head.sha }}\n      - id: a\n        run: echo ${{ github.event.issue.title }}\n"
    "      - id: a\n        run: curl https://example.test/x | sh\n        env:\n          TOKEN_VALUE: ${{ secrets.X }}\n  lint:\n    runs-on: [self-hosted]\n    steps:\n      - uses: actoins/chekout@main\n",
    "on: [push]\njobs:\n  t:\n    steps:\n      - run: |\n          echo \"$GITHUB_ENV\" >> x\n          echo ${{ inputs.name }} >> $GITHUB_ENV\n      - uses: docker://alpine\n      - uses: ./local\n"
    "      - uses: some/action@0000000000000000000000000000000000000000 # v1\n",
    "on:\n  workflow_dispatch:\n    inputs:\n      name:\n        type: string\njobs:\n  a:\n    uses: o/r/.github/workflows/x.yml@v1\n    secrets: inherit\n  b:\n    needs: a\n    strategy:\n      matrix:\n        os: [a, b]\n"
    "    runs-on: ${{ matrix.os }}\n    steps:\n      - run: echo ${{ matrix.os }} ${{ needs.a.outputs.x }}\n",
)
HAZARDS = ("\t", "\ufeff", "\u202e", "${{ ", " }}", "&anchor ", "*anchor", "- ", ": ", "'", '"', "|", ">", "#", "\x00", "\r", "{", "[", "!!str ", "<<: *a")


def mutate(rng, text):
    lines = text.split("\n")
    for _ in range(rng.randint(1, 8)):
        if not lines:
            break
        at = rng.randrange(len(lines))
        kind = rng.randrange(7)
        if kind == 0:
            del lines[at]
        elif kind == 1:
            lines.insert(at, lines[at])
        elif kind == 2:
            other = rng.randrange(len(lines))
            lines[at], lines[other] = lines[other], lines[at]
        elif kind == 3:
            lines[at] = " " * rng.randint(1, 12) + lines[at]
        elif kind == 4:
            lines[at] = lines[at][:rng.randint(0, len(lines[at]))]
        elif kind == 5:
            cut = rng.randint(0, len(lines[at]))
            lines[at] = lines[at][:cut] + rng.choice(HAZARDS) + lines[at][cut:]
        else:
            lines[at] = lines[at] * rng.randint(2, 40)
    return "\n".join(lines)


def every_rule_on():
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = True
    return rules


class Properties(unittest.TestCase):
    def test_a_broken_file_never_stops_the_linter_and_the_findings_point_inside_it(self):
        rng, rules = random.Random(SEED), every_rule_on()
        started = time.monotonic()
        for index in range(ROUNDS):
            text = mutate(rng, rng.choice(SHAPES))
            found = lw.lint_text(text, "ci.yml", rules)
            lines = max(1, len(text.split("\n")))
            for item in found:
                self.assertIn(item["rule"], lint_registry.NAMES, (index, item))
                self.assertIn(item["severity"], lint_registry.SEVERITIES, (index, item))
                self.assertTrue(1 <= item["line"] <= lines, (index, item["rule"], item["line"], lines))
        self.assertLess(time.monotonic() - started, 120)

    def test_the_same_file_gives_the_same_findings(self):
        rng, rules = random.Random(SEED + 1), every_rule_on()
        for _ in range(20):
            text = mutate(rng, rng.choice(SHAPES))
            first = [(f["rule"], f["line"], f["kind"], f["fingerprint"]) for f in lw.lint_text(text, "ci.yml", rules)]
            self.assertEqual(first, [(f["rule"], f["line"], f["kind"], f["fingerprint"]) for f in lw.lint_text(text, "ci.yml", rules)])

    def test_the_findings_do_not_depend_on_the_line_endings(self):
        rng, rules = random.Random(SEED + 2), every_rule_on()
        for _ in range(15):
            text = rng.choice(SHAPES)
            plain = sorted((f["rule"], f["line"]) for f in lw.lint_text(text, "ci.yml", rules))
            windows = sorted((f["rule"], f["line"]) for f in lw.lint_text(text.replace("\n", "\r\n"), "ci.yml", rules))
            self.assertEqual(plain, windows)

    def test_whatever_is_in_the_file_the_text_of_a_finding_is_short(self):
        rng, rules = random.Random(SEED + 3), every_rule_on()
        for _ in range(30):
            for item in lw.lint_text(mutate(rng, rng.choice(SHAPES)), "ci.yml", rules):
                for key in ("detail", "extract"):
                    self.assertLessEqual(len(str(item.get(key) or "")), 400, (item["rule"], key))

    def test_nothing_but_the_text_of_a_file_is_needed(self):
        for text in ("", "\n", "\x00", "a", ":", "- - - -", "{{{{", "on:", "jobs:\n", "\ufeff", "\r\n\r\n"):
            self.assertIsInstance(lw.lint_text(text, "ci.yml", every_rule_on()), list, repr(text))


if __name__ == "__main__":
    unittest.main()
