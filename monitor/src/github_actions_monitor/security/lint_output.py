#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Other shapes of the result. A template only replaces known `{field}` names with plain text (no format language, so it can reach nothing); the GitHub annotations are escaped as GitHub asks;
the JSON Schema describes the policy file for an editor (the linter itself checks with `lint_policy.problems`).

What a workflow file says reaches the output in the detail, the kind and the file name of a finding. Each format keeps it harmless in its own way: the text and the template show control, invisible and
direction-changing characters as `\\uXXXX` (`plain`), JSON writes them as escapes (`dump_json`), and the annotation of GitHub never carries it (see `github`). The link to the page that explains a rule
(`link`) comes from the table of rules, never from the file: it is the way for a person to check the claim of the linter by themselves."""
import json
import re
import unicodedata

from github_actions_monitor.security import lint_groups, lint_registry, lint_select

FIELDS = ("repo", "file", "line", "col", "end_line", "end_col", "rule", "category", "severity", "confidence", "detail", "kind", "observed", "expected", "fingerprint", "link")
MAX_TEMPLATE = 500
MAX_SHOWN = 300
_HIDDEN = ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp")      # control, format (invisible, direction), surrogate, private, unassigned, line and paragraph separators
_FIELD = re.compile(r"\{(" + "|".join(FIELDS) + r")\}")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_SECRET_KINDS = {"known_pattern": "known_pattern", "high_entropy": "high_entropy", "unknown_value": "unknown_value", "filler": "filler"}      # the fixed kinds, so no text of the file reaches the line
LEVELS = {"bad": "error", "warn": "warning", "info": "notice"}


def plain(value, limit=MAX_SHOWN):
    """Text of a file made safe to print: a control character (the escape of a terminal included), a line break, an invisible character or one that changes the direction of the text shows as \\uXXXX; a tab is a
    space; it is cut at `limit` characters."""
    out = []
    for char in str(value)[:limit + 1]:
        if char == "\t":
            out.append(" ")
        elif unicodedata.category(char) in _HIDDEN:
            out.append("\\u%04x" % ord(char) if ord(char) <= 0xFFFF else "\\U%08x" % ord(char))
        else:
            out.append(char)
    text = "".join(out)
    return text[:limit] + ("..." if len(text) > limit else "")


def link(finding):
    """The page that explains the rule of a finding (from the table of rules; https only; "" when the rule is not known): where a person checks by themselves what the linter says."""
    rule = lint_registry.RULES.get(finding.get("rule")) if isinstance(finding, dict) else None
    url = str(rule["reference"]) if rule else ""
    return url if url.startswith("https://") else ""


def dump_json(findings):
    """The findings as JSON text with the characters that hide or reorder text written as escapes, so that what is printed is the same on every terminal and no file can paint over the screen."""
    out = []
    for char in json.dumps(findings, ensure_ascii=False, indent=1):
        if ord(char) < 0x80 or unicodedata.category(char) not in _HIDDEN:
            out.append(char)
        elif ord(char) > 0xFFFF:      # a JSON escape holds 16 bits: the character is written as the pair of surrogates
            high, low = divmod(ord(char) - 0x10000, 0x400)
            out.append("\\u%04x\\u%04x" % (0xD800 + high, 0xDC00 + low))
        else:
            out.append("\\u%04x" % ord(char))
    return "".join(out)


def text_line(finding, title):
    """The line of the text format: file, line, severity, the title of the rule and, when there is one, what was found."""
    if finding.get("rule") == "secrets_in_clear":      # what looks like a secret is never written, not even its name: the line says where it is and how sure the linter is
        kind = _SECRET_KINDS.get(finding.get("kind"), "")
        extra = f" ({kind})" if kind else ""
    else:
        detail, kind = plain(finding.get("detail", "")), plain(finding.get("kind", ""))
        extra = f" ({detail}{', ' + kind if kind else ''})" if finding.get("detail") and finding["detail"] != "missing" else ""
    return f"{plain(finding['file'])}:{int(finding['line'])}: [{plain(finding['severity'], 10)}] {title}{extra}"


def template(text, finding):
    """One line for one finding. What a file says never adds a line or a control character; an unknown name stays as written; `{link}` is the page of the rule."""
    return _FIELD.sub(lambda m: link(finding) if m.group(1) == "link" else plain(_CONTROL.sub(" ", str(finding.get(m.group(1), "")))), str(text)[:MAX_TEMPLATE])


def _data(value):
    return str(value).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _prop(value):
    return _data(value).replace(":", "%3A").replace(",", "%2C")


RULE_NAMES = {name: name for name in lint_registry.RULES}      # the only names that can reach an annotation: a finding's own text never does


def safe_rule(finding):
    """The name of the rule of a finding, taken from the table of known rules ("" when it is not one)."""
    return RULE_NAMES.get(finding.get("rule"), "")


def github(finding, title):
    """A workflow command that GitHub shows as an annotation on the line. Only the known rule name, the file, the numbers, the title of the rule and the page of the rule are written: what the file says (the
    detail of the finding) never is."""
    rule = safe_rule(finding)
    page = link(finding) if rule else ""
    return (f"::{LEVELS[finding['severity']]} file={_prop(plain(finding['file']))},line={int(finding['line'])},endLine={int(finding['end_line'])},col={int(finding['col'])},title={_prop(rule)}"
            f"::{_data(title + (' ' + page if page else ''))}")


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
