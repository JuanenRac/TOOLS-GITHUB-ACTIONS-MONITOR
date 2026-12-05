# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Corrections around the release and the start of a cycle: a draft is published only when its signatures verify, the attestation names the workflow that must have made it, the signed gate installs
pinned packages, a slow secret backend never holds a call of gh, the identity migration runs before the cycle and the static demo loads its interpreter with a hash."""
import inspect
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))

from github_actions_monitor.app import actions_monitor      # noqa: E402
from github_actions_monitor.families.supply import installed      # noqa: E402
from github_actions_monitor.security import secretstore      # noqa: E402


def repository_file(case, relative):
    path = HERE.parent / relative
    if not path.is_file():
        case.skipTest("the workflows are not part of the package")
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


class ReleaseT(unittest.TestCase):
    def test_a_draft_is_published_only_after_its_signatures_verify(self):
        text = repository_file(self, ".github/workflows/release-image.yml")
        before = text.split("--draft=false", 1)[0]
        self.assertIn('gh release download "$TAG" --dir signed', before)
        self.assertIn("sign_release.py verify signed", before)

    def test_the_signed_gate_installs_only_pinned_files(self):
        text = repository_file(self, ".github/workflows/release-build.yml")
        installs = [line for line in text.splitlines() if "pip install" in line]
        self.assertTrue(installs)
        for line in installs:
            self.assertIn("--require-hashes", line)
        pins = repository_file(self, ".github/release-requirements.txt")
        rows = [line for line in pins.splitlines() if line and not line.startswith("#")]
        for row in rows:
            self.assertRegex(row, r"\A[a-z0-9-]+==[\d.]+ --hash=sha256:[0-9a-f]{64}\Z")

    def test_the_attestation_must_come_from_the_release_workflow_on_main(self):
        asked = []

        class Done:
            returncode, stdout, stderr = 0, "", ""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / installed.ZIP_NAME).write_bytes(b"zip")
            self.assertEqual(installed.attestation(folder, lambda command: asked.append(command) or Done()), "verified")
        command = asked[0]
        self.assertEqual(command[command.index("--signer-workflow") + 1], installed.REPO + "/.github/workflows/release-build.yml")
        self.assertEqual(command[command.index("--source-ref") + 1], "refs/heads/main")

    def test_the_interpreter_of_the_static_demo_is_loaded_with_its_hash(self):
        text = repository_file(self, "tools/make_public_demo.py")
        for name in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"):
            self.assertRegex(text, '"%s": "[0-9a-f]{64}"' % name.replace(".", "[.]"))
        self.assertIn('<script src="pyodide/pyodide.js"></script>', text)
        self.assertIn('loadPyodide({indexURL:"pyodide/"})', text)


class SlowSecretT(unittest.TestCase):
    def test_a_backend_that_does_not_answer_never_holds_the_call(self):
        release = threading.Event()
        self.addCleanup(release.set)
        calls = []

        def slow(config):
            calls.append(1)
            release.wait(20)
        with mock.patch.dict(secretstore.BACKEND, {"config": {"secrets": {"reload_seconds": 1, "reload_on_rotate": True}}, "at": -10000.0}), \
                mock.patch.dict(secretstore.APPLIED, {"token": ""}), mock.patch.dict(secretstore.RELOAD, {"thread": None}), mock.patch.object(secretstore, "_apply_backend", slow):
            started = time.monotonic()
            secretstore.reload_backend()
            secretstore.BACKEND["at"] = -10000.0
            secretstore.reload_backend()      # while the first read is still going on, no second one is started
            self.assertLess(time.monotonic() - started, 5)
            self.assertEqual(len(calls), 1)
            release.set()
            secretstore.RELOAD["thread"].join(10)


class IdentityFirstT(unittest.TestCase):
    def test_the_migration_runs_before_the_cycle_reads(self):
        source = inspect.getsource(actions_monitor.run_cycle)
        self.assertLess(source.index("identity_first(config)"), source.index("collect(config, publish)"))


if __name__ == "__main__":
    unittest.main()
