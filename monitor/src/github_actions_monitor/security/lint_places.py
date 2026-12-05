#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Which contexts and functions GitHub offers in each key of a workflow. Every rule is optional (off until `lint.rules.<rule>.enabled`).

The tables are the syntax of GitHub on the day `TABLES_OF`: they grow. After `STALE_DAYS` the findings of these rules are only information (the table may be the one that is wrong), and a context
or a place that the tables do not know is never reported."""
import datetime
import re

from github_actions_monitor.security import lint_tree

RULES = ("context_unavailable", "unknown_function")
TABLES_OF, STALE_DAYS = datetime.date(2026, 12, 1), 365
CONTEXTS = ("github", "env", "vars", "job", "jobs", "steps", "runner", "secrets", "strategy", "matrix", "needs", "inputs")
BASE = {"github", "vars", "inputs"}
OF_JOB = BASE | {"needs", "strategy", "matrix"}
IN_STEP = OF_JOB | {"job", "runner", "env", "steps", "secrets"}
PLACES = {      # (place, key) -> contexts
    ("top", "run-name"): BASE, ("top", "concurrency"): BASE, ("top", "env"): BASE | {"secrets"},
    ("job", "if"): BASE | {"needs"}, ("job", "runs-on"): OF_JOB, ("job", "concurrency"): OF_JOB, ("job", "timeout-minutes"): OF_JOB, ("job", "continue-on-error"): OF_JOB,
    ("job", "name"): OF_JOB, ("job", "env"): OF_JOB | {"secrets"}, ("job", "strategy"): BASE | {"needs"},
    ("step", "if"): IN_STEP - {"secrets"}, ("step", "run"): IN_STEP, ("step", "env"): IN_STEP, ("step", "with"): IN_STEP, ("step", "name"): IN_STEP,
}
FUNCTIONS = ("contains", "startswith", "endswith", "format", "join", "tojson", "fromjson", "hashfiles", "success", "always", "cancelled", "failure", "case")
STATUS = ("success", "always", "cancelled", "failure")
EXPR_RE = re.compile(r"\$\{\{((?:(?!\$\{\{|\}\}).){0,2000})\}\}", re.DOTALL)      # never over another `${{`: thousands of unclosed ones took seconds
STRING_RE = re.compile(r"'(?:[^']|'')*'")
CONTEXT_RE = re.compile(r"(?<![A-Za-z0-9_.\]-])([A-Za-z_][A-Za-z0-9_-]{0,60})\s{0,4}[.\[]")
FUNCTION_RE = re.compile(r"(?<![A-Za-z0-9_.-])([A-Za-z_][A-Za-z0-9_-]{0,60})\s{0,4}\(")


def _walk(node):
    yield node
    for kid in node.kids:
        yield from _walk(kid)


def _expressions(node, key):
    """[(line, expression)] under one key; an `if:` is an expression with or without `${{ }}`."""
    for item in _walk(node):
        text = item.value
        if not text:
            continue
        found = EXPR_RE.findall(text)
        if key == "if" and not found:
            found = [text]
        for expression in found:
            yield item.line, STRING_RE.sub("''", expression)


def _check(add, on, place, node, severity):
    for kid in node.kids:
        allowed = PLACES.get((place, kid.key))
        if allowed is None:
            continue
        told = set()
        for line, expression in _expressions(kid, kid.key):
            if "context_unavailable" in on:
                for name in CONTEXT_RE.findall(expression):
                    low = name.lower()
                    if low in CONTEXTS and low not in allowed and low not in told:
                        told.add(low)
                        add("context_unavailable", line, low, severity=severity, kind=place + "." + kid.key)
            if "unknown_function" in on:
                for name in FUNCTION_RE.findall(expression):
                    low = name.lower()
                    wrong = "unknown" if low not in FUNCTIONS else "not_here" if (low in STATUS and kid.key != "if") or (low == "hashfiles" and place != "step") else ""
                    if wrong and low not in told:
                        told.add(low)
                        add("unknown_function", line, name[:60], severity=severity, kind=wrong)


def stale(today=None):
    return ((today or datetime.date.today()) - TABLES_OF).days > STALE_DAYS


def scan(lines, add, on, today=None):
    if not on:
        return
    root, sure = lint_tree.parse(lines)
    if not sure or root.get("jobs") is None:
        return
    severity = "info" if stale(today) else None
    _check(add, on, "top", root, severity)
    for _name, job in lint_tree.jobs(root):
        if job.get("uses") is not None:
            continue
        _check(add, on, "job", job, severity)
        for step in lint_tree.steps(job):
            _check(add, on, "step", step, severity)
