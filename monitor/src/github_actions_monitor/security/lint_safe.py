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

try:
    from re import _parser as sre_parse      # Python 3.11 and later
except ImportError:      # pragma: no cover
    import sre_parse

MAX_REGEX = 200
MAX_SUBJECT = 4000
_NESTED = re.compile(r"\((?:[^()\\]|\\.)*(?:[+*]|\{\d+,\d*\})(?:[^()\\]|\\.)*\)\s*(?:[+*]|\{\d+,\d*\})")      # (a+)+  (a*b)*
_ALTERNATION = re.compile(r"\((?:[^()\\]|\\.)*\|(?:[^()\\]|\\.)*\)\s*(?:[+*]|\{\d+,\d*\})")      # (a|a)*
_BACKREF = re.compile(r"\\[1-9]|\(\?P=")
_REPEAT = re.compile(r"(?<!\\)(?:[+*]|\{\d+,\d*\})")
MAX_REPEATS = 5


UNBOUNDED = 1000      # a repeat this wide (or without a maximum) counts as unlimited
MAX_WAYS = 4000      # how many ways repeats that can take the same text may split it: one unlimited repeat and two optional ones
_SAMPLE = [chr(n) for n in range(256)] + ["\u0394", "\u0416", "\u4e2d", "\u0663", "\u2003", "\u2028"]
_CATEGORIES = {"DIGIT": str.isdigit, "SPACE": str.isspace, "WORD": lambda c: c.isalnum() or c == "_", "LINEBREAK": lambda c: c == "\n"}


def _class_has(items, char):
    negate, hit = False, False
    for op, value in items:
        name = str(op)
        if name == "NEGATE":
            negate = True
        elif name == "LITERAL":
            hit = hit or ord(char) == value
        elif name == "RANGE":
            hit = hit or value[0] <= ord(char) <= value[1]
        elif name == "CATEGORY":
            word = str(value).replace("CATEGORY_", "").replace("UNI_", "").replace("LOC_", "")
            test = _CATEGORIES.get(word.replace("NOT_", ""))
            hit = hit or test is None or bool(test(char)) != word.startswith("NOT_")
    return hit != negate


def _chars(op, value):
    """The characters of the sample that one atom can take (more than it takes is safe, less is not)."""
    name = str(op)
    if name == "LITERAL":
        found = {chr(value)}
    elif name == "NOT_LITERAL":
        found = {c for c in _SAMPLE if ord(c) != value}
    elif name == "IN":
        found = {c for c in _SAMPLE if _class_has(value, c)} | {chr(v) for o, v in value if str(o) == "LITERAL" and str(value[0][0]) != "NEGATE"}
    else:
        found = set(_SAMPLE)
    return frozenset(found | {c.swapcase() for c in found if len(c.swapcase()) == 1})      # (?i) is possible


def _all_chars(items):
    out = set()
    for op, value in items:
        name = str(op)
        if name in ("LITERAL", "NOT_LITERAL", "IN", "ANY"):
            out |= _chars(op, value)
        elif name in ("MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT"):
            out |= _all_chars(value[2])
        elif name == "SUBPATTERN":
            out |= _all_chars(value[3])
        elif name == "BRANCH":
            for branch in value[1]:
                out |= _all_chars(branch)
        elif name == "ATOMIC_GROUP":
            out |= _all_chars(value)
    return frozenset(out)


class _Overlap(Exception):
    pass


def _walk(items, still_open):
    """`still_open` = [(characters, ways)] of the variable repeats whose end is not yet fixed by a character they cannot take."""
    for op, value in items:
        name = str(op)
        if name in ("LITERAL", "NOT_LITERAL", "IN", "ANY"):
            taken = _chars(op, value)
            still_open = [item for item in still_open if item[0] & taken]
        elif name in ("MAX_REPEAT", "MIN_REPEAT"):
            low, high, body = value
            taken = _all_chars(body)
            if low == high:
                if high > 1 and any(str(o) in ("MAX_REPEAT", "MIN_REPEAT") and v[0] != v[1] for o, v in _flat(body)):
                    raise _Overlap()
                for _turn in range(min(high, 2)):
                    still_open = _walk(body, still_open)
                continue
            ways = UNBOUNDED if high - low >= UNBOUNDED else high - low + 1
            total = ways
            for chars, other in still_open:
                if chars & taken:
                    total *= other
            if total > MAX_WAYS:
                raise _Overlap()
            if low:      # the repeat must take something: what cannot take any of it ends here
                still_open = [item for item in still_open if item[0] & taken]
            still_open = still_open + [(taken, ways)]
        elif name == "SUBPATTERN":
            still_open = _walk(value[3], still_open)
        elif name == "BRANCH":
            ends = []
            for branch in value[1]:
                ends += [item for item in _walk(branch, list(still_open)) if item not in ends]
            still_open = ends
    return still_open


def _flat(items):
    for op, value in items:
        yield op, value
        name = str(op)
        if name == "SUBPATTERN":
            yield from _flat(value[3])
        elif name == "BRANCH":
            for branch in value[1]:
                yield from _flat(branch)
        elif name in ("MAX_REPEAT", "MIN_REPEAT"):
            yield from _flat(value[2])


def regex_problem(pattern):
    """"" when the expression can be used; otherwise the reason: empty, too_long, nested_repeat, repeated_alternation, back_reference, too_many_repeats, overlapping_repeat or invalid."""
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
        _walk(sre_parse.parse(pattern), [])
    except _Overlap:
        return "overlapping_repeat"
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
