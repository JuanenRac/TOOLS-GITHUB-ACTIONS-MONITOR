#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Rules written by the person: a pattern, a severity and a message, in `custom` of the policy file (`config/lint_policy.json`), used when the rule `custom` is switched on. The pattern is a plain
expression checked by `lint_safe` and run over one line; no text of a rule is ever interpreted by an AI or run as code. At most MAX_RULES rules."""
import re

from github_actions_monitor.security import lint_registry, lint_safe

MAX_RULES = 20
ID_RE = re.compile(r"^[a-z0-9_-]{1,40}\Z")
KEYS = ("id", "pattern", "severity", "message")


def problems(items, where="custom"):
    if not isinstance(items, list) or len(items) > MAX_RULES:
        return [f"{where}: not a list of at most {MAX_RULES}"]
    errors, seen = [], set()
    for index, item in enumerate(items):
        at = f"{where}[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{at}: not an object")
            continue
        errors += [f"{at}: unknown key {str(k)[:40]!r}" for k in item if k not in KEYS and not str(k).startswith("_")]
        if not (isinstance(item.get("id"), str) and ID_RE.match(item["id"])) or item["id"] in seen:
            errors.append(f"{at}.id: missing, not a short name or repeated")
        seen.add(item.get("id"))
        why = lint_safe.regex_problem(item.get("pattern"))
        if why:
            errors.append(f"{at}.pattern: {why}")
        if item.get("severity") not in lint_registry.SEVERITIES:
            errors.append(f"{at}.severity: not info, warn or bad")
        if not (isinstance(item.get("message"), str) and 0 < len(item["message"].strip()) <= 200):
            errors.append(f"{at}.message: say what is wrong (up to 200 characters)")
    return errors


def scan(lines, add, items):
    """Every line that a custom pattern matches, once per rule and line."""
    for number, line in enumerate(lines, 1):
        text = line.split("#", 1)[0] if "#" in line and not re.search(r"['\"].*#.*['\"]", line) else line
        for item in items:
            hit = lint_safe.search(item["pattern"], text)
            if hit:
                add("custom", number, item["id"], severity=item["severity"], span=hit.span(), message=item["message"])
