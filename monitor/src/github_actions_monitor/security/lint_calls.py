#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Calls between files of one repository: a reusable workflow against the job that calls it, the inputs and secrets a workflow reads without declaring them, and the `with:` of the
repository's own actions against their action.yml. Pure functions over texts; nothing is fetched here."""
import re

from github_actions_monitor.security import lint_tree

CALL_PREFIX = "./.github/workflows/"
DECLARED_ONLY = ("inputs", "secrets")
SECRET_RE = re.compile(r"(?<![A-Za-z0-9_.-])secrets\.([A-Za-z_][A-Za-z0-9_-]{0,99})")
INPUT_RE = re.compile(r"(?<![A-Za-z0-9_.-])inputs\.([A-Za-z_][A-Za-z0-9_-]{0,99})")
EXPR_RE = re.compile(r"\$\{\{((?:(?!\$\{\{|\}\}).){0,2000})\}\}")      # never over another `${{`: thousands of unclosed ones took seconds


def tree(text):
    root, sure = lint_tree.parse(str(text)[:1048576].replace("\r\n", "\n").split("\n")[:20000])
    return root if sure else None


def _declared(node, key):
    """{lower name: (name, required without default)} of `inputs:` or `secrets:` of a trigger or an action."""
    block = node.get(key) if node is not None else None
    out = {}
    for kid in block.kids if block else ():
        required, default = kid.get("required"), kid.get("default")
        out[kid.key.lower()] = (kid.key, required is not None and required.value == "true" and default is None)
    return out


def _compare(given_node, declared, line, what):
    """[(line, name, class)]: the names given that are not declared and the required ones that are missing."""
    given = {kid.key.lower(): kid for kid in given_node.kids if kid.key} if given_node is not None else {}
    out = [(kid.line, kid.key, "unknown_" + what) for name, kid in given.items() if name not in declared]
    return out + [(line, name, "missing_" + what) for low, (name, required) in declared.items() if required and low not in given]


def reusable_problems(texts):
    """[(file name, line, detail, class)] of the calls of `./.github/workflows/x.yml` that do not match the workflow they call."""
    out = []
    trees = {name: tree(text) for name, text in texts.items()}
    for name in sorted(trees):
        for _job, node in lint_tree.jobs(trees[name]) if trees[name] else ():
            uses = node.get("uses")
            if uses is None or not uses.value.startswith(CALL_PREFIX):
                continue
            called = uses.value[len(CALL_PREFIX):].split("@", 1)[0]
            if called not in trees:
                out.append((name, uses.line, called, "no_file"))
                continue
            if trees[called] is None:
                continue
            events = lint_tree.events(trees[called])
            if "workflow_call" not in events:
                out.append((name, uses.line, called, "not_reusable"))
                continue
            trigger = events["workflow_call"]
            out += [(name, line, what, kind) for line, what, kind in _compare(node.get("with"), _declared(trigger, "inputs"), uses.line, "input")]
            secrets = node.get("secrets")
            if secrets is None or secrets.value != "inherit":
                out += [(name, line, what, kind) for line, what, kind in _compare(secrets, _declared(trigger, "secrets"), uses.line, "secret")]
    return out


def _walk(node):
    yield node
    for kid in node.kids:
        yield from _walk(kid)


def undeclared(text):
    """[(line, name, class)] of `inputs.X` that no trigger declares and, in a workflow that is only called and declares its secrets, of `secrets.X` that is not one of them."""
    root = tree(text)
    if root is None or root.get("jobs") is None:
        return []
    events = lint_tree.events(root)
    inputs = set()
    for event in ("workflow_call", "workflow_dispatch"):
        inputs |= set(_declared(events.get(event), "inputs"))
    call = events.get("workflow_call")
    secrets = _declared(call, "secrets") if set(events) == {"workflow_call"} and call is not None and call.get("secrets") is not None else None
    out, told = [], set()
    for node in _walk(root):
        found = EXPR_RE.findall(node.value) or ([node.value] if node.key == "if" else [])
        for expression in found:
            for name in INPUT_RE.findall(expression):
                if name.lower() not in inputs and ("i", name.lower()) not in told:
                    told.add(("i", name.lower()))
                    out.append((node.line, name, "input"))
            for name in SECRET_RE.findall(expression) if secrets is not None else ():
                if name.lower() not in secrets and name.upper() != "GITHUB_TOKEN" and ("s", name.lower()) not in told:
                    told.add(("s", name.lower()))
                    out.append((node.line, name, "secret"))
    return out


def action_inputs(action_text):
    """The declared inputs of an action.yml, or None when it cannot be read."""
    root = tree(action_text)
    return None if root is None or root.get("runs") is None else _declared(root, "inputs")


def with_problems(text, inputs_of):
    """[(line, name, class)] of the `with:` of the steps against the inputs of the action. `inputs_of(spec)` = `_declared` of that action, or None when it is not known (then nothing is said)."""
    root = tree(text)
    out = []
    for _job, job in lint_tree.jobs(root) if root else ():
        for step in lint_tree.steps(job):
            uses, given = step.get("uses"), step.get("with")
            declared = inputs_of(uses.value) if uses is not None else None
            if declared is None or (given is not None and given.value):
                continue
            problems = _compare(given, declared, uses.line, "input")
            free = {"args", "entrypoint"}      # GitHub accepts these for a container action without declaring them
            out += [p for p in problems if p[1].lower() not in free and p[2] == "unknown_input"]
    return out
