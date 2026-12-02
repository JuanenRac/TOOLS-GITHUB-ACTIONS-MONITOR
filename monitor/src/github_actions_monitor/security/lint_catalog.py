#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What the linter can say about itself and how to start with it: the list of rules, a list of repositories from a file and a first policy file with what was discovered."""
import json
import re

from github_actions_monitor.security import lint_registry

MAX_REPOS = 50
_NAME = re.compile(r"^[A-Za-z0-9._-]{1,100}/[A-Za-z0-9._-]{1,100}\Z")


def listing(translate):
    return [lint_registry.metadata(rule, translate) for rule in lint_registry.RULES]


def repos_of(path):
    """The OWNER/REPO names of a file (one a line, `#` comments), at most MAX_REPOS; raises ValueError with the first thing wrong."""
    try:
        with open(path, encoding="utf-8-sig") as handle:
            lines = handle.read(65536).splitlines()
    except (OSError, UnicodeError) as error:
        raise ValueError(type(error).__name__) from error
    names = [line.split("#", 1)[0].strip() for line in lines]
    names = list(dict.fromkeys(name for name in names if name))
    bad = [name for name in names if not _NAME.match(name)]
    if bad or len(names) > MAX_REPOS:
        raise ValueError(bad[0][:80] if bad else f"> {MAX_REPOS}")
    return names


def first_policy(findings):
    """A starting policy: nothing is exempted; the rules that already find something keep their default severity and are listed with how many findings each has."""
    counts = {}
    for f in findings:
        counts[f["rule"]] = counts.get(f["rule"], 0) + 1
    return json.dumps({"version": 1, "_found": dict(sorted(counts.items())), "rules": {rule: {"enabled": True} for rule in sorted(counts)}, "overrides": [], "ignore": []}, indent=1) + "\n"
