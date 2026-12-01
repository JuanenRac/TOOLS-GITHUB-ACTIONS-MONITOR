#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that need more than one file of a repository. Pure functions over texts; `read(name) -> text | None` gives the other files (never the network).
Every one is optional (off until `lint.rules.<rule>.enabled`)."""
import re

from github_actions_monitor.security import lint_attack, lint_calls, lint_model, lint_tree, lint_uses

RULES = ("no_actions_updates", "action_metadata", "reusable_call", "undeclared_reference", "unknown_with")
RUNTIMES = ("node20", "node24", "composite", "docker")
MAX_ACTIONS = 20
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


def local_actions(texts):
    """The folders of the actions of the repository itself: the root one and the ones the workflows use with `./`."""
    folders = [""]
    for name in sorted(texts):
        for line in str(texts[name]).split("\n")[:20000]:
            match = lint_attack.USES_RE.match(line[:4000].rstrip())
            if not match or not match.group(1).startswith("./"):
                continue
            folder = match.group(1)[2:].split("@", 1)[0].strip("/")
            if folder and not folder.endswith((".yml", ".yaml")) and ".." not in folder.split("/") and folder not in folders:
                folders.append(folder)
    return folders[:MAX_ACTIONS]


def action_texts(texts, read):
    """[(path, text)] of the action.yml files of the repository that can be read."""
    out = []
    for folder in local_actions(texts):
        for name in ("action.yml", "action.yaml"):
            path = (folder + "/" if folder else "") + name
            text = read(path)
            if text is not None:
                out.append((path, text[:262144].replace("\r\n", "\n")))
                break
    return out


def action_problems(text):
    """[(line, what, class)] of one action.yml; nothing when its shape cannot be read."""
    root, sure = lint_tree.parse(text.split("\n"))
    if not sure:
        return []
    out = [(1, key, "missing") for key in ("name", "description", "runs") if root.get(key) is None]
    runs = root.get("runs")
    if runs is None:
        return out
    using = runs.get("using")
    if using is None:
        return out + [(runs.line, "runs.using", "missing")]
    if using.value not in RUNTIMES and "${{" not in using.value:
        out.append((using.line, using.value[:60], "retired" if using.value in ("node12", "node16") else "unknown"))
    if using.value == "composite":
        for step in lint_tree.steps(runs):
            if step.get("run") is not None and step.get("shell") is None:
                out.append((step.get("run").line, "shell", "no_shell"))
    return out


def _inputs_of(read, remote):
    """The inputs of an action from its `uses:` text: a local one from the repository, another one only through `remote(spec) -> text` (the command line, when asked)."""
    def inputs(spec):
        if spec.startswith("./"):
            folder = spec[2:].split("@", 1)[0].strip("/")
            if ".." in folder.split("/") or folder.endswith((".yml", ".yaml")):
                return None
            text = next((t for t in (read((folder + "/" if folder else "") + n) for n in ("action.yml", "action.yaml")) if t is not None), None)
        else:
            text = remote(spec) if remote is not None and "@" in spec and not spec.startswith("docker:") else None
        return None if text is None else lint_calls.action_inputs(text)
    return inputs


def composite_findings(texts, read, lint):
    """The findings of the composite actions that the workflows use, with the engine `lint(text, name)`."""
    out = []
    for path, text in action_texts(texts, read):
        if lint_uses.classify(text) == "action" and "composite" in text:
            out += lint(text, path)
    return out


def scan(texts, read, rules, remote=None):
    """The findings of the repository rules that are switched on. `texts` = {workflow file name: text}."""
    out = []
    if _on(rules, "no_actions_updates"):
        out += actions_updates(texts, read, rules)
    if _on(rules, "action_metadata"):
        for path, text in action_texts(texts, read):
            out += [_finding(rules, "action_metadata", path, line, what, kind=kind) for line, what, kind in action_problems(text)]
    if _on(rules, "reusable_call"):
        out += [_finding(rules, "reusable_call", ".github/workflows/" + name, line, what, kind=kind) for name, line, what, kind in lint_calls.reusable_problems(texts)]
    if _on(rules, "undeclared_reference"):
        for name in sorted(texts):
            out += [_finding(rules, "undeclared_reference", ".github/workflows/" + name, line, what, kind=kind) for line, what, kind in lint_calls.undeclared(texts[name])]
    if _on(rules, "unknown_with"):
        inputs = _inputs_of(read, remote)
        for name in sorted(texts):
            out += [_finding(rules, "unknown_with", ".github/workflows/" + name, line, what, kind=kind) for line, what, kind in lint_calls.with_problems(texts[name], inputs)]
    return lint_model.seal(out)
