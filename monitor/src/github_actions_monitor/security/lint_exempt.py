#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What keeps an exemption safe: rules that nothing can silence (`never_suppress` of the policy), a preview of what a new exemption would hide, and exemption of a repository by one of its topics."""
import fnmatch

from github_actions_monitor.security import lint_registry


def rule_name(item):
    return isinstance(item, str) and item in lint_registry.RULES


def topic_name(item):
    return isinstance(item, str) and 0 < len(item) <= 50 and all(c.islower() or c.isdigit() or c == "-" for c in item)


def preview(findings, pattern, repo="", never=()):
    """(hidden, kept) if the exemption `repository:file:rule` were added; a rule that cannot be suppressed is never among the hidden ones."""
    hidden, kept = [], []
    for f in findings:
        names = {f["file"], f["file"].rsplit("/", 1)[-1]}
        match = any(fnmatch.fnmatchcase(f"{f.get('repo', repo)}:{name}:{f['rule']}", pattern) for name in names)
        (hidden if match and f["rule"] not in never else kept).append(f)
    return hidden, kept


def exempt_topic(topics, exempt):
    """The first topic of the repository that exempts it, or ""."""
    return next((t for t in sorted(topics or ()) if t in set(exempt or ())), "")
