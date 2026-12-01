# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A rule of the workflow linter about actions that talk to somebody else, or that come from a copy whose tags move on purpose. Pure text, no I/O, no YAML parser; optional (off until
`lint.rules.call_home_action.enabled`). `scan` has the same contract as `lint_attack.scan`.

The monitor does not carry a table of which actions send what to whom: that is a claim about other people's code. The table is yours, in `lint.call_home`:
  actions  globs over owner/repo (lower case) of actions you know report to a service of their author (`kind` of the finding: `listed`)
  mirrors  globs over owner/repo of copies of actions kept in step with an original by moving their tags (`kind`: `mirror`, only when the reference is not a commit)"""
import fnmatch
import re

from github_actions_monitor.security.lint_attack import USES_RE

RULES = ("call_home_action",)
MAX_GLOBS = 200
GLOB_RE = re.compile(r"^[a-z0-9._*?/-]{1,200}\Z")
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")


def lists(block):
    """`lint.call_home` as {"actions": (...), "mirrors": (...)}; a value that is not a glob over owner/repo is left out."""
    out = {}
    for key in ("actions", "mirrors"):
        given = block.get(key) if isinstance(block, dict) else None
        out[key] = tuple(x.lower() for x in (given if isinstance(given, list) else [])[:MAX_GLOBS] if isinstance(x, str) and GLOB_RE.match(x.lower()))
    return out


def scan(lines, add, on, mine=None):
    mine = mine or {}
    if not on or not (mine.get("actions") or mine.get("mirrors")):
        return
    for index, raw in enumerate(lines):
        match = USES_RE.match(raw)
        if not match:
            continue
        spec = match.group(1)
        path, _at, ref = spec.lower().partition("@")
        parts = path.split("/")
        if len(parts) < 2 or path.startswith((".", "docker:")):
            continue
        names = (parts[0] + "/" + parts[1], path)
        if any(fnmatch.fnmatchcase(name, glob) for name in names for glob in mine.get("actions", ())):
            add("call_home_action", index + 1, spec[:200], kind="listed", span=match.span(1))
        elif ref and not SHA_RE.match(ref) and any(fnmatch.fnmatchcase(name, glob) for name in names for glob in mine.get("mirrors", ())):
            add("call_home_action", index + 1, spec[:200], kind="mirror", span=match.span(1))
