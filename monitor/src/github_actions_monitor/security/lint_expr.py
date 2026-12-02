#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A static evaluator of GitHub expressions with three values: a known value, or `UNKNOWN`. It never runs anything and never guesses: whatever it cannot know stays unknown.

Used by `lint.evaluate.enabled` (off) to drop findings that cannot happen: an injection in a step that never runs, or one whose `matrix.*` values are all written in the file."""
import itertools
import re

from github_actions_monitor.security import lint_tree

MAX_TEXT, MAX_TOKENS, MAX_DEPTH, MAX_COMBINATIONS = 2000, 400, 24, 64


class _Unknown:
    def __repr__(self):
        return "UNKNOWN"


UNKNOWN = _Unknown()
TOKEN_RE = re.compile(r"\s*(?:('(?:[^']|'')*')|(0x[0-9a-fA-F]{1,16}|-?\d{1,18}(?:\.\d{1,9})?)|(&&|\|\||==|!=|<=|>=|[!<>().,\[\]*])|([A-Za-z_][A-Za-z0-9_-]{0,99}))")
STATUS = ("success", "failure", "always", "cancelled")


class _Bad(Exception):
    pass


def _tokens(text):
    out, at = [], 0
    text = text.rstrip()
    while at < len(text):
        match = TOKEN_RE.match(text, at)
        if not match or len(out) >= MAX_TOKENS:
            raise _Bad()
        string, number, operator, name = match.groups()
        if string is not None:
            out.append(("value", string[1:-1].replace("''", "'")))
        elif number is not None:
            out.append(("value", float(int(number, 16)) if number.startswith("0x") else float(number)))
        else:
            out.append(("op", operator) if operator else ("name", name))
        at = match.end()
    return out


def truth(value):
    if value is UNKNOWN:
        return UNKNOWN
    return value not in (None, False, 0, 0.0, "")


def _equal(a, b):
    if a is UNKNOWN or b is UNKNOWN:
        return UNKNOWN
    if isinstance(a, str) and isinstance(b, str):
        return a.lower() == b.lower()
    if type(a) is type(b):
        return a == b
    try:
        return float(a or 0) == float(b or 0)
    except (TypeError, ValueError):
        return False


class _Parser:
    def __init__(self, tokens, context):
        self.tokens, self.at, self.context, self.depth = tokens, 0, context, 0

    def peek(self):
        return self.tokens[self.at] if self.at < len(self.tokens) else (None, None)

    def take(self, operator):
        if self.peek() == ("op", operator):
            self.at += 1
            return True
        return False

    def need(self, operator):
        if not self.take(operator):
            raise _Bad()

    def either(self):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise _Bad()
        value = self.both()
        while self.take("||"):
            other = self.both()
            if truth(value) is True:
                continue
            if truth(value) is False:
                value = other
            else:
                value = other if truth(other) is True else UNKNOWN
        self.depth -= 1
        return value

    def both(self):
        value = self.compare()
        while self.take("&&"):
            other = self.compare()
            if truth(value) is False:
                continue
            if truth(value) is True:
                value = other
            else:
                value = other if truth(other) is False else UNKNOWN
        return value

    def compare(self):
        value = self.unary()
        while self.peek()[1] in ("==", "!=", "<", ">", "<=", ">=") and self.peek()[0] == "op":
            operator = self.peek()[1]
            self.at += 1
            other = self.unary()
            if operator in ("==", "!="):
                same = _equal(value, other)
                value = same if same is UNKNOWN or operator == "==" else not same
            else:
                value = UNKNOWN
        return value

    def unary(self):
        if self.take("!"):
            value = truth(self.unary())
            return value if value is UNKNOWN else not value
        return self.primary()

    def primary(self):
        kind, text = self.peek()
        self.at += 1
        if kind == "value":
            return text
        if (kind, text) == ("op", "("):
            value = self.either()
            self.need(")")
            return value
        if kind != "name":
            raise _Bad()
        if text in ("true", "false", "null"):
            return {"true": True, "false": False, "null": None}[text]
        if self.take("("):
            return self.call(text.lower())
        path = [text.lower()]
        while True:
            if self.take("."):
                kind, part = self.peek()
                self.at += 1
                if kind != "name" and (kind, part) != ("op", "*"):
                    raise _Bad()
                path.append(str(part).lower())
            elif self.take("["):
                part = self.either()
                self.need("]")
                path.append(str(part).lower())
            else:
                return self.context.get(".".join(path), UNKNOWN)

    def call(self, name):
        values = []
        if not self.take(")"):
            while True:
                values.append(self.either())
                if not self.take(","):
                    break
            self.need(")")
        if name == "always":
            return True
        if name in STATUS:
            return self.context.get(name + "()", UNKNOWN)
        if any(value is UNKNOWN for value in values):
            return UNKNOWN
        if name in ("contains", "startswith", "endswith") and len(values) == 2:
            a, b = str(values[0] or "").lower(), str(values[1] or "").lower()
            return b in a if name == "contains" else a.startswith(b) if name == "startswith" else a.endswith(b)
        return UNKNOWN


def evaluate(text, context=None):
    """The value of one expression (with or without `${{ }}`), or UNKNOWN. `context` = {"github.event_name": "push", "success()": True...} in lower case."""
    text = str(text).strip()
    if text.startswith("${{") and text.endswith("}}"):
        text = text[3:-2]
    if not text.strip() or len(text) > MAX_TEXT or "${{" in text:
        return UNKNOWN
    try:
        parser = _Parser(_tokens(text), context or {})
        value = parser.either()
        return value if parser.at == len(parser.tokens) else UNKNOWN
    except _Bad:
        return UNKNOWN


def condition(node, context=None):
    """True, False or UNKNOWN for the `if:` of a job or step node (True when it has none)."""
    found = node.get("if") if node is not None else None
    if found is None:
        return True
    return truth(evaluate(found.value if not found.block else " ".join(found.value.split("\n")), context))


def matrix_values(job):
    """{axis: [texts]} of the axes of the matrix whose values are all written in the file; an axis that an `include` or an expression can change is left out."""
    strategy = job.get("strategy")
    matrix = strategy.get("matrix") if strategy else None
    if matrix is None or "${{" in matrix.raw or matrix.get("include") is not None:
        return {}
    out = {}
    for kid in matrix.kids:
        if kid.key in (None, "include", "exclude") or "${{" in kid.raw or any("${{" in item.value or item.kids for item in kid.kids):
            continue
        values = kid.items()
        if values and len(values) <= MAX_COMBINATIONS:
            out[kid.key.lower()] = values
    return out


MATRIX_RE = re.compile(r"\$\{\{\s{0,8}matrix\.([A-Za-z0-9_-]{1,100})\s{0,8}\}\}")


def dead_lines(root):
    """The line numbers of the jobs and steps whose `if:` is false whatever happens."""
    out = set()
    for _name, job in lint_tree.jobs(root):
        for node in [job] + lint_tree.steps(job):
            if condition(node) is False:
                out.update(range(node.line, _last(node) + 1))
    return out


def _last(node):
    line = node.line + (node.value.count("\n") + 1 if node.block else 0)
    for kid in node.kids:
        line = max(line, _last(kid))
    return line


def fixed_matrix_lines(root, lines):
    """The lines whose only expressions are `matrix.*` values that the file writes out (so no outsider can choose them)."""
    out = set()
    for _name, job in lint_tree.jobs(root):
        axes = matrix_values(job)
        for number in range(job.line, min(_last(job), len(lines)) + 1):
            text = lines[number - 1]
            names = MATRIX_RE.findall(text)
            if names and text.count("${{") == len(names) and all(name.lower() in axes for name in names):
                if not any(char in value for name in names for value in axes[name.lower()] for char in "`$;|&\n"):
                    out.add(number)
    return out


def expansions(job):
    """Every combination of the written matrix axes, at most MAX_COMBINATIONS."""
    axes = matrix_values(job)
    keys = sorted(axes)
    return [dict(zip(keys, combo)) for combo in itertools.islice(itertools.product(*(axes[key] for key in keys)), MAX_COMBINATIONS)] if keys else []


def prune(findings, lines):
    """The findings without the ones that cannot happen: injection rules on a dead step or on matrix values written in the file. Only when the shape of the file can be read."""
    root, sure = lint_tree.parse(lines)
    if not sure:
        return findings
    dead, fixed = dead_lines(root), fixed_matrix_lines(root, lines)
    return [f for f in findings if not (f["category"] == "injection" and f["rule"] != "hidden_unicode" and (f["line"] in dead or f["line"] in fixed))]
