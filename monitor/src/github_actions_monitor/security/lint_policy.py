#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The policy of the workflow linter as a file of the MONITOR's configuration folder (`config/lint_policy.json`, read when `lint.policy.enabled` is on; off by default). It is never read from an analysed
repository: whoever can write a workflow must not be able to exempt it.

  {"version": 1,
   "rules": {"unpinned_uses": {"severity": "bad"}, "no_timeout": {"enabled": true}},
   "overrides": [{"repos": "demo-*", "rules": {"unpinned_uses": {"severity": "info"}}}],
   "ignore": [{"repos": "*", "files": "release*.yml", "rules": ["permissions"], "reason": "signed by hand"}]}

Keys that start with "_" are comments. `repos` and `files` are globs (`*`, `?`); a file matches by its path or its name. Every exemption needs a `reason`. Overrides apply in order, the last one wins.
A file with ANY mistake is not applied at all and its mistakes are reported: a policy half read could silence what it did not mean to."""
import fnmatch
import json
import re

from github_actions_monitor.security import lint_custom, lint_exempt, lint_groups, lint_registry, lint_safe, lint_select
from github_actions_monitor.util import paths

FILE_NAME = "lint_policy.json"
MAX_BYTES, MAX_OVERRIDES, MAX_IGNORE, MAX_ERRORS = 65536, 100, 200, 10
GLOB_RE = re.compile(r"^[A-Za-z0-9._*?/-]{1,200}\Z")


def enabled(config):
    block = (config or {}).get("lint")
    block = block.get("policy") if isinstance(block, dict) else None
    return isinstance(block, dict) and block.get("enabled") is True


def _keys(value, allowed, where, errors):
    if not isinstance(value, dict):
        errors.append(f"{where}: not an object")
        return False
    errors += [f"{where}: unknown key {str(k)[:40]!r}" for k in value if k not in allowed and not str(k).startswith("_")]
    return True


def _check_rules(rules, where, errors):
    if not isinstance(rules, dict):
        errors.append(f"{where}: not an object")
        return
    for name, item in rules.items():
        if str(name).startswith("_"):
            continue
        if name not in lint_registry.RULES:
            errors.append(f"{where}: unknown rule {str(name)[:40]!r}")
        elif _keys(item, ("enabled", "severity"), f"{where}.{name}", errors):
            if "enabled" in item and not isinstance(item["enabled"], bool):
                errors.append(f"{where}.{name}.enabled: not true or false")
            if "severity" in item and item["severity"] not in lint_registry.SEVERITIES:
                errors.append(f"{where}.{name}.severity: not info, warn or bad")
            if "severity" in item and lint_registry.RULES[name]["fixed_severity"]:
                errors.append(f"{where}.{name}.severity: this rule only informs")


def problems(data):
    """The mistakes of a policy (empty = valid)."""
    errors = []
    if not _keys(data, ("version", "rules", "overrides", "ignore", "sensitivity", "min_confidence", "never_suppress", "exempt_topics", "disabled_groups", "custom"), "policy", errors):
        return errors
    if data.get("version") != 1:
        errors.append("version: must be 1")
    for key, allowed in (("sensitivity", lint_select.SENSITIVITIES), ("min_confidence", lint_registry.CONFIDENCES)):
        if key in data and data[key] not in allowed:
            errors.append(f"{key}: not one of {', '.join(allowed)}")
    _check_rules(data.get("rules", {}), "rules", errors)
    lint_safe.safety_list(data.get("never_suppress", []), lint_exempt.rule_name, "never_suppress", errors)
    lint_safe.safety_list(data.get("exempt_topics", []), lint_exempt.topic_name, "exempt_topics", errors)
    if "custom" in data:
        errors += lint_custom.problems(data["custom"])
    lint_safe.safety_list(data.get("disabled_groups", []), lambda g: g in lint_groups.GROUPS, "disabled_groups", errors)
    for block, limit in (("overrides", MAX_OVERRIDES), ("ignore", MAX_IGNORE)):
        items = data.get(block, [])
        if not isinstance(items, list) or len(items) > limit:
            errors.append(f"{block}: not a list of at most {limit}")
            continue
        for index, item in enumerate(items):
            where = f"{block}[{index}]"
            if not _keys(item, ("repos", "rules") if block == "overrides" else ("repos", "files", "rules", "reason", "line", "message"), where, errors):
                continue
            for key in ("repos",) if block == "overrides" else ("repos", "files"):
                if not (isinstance(item.get(key), str) and GLOB_RE.match(item[key])):
                    errors.append(f"{where}.{key}: missing or not a glob")
            if block == "overrides":
                _check_rules(item.get("rules"), f"{where}.rules", errors)
                continue
            if "line" in item and not (type(item["line"]) is int and item["line"] > 0):
                errors.append(f"{where}.line: not a line number")
            if "message" in item and lint_safe.regex_problem(item["message"]):
                errors.append(f"{where}.message: {lint_safe.regex_problem(item['message'])}")
            names = item.get("rules")
            if not (isinstance(names, list) and names and all(n == "*" or n in lint_registry.RULES for n in names)):
                errors.append(f"{where}.rules: a list of rule names, or \"*\"")
            if not (isinstance(item.get("reason"), str) and item["reason"].strip()):
                errors.append(f"{where}.reason: say why")
    return errors


def load(folder=None):
    """`{"state": "ok"|"missing"|"bad", "errors": [...], "data": {...}}`; `data` is empty unless the state is "ok"."""
    path = (folder or paths.folder("config")) / FILE_NAME
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return {"state": "missing", "errors": [], "data": {}}
    except OSError as error:
        return {"state": "bad", "errors": [type(error).__name__], "data": {}}
    if len(raw) > MAX_BYTES:
        return {"state": "bad", "errors": [f"larger than {MAX_BYTES} bytes"], "data": {}}
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        return {"state": "bad", "errors": ["not valid JSON"], "data": {}}
    errors = problems(data)
    return {"state": "bad" if errors else "ok", "errors": errors[:MAX_ERRORS], "data": {} if errors else data}


def _merge(rules, changes):
    for name, item in changes.items():
        if name in lint_registry.RULES:
            rules[name] = {**rules.get(name, {}), **{k: v for k, v in item.items() if k in ("enabled", "severity")}}


def apply(rules, data):
    """Puts a valid policy into the rules handed to the linter, in place: its `rules` at once, its overrides and exemptions to be read for each repository."""
    _merge(rules, data.get("rules", {}))
    rules["_never"] = tuple(data.get("never_suppress", []))
    rules["_custom"] = [{k: item[k] for k in lint_custom.KEYS} for item in data.get("custom", [])]
    for group in data.get("disabled_groups", []):
        for name in lint_groups.rules_of(group):
            if name in rules and name not in rules["_never"]:
                rules[name]["enabled"] = False
    rules["_topics"] = tuple(data.get("exempt_topics", []))
    choice = {key: data[key] for key in ("sensitivity", "min_confidence") if key in data}
    if choice:
        rules["_show"] = choice
    rules["_overrides"] = [(item["repos"], item["rules"]) for item in data.get("overrides", [])]
    rules["_ignore"] = [(item["repos"], item["files"], tuple(item["rules"]), item.get("line"), item.get("message")) for item in data.get("ignore", [])]


def rules_for(rules, repo):
    """The rules of one repository: the general ones with the overrides whose glob matches its name."""
    if not rules or not rules.get("_overrides"):
        return rules
    out = dict(rules)
    for pattern, changes in rules["_overrides"]:
        if fnmatch.fnmatchcase(repo, pattern):
            _merge(out, changes)
    return out


def exempted(rules, repo, finding):
    """True when an exemption of the policy covers the finding of `repo`."""
    names = (finding["file"], finding["file"].rsplit("/", 1)[-1])
    if finding["rule"] in (rules or {}).get("_never", ()):
        return False
    text = f"{finding.get('detail', '')} {finding.get('observed', '')}"
    return any(fnmatch.fnmatchcase(repo, repos) and (finding["rule"] in which or "*" in which) and any(fnmatch.fnmatchcase(name, files) for name in names)
               and line in (None, finding.get("line")) and (message is None or lint_safe.search(message, text) is not None)
               for repos, files, which, line, message in (rules or {}).get("_ignore", ()))
