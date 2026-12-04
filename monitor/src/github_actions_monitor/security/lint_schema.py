#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The shape of a workflow as GitHub accepts it: keys it does not know, a matrix it cannot expand and filters it cannot match. Every rule is optional (off until `lint.rules.<rule>.enabled`).
Where the shape of the file cannot be read with certainty (`lint_tree.parse` says so) these rules say nothing."""
import re

from github_actions_monitor.security import lint_tree

RULES = ("unknown_key", "invalid_matrix", "invalid_glob")
TOP = ("name", "run-name", "on", "permissions", "env", "defaults", "concurrency", "jobs")
JOB = ("name", "permissions", "needs", "if", "runs-on", "environment", "concurrency", "outputs", "env", "defaults", "steps", "timeout-minutes", "strategy", "continue-on-error", "container",
       "services", "uses", "with", "secrets", "snapshot")
STEP = ("id", "if", "name", "uses", "run", "working-directory", "shell", "with", "env", "continue-on-error", "timeout-minutes")
STRATEGY = ("matrix", "fail-fast", "max-parallel")
FILTERS = ("branches", "branches-ignore", "tags", "tags-ignore", "paths", "paths-ignore")


def _unknown(add, node, allowed, where):
    for kid in node.kids:
        if kid.key is not None and kid.key != "<<" and kid.key not in allowed and "${{" not in kid.key:
            add("unknown_key", kid.line, kid.key[:100], kind=where)


def _keys(root, add):
    _unknown(add, root, TOP, "workflow")
    for _name, job in lint_tree.jobs(root):
        _unknown(add, job, JOB, "job")
        strategy = job.get("strategy")
        if strategy:
            _unknown(add, strategy, STRATEGY, "strategy")
        for step in lint_tree.steps(job):
            _unknown(add, step, STEP, "step")
            if step.kids and step.get("uses") and step.get("run"):
                add("unknown_key", step.get("run").line, "run", kind="run_and_uses")


def _matrix(root, add):
    for _name, job in lint_tree.jobs(root):
        strategy = job.get("strategy")
        matrix = strategy.get("matrix") if strategy else None
        if matrix is None or "${{" in matrix.raw:
            continue
        names = set()
        for kid in matrix.kids:
            if kid.key is None or "${{" in kid.raw:
                continue
            if kid.key in ("include", "exclude"):
                if not kid.kids and not kid.value.startswith("["):
                    add("invalid_matrix", kid.line, kid.key, kind="not_a_list")
                continue
            names.add(kid.key)
            if kid.value.replace(" ", "") == "[]":
                add("invalid_matrix", kid.line, kid.key[:100], kind="empty")
            elif not kid.kids and not kid.value.startswith(("[", "{", "*")) and not kid.block:
                add("invalid_matrix", kid.line, kid.key[:100], kind="not_a_list")
        if not matrix.kids and not matrix.value:
            add("invalid_matrix", matrix.line, "matrix", kind="empty")
        exclude, include = matrix.get("exclude"), matrix.get("include")
        if exclude and names and include is None and not any("${{" in kid.raw for kid in matrix.kids):
            for item in exclude.kids:
                for kid in item.kids:
                    if kid.key not in names:
                        add("invalid_matrix", kid.line, str(kid.key)[:100], kind="unknown_exclude")


def glob_problem(pattern):
    """"" when GitHub can match the filter pattern, else why not."""
    text = pattern[1:] if pattern.startswith("!") else pattern
    if not text:
        return "empty"
    if text.startswith("./") or "/./" in text or text.startswith("../") or "/../" in text:
        return "relative"
    if "***" in text:
        return "stars"
    depth, escaped = 0, False
    for char in text:
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
        if depth < 0 or depth > 1:
            return "brackets"
    return "brackets" if depth or escaped else ""


def _globs(root, add):
    for event, node in lint_tree.events(root).items():
        if node is None:
            continue
        for name in FILTERS:
            block = node.get(name)
            if block is None or "${{" in block.raw:
                continue
            if name.endswith("-ignore") and node.get(name[:-7]) is not None:
                add("invalid_glob", block.line, name, kind="both")
            values = block.items()
            lines = [kid.line for kid in block.kids] or [block.line] * len(values)
            for line, value in zip(lines, values):
                value = value.strip().strip("'\"")
                problem = glob_problem(value)
                if problem:
                    add("invalid_glob", line, value[:100], kind=problem)
            if values and all(str(v).strip().strip("'\"").startswith("!") for v in values):
                add("invalid_glob", block.line, name, kind="only_negations")


def scan(lines, add, on):
    if not on:
        return
    root, sure = lint_tree.parse(lines)
    if not sure or root.get("jobs") is None:
        return
    for rule, check in (("unknown_key", _keys), ("invalid_matrix", _matrix), ("invalid_glob", _globs)):
        if rule in on:
            check(root, add)
