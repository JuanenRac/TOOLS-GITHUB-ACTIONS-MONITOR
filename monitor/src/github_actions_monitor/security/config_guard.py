#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The check of what the person writes in the settings that the safety of the linter hangs on (`lint.strict_config.enabled`, off): a regular expression that is invalid or can hold the program
for ever, and an entry of a list that would be left out in silence. Nothing is ever replaced by a default here: it is named."""
import re

MAX_PATTERN = 300
# a repeated group that already repeats inside ((a+)+, (a|a)*, (.*)*): the shapes that take exponential time on a text that does not match
NESTED_RE = re.compile(r"\((?:[^()\\]|\\.)*(?:[+*]|\{\d*,\d*\}|\|)(?:[^()\\]|\\.)*\)\s{0,2}(?:[+*]|\{\d{0,6},\d{0,6}\})")


def regex_problem(pattern):
    """"" when the pattern can be used, else "type", "too_long", "invalid" or "runaway"."""
    if not isinstance(pattern, str):
        return "type"
    if len(pattern) > MAX_PATTERN:
        return "too_long"
    try:
        re.compile(pattern)
    except (re.error, RecursionError, OverflowError):
        return "invalid"
    return "runaway" if NESTED_RE.search(pattern) else ""


def list_problems(key, given, ok):
    """[(key, entry shown, why)] of the entries of a list of the settings that `ok(entry)` refuses."""
    if given is None:
        return []
    if not isinstance(given, list):
        return [(key, str(given)[:80], "type")]
    return [(key, str(entry)[:80], "invalid") for entry in given if not (isinstance(entry, str) and ok(entry))]


def lint_problems(config, ignore_ok, owner_ok):
    """The mistakes of the settings of the linter and of the patterns of the person (`ai_alerts.transient_patterns`)."""
    config = config if isinstance(config, dict) else {}
    block = config.get("lint") if isinstance(config.get("lint"), dict) else {}
    out = list_problems("lint.ignore", block.get("ignore"), ignore_ok) + list_problems("lint.own_owners", block.get("own_owners"), owner_ok)
    alerts = config.get("ai_alerts") if isinstance(config.get("ai_alerts"), dict) else {}
    patterns = alerts.get("transient_patterns")
    for entry in patterns if isinstance(patterns, list) else ():
        why = regex_problem(entry)
        if why:
            out.append(("ai_alerts.transient_patterns", str(entry)[:80], why))
    return out
