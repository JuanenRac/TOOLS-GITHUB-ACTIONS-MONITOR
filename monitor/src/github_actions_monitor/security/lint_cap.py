#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The limit of findings of ONE file. A hostile file can hold tens of thousands of them and each one costs time, so only the first of each rule and of each severity are kept. What goes over the
limit was NOT judged: the file is named in `cut` and the run is `unknown` (never `clear`). The caller marks it BEFORE any baseline or exemption is applied, so what those hide can never leave a
new finding unseen behind a clean answer. The severities have separate limits: many findings of one level never push out a more serious one."""
MAX_PER_RULE, MAX_PER_SEVERITY = 500, 1000


class Cap:
    def __init__(self):
        self.rules, self.levels, self.full = {}, {}, False

    def room(self, rule, severity):
        """True when one more finding of `rule` and `severity` fits; otherwise the file is marked as cut."""
        if self.rules.get(rule, 0) >= MAX_PER_RULE or self.levels.get(severity, 0) >= MAX_PER_SEVERITY:
            self.full = True
            return False
        self.rules[rule] = self.rules.get(rule, 0) + 1
        self.levels[severity] = self.levels.get(severity, 0) + 1
        return True


def mark(cut, name):
    if cut is not None and name not in cut:
        cut.append(name)


def trim(findings, cut=None):
    """`findings` (of one or several files) within the limit of each file; the files that lost findings are added to `cut`."""
    caps, out = {}, []
    for item in findings:
        cap = caps.setdefault(item["file"], Cap())
        if cap.room(item["rule"], item["severity"]):
            out.append(item)
    for name, cap in caps.items():
        if cap.full:
            mark(cut, name)
    return out
