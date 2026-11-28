# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A plugin only reads the watched account and repositories."""
import json
import unittest

import _testenv  # noqa: F401

from github_actions_monitor.plugins import plugin_manifest


def manifest(*paths):
    return json.dumps({"name": "demo", "version": "1.0.0", "api_compat": plugin_manifest.API_VERSION, "author": "a", "description": "d", "trust": "third_party", "entry": "plugin.py",
                       "permissions": ["gh.get"], "get_paths": list(paths), "refresh_seconds": 3600})


class Paths(unittest.TestCase):
    def test_the_owner_and_the_repository_are_never_free(self):
        for path in ("repos/{name}/{name}/contents/{name}", "repos/other-org/private/contents/{name}", "repos/{owner}/{name}", "users/someone", "orgs/{name}"):
            with self.assertRaises(plugin_manifest.ManifestError):
                plugin_manifest.parse(manifest(path))

    def test_an_encoded_segment_is_refused(self):
        found = plugin_manifest.parse(manifest("repos/{owner}/{repo}/issues/{name}"))
        self.assertTrue(plugin_manifest.path_allowed(found, "repos/me/app/issues/7", "me", ["app"]))
        for path in ("repos/me/app/issues/%2e%2e", "repos/me/app/issues/1%2F..%2Fpulls"):
            self.assertFalse(plugin_manifest.path_allowed(found, path, "me", ["app"]))


if __name__ == "__main__":
    unittest.main()
