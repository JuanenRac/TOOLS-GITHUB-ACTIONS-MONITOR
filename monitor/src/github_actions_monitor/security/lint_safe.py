#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What keeps the configurable parts of the linter from turning against their owner:

  - a regular expression written by the person is checked before it is used (length, no nested or overlapping repeats that could hang the linter on one line);
  - a safety list with ANY bad entry is refused whole and the mistake is said: it is never replaced in silence by an empty or a default one;
  - a path given by the person stays inside the folder it belongs to."""
import os
import re
from pathlib import Path

MAX_REGEX = 200
MAX_SUBJECT = 4000
_NESTED = re.compile(r"\((?:[^()\\]|\\.)*(?:[+*]|\{\d+,\d*\})(?:[^()\\]|\\.)*\)\s*(?:[+*]|\{\d+,\d*\})")      # (a+)+  (a*b)*
_ALTERNATION = re.compile(r"\((?:[^()\\]|\\.)*\|(?:[^()\\]|\\.)*\)\s*(?:[+*]|\{\d+,\d*\})")      # (a|a)*
_BACKREF = re.compile(r"\\[1-9]|\(\?P=")
_REPEAT = re.compile(r"(?<!\\)(?:[+*]|\{\d+,\d*\})")
MAX_REPEATS = 5


def regex_problem(pattern):
    """"" when the expression can be used; otherwise the reason: empty, too_long, nested_repeat, repeated_alternation, back_reference, too_many_repeats or invalid."""
    if not isinstance(pattern, str) or not pattern:
        return "empty"
    if len(pattern) > MAX_REGEX:
        return "too_long"
    if _NESTED.search(pattern):
        return "nested_repeat"
    if _ALTERNATION.search(pattern):
        return "repeated_alternation"
    if _BACKREF.search(pattern):
        return "back_reference"
    if len(_REPEAT.findall(pattern)) > MAX_REPEATS:
        return "too_many_repeats"
    try:
        re.compile(pattern)
    except (re.error, RecursionError, OverflowError):
        return "invalid"
    return ""


def search(pattern, text):
    """A match of an accepted expression in the first MAX_SUBJECT characters; None for an expression that is not accepted."""
    return None if regex_problem(pattern) else re.search(pattern, str(text)[:MAX_SUBJECT])


def safety_list(items, accept, where, errors):
    """The entries of a list that protects something. `accept(entry)` says if one is good. Any mistake is added to `errors` and gives None (never a shorter or an empty list)."""
    if not isinstance(items, list):
        errors.append(f"{where}: not a list")
        return None
    bad = [index for index, item in enumerate(items) if not accept(item)]
    errors += [f"{where}[{index}]: not accepted" for index in bad]
    return None if bad else list(items)


def inside(base, path):
    """The resolved path when it stays inside `base` (links followed), else None."""
    try:
        root = os.path.realpath(base)
        target = os.path.realpath(os.path.join(root, str(path)))
        return Path(target) if os.path.commonpath([root, target]) == root else None
    except (OSError, ValueError):
        return None
