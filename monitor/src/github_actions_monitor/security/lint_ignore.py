#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Ignoring by position and filtering by path or by the words of a finding. Everything here is asked for on purpose; with nothing asked every finding stays.

  FILE:RULE[:LINE[:COLUMN]]   FILE is a glob on the path or the name of the workflow file, RULE a rule or `*`
  paths                       globs of files to leave out
  messages                    expressions (checked by `lint_safe`) over the title, the detail and what was observed"""
import fnmatch
import re

from github_actions_monitor.security import lint_registry, lint_safe

SPEC_RE = re.compile(r"^([A-Za-z0-9._*?/-]{1,200}):([a-z_]{1,40}|\*)(?::([1-9][0-9]{0,5}))?(?::([1-9][0-9]{0,5}))?\Z")


def parse(spec):
    """(file glob, rule, line or None, column or None); None for a spec that is not valid."""
    match = SPEC_RE.match(str(spec))
    if not match or (match.group(2) != "*" and match.group(2) not in lint_registry.RULES):
        return None
    return match.group(1), match.group(2), int(match.group(3)) if match.group(3) else None, int(match.group(4)) if match.group(4) else None


def _file(finding, glob):
    return any(fnmatch.fnmatchcase(name, glob) for name in (finding["file"], finding["file"].rsplit("/", 1)[-1]))


def at(finding, spec):
    glob, rule, line, column = spec
    return _file(finding, glob) and rule in ("*", finding["rule"]) and line in (None, finding["line"]) and column in (None, finding.get("col"))


def keep(findings, specs=(), paths=(), messages=(), title=None, never=()):
    """The findings left after the filters. A rule in `never` is never taken out."""
    def out(f):
        text = " ".join((title(f["rule"]) if title else f["rule"], str(f.get("detail", "")), str(f.get("observed", ""))))
        return any(at(f, spec) for spec in specs) or any(_file(f, glob) for glob in paths) or any(lint_safe.search(pattern, text) for pattern in messages)

    return [f for f in findings if f["rule"] in never or not out(f)]
