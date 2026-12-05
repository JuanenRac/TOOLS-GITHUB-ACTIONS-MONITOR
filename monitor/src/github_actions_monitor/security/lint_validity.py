#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter about a file that cannot do what it says (a job or a step that is not there, a schedule GitHub will not follow) and about which action it names.
Pure text, no I/O, no YAML parser; every rule is optional (off until `lint.rules.<rule>.enabled`). `scan` has the same contract as `lint_attack.scan`. Where the text cannot be read with certainty
(a quoted job name, a merge key, a job written in one line) the rule says nothing."""
import json
import re

from github_actions_monitor.security.lint_attack import USES_RE, code, jobs, triggers
from github_actions_monitor.security.lint_flow import steps_of

RULES = ("unknown_needs", "unknown_step_ref", "duplicate_step_id", "invalid_cron", "outdated_action", "typosquat_action")

NAME = r"[A-Za-z_][A-Za-z0-9_-]{0,99}"
JOB_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:(?:\s+(.*))?\Z")
NEEDS_REF_RE = re.compile(r"(?<![A-Za-z0-9_.-])needs\.(" + NAME + r")\.(?:outputs|result)\b")
STEPS_REF_RE = re.compile(r"(?<![A-Za-z0-9_.-])steps\.(" + NAME + r")\.(?:outputs|outcome|conclusion)\b")
ID_RE = re.compile(r"^id\s*:\s*['\"]?(" + NAME + r")['\"]?\s*\Z")
CRON_RE = re.compile(r"^\s*-\s*cron\s*:\s*(?:'([^']{0,200})'|\"([^\"]{0,200})\"|([^'\"#\s][^#]{0,200}))")
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
DAYS = ("sun", "mon", "tue", "wed", "thu", "fri", "sat")
FIELDS = ((0, 59, ()), (0, 23, ()), (1, 31, ()), (1, 12, MONTHS), (0, 7, DAYS))
SHORTEST_MINUTES = 5      # GitHub does not run a schedule more often than this
# the first major version of each action that still runs on a supported Node
OLDEST_MAJOR = {"actions/checkout": 4, "actions/setup-node": 4, "actions/setup-python": 5, "actions/setup-java": 4, "actions/setup-go": 5, "actions/setup-dotnet": 4, "actions/cache": 4,
                "actions/upload-artifact": 4, "actions/download-artifact": 4, "actions/github-script": 7}
POPULAR = tuple(OLDEST_MAJOR) + ("docker/login-action", "docker/build-push-action", "docker/setup-buildx-action", "docker/setup-qemu-action", "docker/metadata-action", "github/codeql-action",
                                 "softprops/action-gh-release", "peter-evans/create-pull-request", "dorny/paths-filter", "codecov/codecov-action", "dtolnay/rust-toolchain", "swatinem/rust-cache",
                                 "gradle/actions", "ruby/setup-ruby", "pnpm/action-setup", "google-github-actions/auth", "aws-actions/configure-aws-credentials", "hashicorp/setup-terraform")
VERSION_RE = re.compile(r"^v?(\d{1,4})(?:\.\d{1,6}){0,3}\Z")
NOTE_RE = re.compile(r"#\s*(?:tag\s*=\s*)?v(\d{1,4})(?:\.\d{1,6}){0,3}(?![\w.-])")
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")


def _indent(line):
    return len(line) - len(line.lstrip())


def _meaningful(line):
    stripped = line.strip()
    return bool(stripped) and not stripped.startswith("#")


def _known_jobs(lines, blocks):
    """The names of every job in lower case, or None when some job cannot be read (then no job can be called unknown)."""
    if not blocks or any(line.lstrip().startswith("<<:") for line in lines):
        return None
    level = _indent(lines[blocks[0][0]])
    at = next(i for i, line in enumerate(lines) if re.match(r"jobs\s*:\s*(?:#.*)?\Z", line))
    names = {name.lower() for _start, _end, name in blocks}
    for index in range(at + 1, blocks[-1][1]):
        line = lines[index]
        if _meaningful(line) and _indent(line) <= level:
            match = JOB_KEY_RE.match(line.strip())
            if _indent(line) < level or not match or code(match.group(2) or "").strip():
                return None
    return names


def _needs(lines, start, end):
    """[(index, name)] of the `needs:` of the job."""
    level = next((_indent(lines[i]) for i in range(start + 1, end) if _meaningful(lines[i])), None)
    for index in range(start + 1, end):
        line = lines[index]
        if not _meaningful(line) or _indent(line) != level:
            continue
        match = re.match(r"needs\s*:(.*)\Z", line.strip())
        if not match:
            continue
        value = code(match.group(1)).strip()
        if value.startswith("[") and not value.endswith("]"):
            return []
        if value:
            return [(index, name) for name in (part.strip().strip("'\"") for part in value.strip("[]").split(",")) if re.fullmatch(NAME, name)]
        found = []
        for follow in range(index + 1, end):
            if not _meaningful(lines[follow]):
                continue
            item = re.match(r"-\s+['\"]?(" + NAME + r")['\"]?\s*\Z", code(lines[follow]).strip())
            if not item or _indent(lines[follow]) < level:
                break
            found.append((follow, item.group(1)))
        return found
    return []


def _expressions(line):
    """True when the line can hold an expression that GitHub reads (not just words in a script)."""
    return "${{" in line or line.lstrip().startswith(("if:", "- if:"))


def _job_needs(lines, add, known, start, end, name):
    needed = _needs(lines, start, end)
    if known is not None:
        told = set()      # each name once per job: one endless list must not give thousands of findings
        for index, other in needed:
            if other.lower() in told:
                continue
            told.add(other.lower())
            if other.lower() not in known or other.lower() == name.lower():
                add("unknown_needs", index + 1, other, kind="itself" if other.lower() == name.lower() else "missing")
    direct = {other.lower() for _index, other in needed}
    has_needs = any(re.match(r"\s+needs\s*:", lines[i]) for i in range(start + 1, end))
    if has_needs and not direct:      # `needs` is there but could not be read
        return
    read = set(direct)
    for index in range(start + 1, end):
        line = code(lines[index])
        if _expressions(line):
            for match in NEEDS_REF_RE.finditer(line):
                if match.group(1).lower() not in read:
                    read.add(match.group(1).lower())
                    add("unknown_needs", index + 1, match.group(1), kind="reference", span=match.span())


def _step_ids(lines, first, after):
    """[(index, id)] of the step: only its own `id:` key, never one inside `with:` or `env:`."""
    head = re.match(r"( *)(- +)", lines[first])
    column = len(head.group(0)) if head else None
    found = []
    for index in range(first, after):
        line = lines[index]
        if not _meaningful(line):
            continue
        if column is None:      # the dash alone on its line: the keys start on the next one
            if index == first:
                continue
            column = _indent(line)
        if index == first or _indent(line) == column:
            match = ID_RE.match(code(line[column:]).strip())
            if match:
                found.append((index, match.group(1)))
    return found


def _job_steps(lines, add, start, end, merged):
    steps = steps_of(lines, start, end)
    if not steps:
        return
    seen, unsure = set(), False
    for first, after in steps:
        for index, name in _step_ids(lines, first, after):
            if name.lower() in seen:
                add("duplicate_step_id", index + 1, name)
            seen.add(name.lower())
        unsure = unsure or any("{" in lines[i].split("#", 1)[0] and lines[i].lstrip().startswith("- {") for i in range(first, after))
        unsure = unsure or any(re.match(r"\s*(?:- +)?id\s*:.*\$\{\{", lines[i]) for i in range(first, after))
    if unsure or merged:
        return
    for index in range(start + 1, end):
        line = code(lines[index])
        if _expressions(line):
            for match in STEPS_REF_RE.finditer(line):
                if match.group(1).lower() not in seen:
                    seen.add(match.group(1).lower())
                    add("unknown_step_ref", index + 1, match.group(1), span=match.span())


def _number(text, low, high, words):
    if text.lower() in words:
        return words.index(text.lower()) + low
    if text.isdigit() and len(text) <= 4 and low <= int(text) <= high:
        return int(text)
    return None


def _field(text, low, high, words):
    """The values of one field of a schedule, or None when it is not valid."""
    out = set()
    for part in text.split(","):
        base, slash, step = part.partition("/")
        if slash and not (step.isdigit() and len(step) <= 4 and int(step) > 0):
            return None
        if base == "*":
            first, last = low, high
        else:
            one, dash, two = base.partition("-")
            first = _number(one, low, high, words)
            last = _number(two, low, high, words) if dash else (high if slash else first)
            if first is None or last is None or last < first:
                return None
        out.update(range(first, last + 1, int(step) if slash else 1))
    return out


def cron_problem(text):
    """"" when GitHub can follow the schedule, "invalid" when it cannot be read, "too_often" when it asks for less than five minutes between two runs of the same hour."""
    parts = str(text).split()
    if len(parts) != len(FIELDS):
        return "invalid"
    values = [_field(part, *limits) for part, limits in zip(parts, FIELDS)]
    if any(value is None for value in values):
        return "invalid"
    minutes = sorted(values[0])
    if any(second - first < SHORTEST_MINUTES for first, second in zip(minutes, minutes[1:])):
        return "too_often"
    return ""


def _schedules(lines, add):
    inside = False
    for index, line in enumerate(lines):
        if not _meaningful(line):
            continue
        if re.match(r"\s+schedule\s*:\s*(?:#.*)?\Z", line):
            inside, level = True, _indent(line)
            continue
        if inside:
            if _indent(line) < level or (_indent(line) == level and not line.lstrip().startswith("-")):
                inside = False
                continue
            match = CRON_RE.match(line)
            if match:
                text = next(group for group in match.groups() if group is not None).strip()
                problem = "" if "${{" in text else cron_problem(text)
                if problem:
                    add("invalid_cron", index + 1, text[:100], kind=problem)


def one_edit(first, second):
    """True when one change (a letter added, removed, replaced or two swapped) turns one name into the other."""
    if first == second or abs(len(first) - len(second)) > 1:
        return False
    at = next((i for i, (a, b) in enumerate(zip(first, second)) if a != b), min(len(first), len(second)))
    if len(first) == len(second):
        return first[at + 1:] == second[at + 1:] or (first[at:at + 2] == second[at:at + 2][::-1] and first[at + 2:] == second[at + 2:])
    short, long = sorted((first, second), key=len)
    return short[at:] == long[at + 1:]


def user_table(path):
    """{owner/name: oldest supported major} of the person's `config/lint_actions.json`, or {} when it is missing or has any mistake."""
    try:
        with open(path, "rb") as handle:
            data = json.loads(handle.read(65537).decode("utf-8-sig"))
        table = data["oldest_major"] if data.get("version") == 1 else None
        if not isinstance(table, dict) or len(table) > 500:
            return {}
        out = {}
        for name, major in table.items():
            if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", name) or not isinstance(major, int) or isinstance(major, bool) or not 0 <= major <= 9999:
                return {}
            out[name.lower()] = major
        return out
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return {}


def _actions(lines, add, table=None):
    for index, raw in enumerate(lines):
        match = USES_RE.match(raw)
        if not match:
            continue
        spec = match.group(1)
        path, _at, ref = spec.partition("@")
        parts = path.lower().split("/")
        if len(parts) < 2 or path.startswith((".", "docker:")):
            continue
        action = parts[0] + "/" + parts[1]
        mine = (table or {}).get(action)
        if action not in POPULAR:
            # the owner one letter away (the usual trap), the name one letter away under the real owner (a run that fails today, and a name anybody could take elsewhere) or both
            for known in POPULAR:
                owner, name = known.split("/")
                near_owner, near_name = parts[0] != owner and one_edit(parts[0], owner), parts[1] != name and len(name) >= 6 and one_edit(parts[1], name)
                kind = known if near_owner and parts[1] == name else ("name:" + known if near_name and parts[0] == owner else ("both:" + known if near_owner and near_name else ""))
                if kind:
                    add("typosquat_action", index + 1, spec[:200], kind=kind, span=match.span(1))
                    break
        oldest = OLDEST_MAJOR.get(action) if mine is None else mine
        if oldest is None:
            continue
        version = VERSION_RE.match(ref) or (NOTE_RE.search(raw) if SHA_RE.match(ref) else None)
        if version and int(version.group(1)) < oldest:
            add("outdated_action", index + 1, spec[:200], kind="v%d" % oldest, span=match.span(1))


def scan(lines, add, on, table=None):
    if not on:
        return
    blocks = jobs(lines)
    known = _known_jobs(lines, blocks)
    merged = any(line.lstrip().startswith("<<:") for line in lines)      # once for the file, not once per job
    for start, end, name in blocks:
        _job_needs(lines, add, known, start, end, name)
        _job_steps(lines, add, start, end, merged)
    if "schedule" in triggers(lines):
        _schedules(lines, add)
    _actions(lines, add, table)
