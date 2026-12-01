#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that need more than one file of a repository. Pure functions over texts; `read(name) -> text | None` gives the other files (never the network).
Every one is optional (off until `lint.rules.<rule>.enabled`)."""
import re

from github_actions_monitor.security import lint_attack, lint_model

RULES = ("no_actions_updates",)
DEPENDABOT = (".github/dependabot.yml", ".github/dependabot.yaml")
RENOVATE = ("renovate.json", "renovate.json5", ".github/renovate.json", ".github/renovate.json5", ".renovaterc", ".renovaterc.json")
ECOSYSTEM_RE = re.compile(r"^\s*(?:-\s*)?package-ecosystem\s*:\s*['\"]?github-actions['\"]?\s*(?:#.*)?\Z", re.MULTILINE)


def _on(rules, name):
    return bool((rules or {}).get(name, {}).get("enabled", False))


def _finding(rules, rule, file, line, detail="", text="", kind=""):
    return lint_model.finding(file, line, rule, rules[rule].get("severity", "info"), detail, kind, text=text)


def _uses_actions(texts):
    for text in texts.values():
        for line in str(text).split("\n")[:20000]:
            match = lint_attack.USES_RE.match(line[:4000])
            if match and "@" in match.group(1) and not match.group(1).startswith(("./", "docker:")):
                return True
    return False


def actions_updates(texts, read, rules):
    if not _uses_actions(texts):
        return []
    for name in DEPENDABOT:
        text = read(name)
        if text is not None:
            if ECOSYSTEM_RE.search(text.replace("\r\n", "\n")):
                return []
            return [_finding(rules, "no_actions_updates", name, 1)]
    if any(read(name) is not None for name in RENOVATE):
        return []
    return [_finding(rules, "no_actions_updates", DEPENDABOT[0], 1)]


def scan(texts, read, rules):
    """The findings of the repository rules that are switched on. `texts` = {workflow file name: text}."""
    out = []
    if _on(rules, "no_actions_updates"):
        out += actions_updates(texts, read, rules)
    return lint_model.seal(out)
