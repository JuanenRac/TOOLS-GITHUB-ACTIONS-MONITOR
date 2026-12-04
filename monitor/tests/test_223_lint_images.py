# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules about the digest of an image (with a double of the registry, no network): one platform instead of the index, a pin that is behind and a digest that is gone."""
import hashlib
import json
import sys
import unittest
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.integrations import action_health, image_digests  # noqa: E402
from github_actions_monitor.security import lint_images  # noqa: E402


def digest_of(body):
    return "sha256:" + hashlib.sha256(body).hexdigest()


AMD, ARM, OLD = "sha256:" + "a" * 64, "sha256:" + "b" * 64, "sha256:" + "c" * 64
INDEX = json.dumps({"mediaType": "application/vnd.oci.image.index.v1+json", "manifests": [{"digest": AMD}, {"digest": ARM}]}).encode()
SINGLE = json.dumps({"mediaType": "application/vnd.oci.image.manifest.v1+json", "layers": []}).encode()
NOW = digest_of(INDEX)
SECRET = "credential-value-that-must-not-leak"


class Registry:
    """A double of Docker Hub and of one registry that asks for a pull credential first."""

    def __init__(self, realm="https://auth.docker.io/token"):
        self.calls, self.realm = [], realm
        self.manifests = {("registry-1.docker.io", "library/app", "1"): INDEX, ("registry-1.docker.io", "library/app", AMD): SINGLE, ("registry-1.docker.io", "library/app", ARM): SINGLE,
                          ("registry-1.docker.io", "library/app", NOW): INDEX, ("registry-1.docker.io", "library/app", "2"): SINGLE}

    def __call__(self, url, headers):
        self.calls.append(url)
        if url.startswith(self.realm):
            return 200, {}, json.dumps({"token": SECRET}).encode()
        host, _x, path = url[len("https://"):].partition("/v2/")
        repository, _y, reference = path.partition("/manifests/")
        if headers.get("Authorization") != "Bearer " + SECRET:
            return 401, {"www-authenticate": 'Bearer realm="%s",service="registry.docker.io"' % self.realm}, b""
        body = self.manifests.get((host, repository, reference))
        return (200, {}, body) if body is not None else (404, {}, b"")


def run(image, rule, budget=20, registry=None, health=None):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    if health is None:
        health = action_health.Health(lambda endpoint: {})
        health.images = image_digests.Images(health, registry or Registry())
    health.begin(budget)
    text = "on: [push]\njobs:\n  t:\n    runs-on: x\n    container: %s\n    steps:\n      - run: echo\n" % image
    return lw.lint_text(text, "ci.yml", rules, health)


class ParsingAndFinding(unittest.TestCase):
    def test_the_reference_is_read_like_a_registry_reads_it(self):
        self.assertEqual(image_digests.parse("app:1@" + AMD), ("registry-1.docker.io", "library/app", "1", AMD))
        self.assertEqual(image_digests.parse("org/app@" + AMD), ("registry-1.docker.io", "org/app", "", AMD))
        self.assertEqual(image_digests.parse("ghcr.io/org/app:v1@" + AMD), ("ghcr.io", "org/app", "v1", AMD))
        for bad in ("app:1", "app@sha256:short", "localhost:5000/app:1@" + AMD, "other.example/app:1@" + AMD, "${{ x }}@" + AMD, "app:1 @" + AMD, "", None, "A/B:1@" + AMD):
            self.assertIsNone(image_digests.parse(bad), bad)

    def test_the_images_of_a_file_are_found_where_they_are_named(self):
        text = ("on: [push]\njobs:\n  t:\n    container: app:1@%s\n    services:\n      db:\n        image: org/db:2@%s\n    steps:\n      - uses: docker://alpine:3@%s\n"
                "      - uses: some/action@v1\n        with:\n          image: not/this:1@%s\n") % (AMD, ARM, OLD, AMD)
        self.assertEqual([(n, r) for n, r, _s in lint_images.refs(text.split("\n"))], [(4, "app:1@" + AMD), (7, "org/db:2@" + ARM), (9, "alpine:3@" + OLD)])

    def test_the_guide_names_every_rule_in_the_eight_languages(self):
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            text = (HERE / "docs" / f"CONSOLE_TOOLS{suffix}.md").read_text(encoding="utf-8")
            for rule in image_digests.RULES:
                self.assertIn(f"`lint.rules.{rule}.enabled`", text, (suffix, rule))

    def test_the_rules_are_off(self):
        for rule in image_digests.RULES:
            self.assertFalse(lw.settings(None)["rules"][rule]["enabled"], rule)


class Judging(unittest.TestCase):
    def test_a_platform_digest_is_not_the_index(self):
        found = run("app:1@" + AMD, "image_index_digest")
        self.assertEqual([(f["rule"], f["kind"], f["line"]) for f in found], [("image_index_digest", "platform", 5)])
        self.assertEqual(run("app:1@" + NOW, "image_index_digest"), [])

    def test_a_pin_that_is_behind_and_a_digest_that_is_gone(self):
        self.assertEqual([f["kind"] for f in run("app:2@" + NOW, "image_stale_digest")], ["moved"])
        self.assertEqual([f["kind"] for f in run("app:2@" + OLD, "image_stale_digest")], ["gone"])
        self.assertEqual([f["kind"] for f in run("app@" + OLD, "image_stale_digest")], ["gone"])
        self.assertEqual(run("app:1@" + AMD, "image_stale_digest"), [])      # a platform of the current index is not behind
        self.assertEqual(run("app:1@" + NOW, "image_stale_digest"), [])

    def test_without_calls_left_or_without_a_network_nothing_is_judged(self):
        self.assertEqual(run("app:1@" + AMD, "image_index_digest", budget=0), [])

        def broken(url, headers):
            raise OSError("no network")
        health = action_health.Health(lambda endpoint: {})
        health.images = image_digests.Images(health, broken)
        self.assertEqual(run("app:1@" + AMD, "image_index_digest", health=health), [])

    def test_the_cap_counts_every_request_and_answers_are_kept(self):
        registry = Registry()
        health = action_health.Health(lambda endpoint: {})
        health.images = image_digests.Images(health, registry)
        run("app:1@" + AMD, "image_index_digest", registry=registry, health=health)
        used = len(registry.calls)
        self.assertEqual(used, 3)      # the refused read, the pull credential and the read that works
        run("app:1@" + AMD, "image_index_digest", registry=registry, health=health)
        self.assertEqual(len(registry.calls), used)
        health.begin(2)
        calls = len(registry.calls)
        health.images.cache.clear()
        health.images.manifest("registry-1.docker.io", "library/app", "9")
        self.assertLessEqual(len(registry.calls) - calls, 2)

    def test_a_credential_is_only_asked_from_a_known_host_and_never_reported(self):
        registry = Registry(realm="https://evil.example/token")
        self.assertEqual(run("app:1@" + AMD, "image_index_digest", registry=registry), [])
        self.assertFalse([c for c in registry.calls if urllib.parse.urlsplit(c).hostname == "evil.example"])
        found = run("app:1@" + AMD, "image_index_digest")
        self.assertNotIn(SECRET, json.dumps(found))

    def test_a_hostile_file_does_not_hold_the_linter(self):
        text = "on: [push]\njobs:\n  t:\n    services:\n" + "".join("      s%d:\n        image: app:%d@%s\n" % (i, i, AMD) for i in range(500))
        self.assertLessEqual(len(lint_images.refs(text.split("\n"))), lint_images.MAX_REFS)


if __name__ == "__main__":
    unittest.main()
