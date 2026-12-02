#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Other shapes of the result. A template only replaces known `{field}` names with plain text (no format language, so it can reach nothing); the GitHub annotations are escaped as GitHub asks;
the JSON Schema describes the policy file for an editor (the linter itself checks with `lint_policy.problems`)."""
import json
import re

from github_actions_monitor.security import lint_groups, lint_registry, lint_select

FIELDS = ("repo", "file", "line", "col", "end_line", "end_col", "rule", "category", "severity", "confidence", "detail", "kind", "observed", "expected", "fingerprint")
MAX_TEMPLATE = 500
_FIELD = re.compile(r"\{(" + "|".join(FIELDS) + r")\}")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
LEVELS = {"bad": "error", "warn": "warning", "info": "notice"}


def template(text, finding):
    """One line for one finding. What a file says never adds a line or a control character; an unknown name stays as written."""
    return _FIELD.sub(lambda m: _CONTROL.sub(" ", str(finding.get(m.group(1), ""))), str(text)[:MAX_TEMPLATE])


def _data(value):
    return str(value).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _prop(value):
    return _data(value).replace(":", "%3A").replace(",", "%2C")


RULE_NAMES = {name: name for name in lint_registry.RULES}      # the only names that can reach an annotation: a finding's own text never does
QUIET = frozenset(name for name in lint_registry.RULES if "secret" in name or "unicode" in name)      # the rules whose detail names what was found: no detail


def safe_rule(finding):
    """The name of the rule of a finding, taken from the table of known rules ("" when it is not one)."""
    return RULE_NAMES.get(finding.get("rule"), "")


def github(finding, title):
    """A workflow command that GitHub shows as an annotation on the line. Only the known rule name, the numbers and, for the rules that allow it, the detail are written."""
    rule = safe_rule(finding)
    detail = finding.get("detail") if rule not in QUIET else ""
    message = title + (f" ({detail})" if detail not in ("", "missing", None) else "")
    return (f"::{LEVELS[finding['severity']]} file={_prop(finding['file'])},line={int(finding['line'])},endLine={int(finding['end_line'])},col={int(finding['col'])},title={_prop(rule)}::{_data(message)}")


def policy_schema():
    rule = {"type": "object", "properties": {"enabled": {"type": "boolean"}, "severity": {"enum": list(lint_registry.SEVERITIES)}}, "additionalProperties": False}
    rules = {"type": "object", "properties": {name: rule for name in lint_registry.RULES}, "additionalProperties": False}
    glob = {"type": "string", "pattern": "^[A-Za-z0-9._*?/-]{1,200}$"}
    names = {"type": "array", "items": {"enum": list(lint_registry.RULES)}}
    properties = {
        "version": {"const": 1}, "rules": rules,
        "overrides": {"type": "array", "maxItems": 100, "items": {"type": "object", "required": ["repos", "rules"], "properties": {"repos": glob, "rules": rules}}},
        "ignore": {"type": "array", "maxItems": 200, "items": {"type": "object", "required": ["repos", "files", "rules", "reason"], "properties": {
            "repos": glob, "files": glob, "rules": {"type": "array", "minItems": 1, "items": {"enum": ["*", *lint_registry.RULES]}}, "reason": {"type": "string", "minLength": 1},
            "line": {"type": "integer", "minimum": 1}, "message": {"type": "string", "maxLength": 200}}}},
        "sensitivity": {"enum": list(lint_select.SENSITIVITIES)}, "min_confidence": {"enum": list(lint_registry.CONFIDENCES)},
        "never_suppress": names, "exempt_topics": {"type": "array", "items": {"type": "string", "pattern": "^[a-z0-9-]{1,50}$"}},
        "disabled_groups": {"type": "array", "items": {"enum": list(lint_groups.GROUPS)}},
    }
    return json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema", "title": "lint_policy.json", "type": "object", "required": ["version"], "properties": properties,
                       "patternProperties": {"^_": True}, "additionalProperties": False}, indent=1)
