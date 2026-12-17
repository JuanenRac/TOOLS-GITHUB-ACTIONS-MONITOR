# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The setup of the coverage-guided fuzzing (ClusterFuzzLite) of the reader of workflow files: the workflow pins its actions by commit and has no write access, the build script packs the file that exists,
the entry point can be imported without the fuzzer and runs the same property as the fixed-seed run, and the seeds that the build packs are real workflows."""
import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tools"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402

WORKFLOW = ROOT / ".github" / "workflows" / "cflite.yml"
BUILD = ROOT / ".clusterfuzzlite" / "build.sh"
HAS_REPO = (ROOT / ".github" / "workflows").is_dir()      # in the repository a missing file still fails


@unittest.skipUnless(HAS_REPO, "needs the repository root (.github/workflows), not part of the installed zip")
class Workflow(unittest.TestCase):
    def test_every_action_is_pinned_by_its_commit(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        uses = re.findall(r"^\s*-?\s*uses:\s*(\S+)", text, re.MULTILINE)
        self.assertEqual(sorted(spec.split("@")[0] for spec in uses), ["actions/checkout", "actions/setup-python"])      # the only third-party actions that the repository allows
        for spec in uses:
            self.assertRegex(spec, r"^actions/[a-z-]+@[0-9a-f]{40}\Z", spec)

    def test_nothing_can_be_written_and_only_the_contents_are_read(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("\npermissions: {}\n", text)
        self.assertEqual(re.findall(r"^\s+(\w[\w-]*): (read|write)\s*$", text, re.MULTILINE), [("contents", "read")])

    def test_it_runs_on_a_change_of_the_reader_weekly_and_by_hand(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        for needle in ("pull_request:", "workflow_dispatch:", "monitor/tools/fuzz_lint.py", "monitor/tests/fixtures/lint_*.json", "atheris==2.3.0", "--write-seeds"):
            self.assertIn(needle, text)
        self.assertNotIn("schedule:", text)   # runs on a change or by hand, never on a timer
        self.assertNotIn("pull_request_target", text)


class Build(unittest.TestCase):
    @unittest.skipUnless(HAS_REPO, "needs the repository root (.clusterfuzzlite), not part of the installed zip")
    def test_the_build_packs_a_file_that_exists_and_the_seeds_it_reads_exist(self):
        script = BUILD.read_text(encoding="utf-8")
        self.assertNotIn("\r", script)
        target = re.search(r"compile_python_fuzzer (\S+)", script).group(1)
        self.assertTrue((HERE / target).is_file(), target)
        for name in re.findall(r'"(lint_[a-z_]+\.json)"', script):
            self.assertTrue((HERE / "tests" / "fixtures" / name).is_file(), name)

    def test_the_seeds_are_written_as_files_by_the_entry_point(self):
        import tempfile
        import fuzz_lint_atheris
        with tempfile.TemporaryDirectory() as folder:
            number = fuzz_lint_atheris.write_seeds(folder)
            self.assertGreaterEqual(number, 80)
            self.assertEqual(len(list(Path(folder).glob("seed_*.yml"))), number)

    def test_the_seeds_are_workflow_texts(self):
        count = 0
        for name in ("lint_corpus.json", "lint_rule_examples.json"):
            for key, entry in json.loads((HERE / "tests" / "fixtures" / name).read_text(encoding="utf-8")).items():
                if isinstance(entry, dict) and "text" in entry:
                    self.assertIsInstance(entry["text"], str, key)
                    count += 1
        self.assertGreaterEqual(count, 80)


class EntryPoint(unittest.TestCase):
    def test_it_can_be_imported_without_the_fuzzer_and_runs_the_property(self):
        import fuzz_lint_atheris
        fuzz_lint_atheris.test_one_input(b"on: [push]\njobs:\n  a:\n    steps:\n      - uses: a/b@v1\n")
        fuzz_lint_atheris.test_one_input(b"\xff\xfe\x00 not a workflow")
        fuzz_lint_atheris.test_one_input(b"")

    def test_without_the_fuzzer_it_says_what_to_use_instead(self):
        import fuzz_lint_atheris
        if fuzz_lint_atheris.atheris is None:
            with self.assertRaises(SystemExit) as caught:
                fuzz_lint_atheris.main()
            self.assertIn("fuzz_lint.py", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
