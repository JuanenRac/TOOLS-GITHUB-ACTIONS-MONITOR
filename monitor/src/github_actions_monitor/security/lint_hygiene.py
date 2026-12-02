#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter about the hygiene of a file: a green that can lie and how a release workflow keeps house. Pure text, no I/O, no YAML parser; every rule is optional (off until `lint.rules.<rule>.enabled`). `scan` has
the same contract as `lint_attack.scan`; `lists` are the lists of the configuration some rules read. Each pass over the file is linear."""
import fnmatch
import re

from github_actions_monitor.security.lint_attack import PUBLISH_ACTIONS, PUBLISH_RE, USES_RE, code, commands, jobs, parents, step_of

RULES = ("false_green", "artifact_retention", "image_registry", "bot_automerge", "moving_tag", "tag_pin", "compromised_action")

# tags of these actions were moved to code that steals secrets; the sources are public advisories. The person adds their own in `lint.compromised_actions`
COMPROMISED = {"tj-actions/changed-files": "GHSA-mrrh-fwg8-r2c3", "reviewdog/action-setup": "GHSA-qmg3-hpqr-gqvc"}

MOVING_TAGS = ("latest", "main", "master", "stable", "edge", "nightly", "develop", "dev", "head", "trunk", "beta", "canary", "release", "lts", "v*-latest")
# GitHub refuses to be pinned by a commit here: the generator of SLSA reads the tag it was called with
NEEDS_TAG = ("slsa-framework/slsa-github-generator",)
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")

BOT_RE = re.compile(r"dependabot|renovate|dependabot/fetch-metadata")
MERGE_RE = re.compile(r"(?:^|[\s;&(])gh\s+pr\s+merge(?=\s|\Z)([^;&|]{0,300})")
MERGE_ACTIONS = ("pascalgn/automerge-action", "peter-evans/enable-pull-request-automerge", "fastify/github-action-merge-dependabot", "ahmadnassri/action-dependabot-auto-merge")
LIMIT_RE = re.compile(r"update-type|version-update:semver-|dependency-type|dependency-names")

ALLOWED_REGISTRIES = ("docker.io", "index.docker.io", "registry-1.docker.io", "ghcr.io")
PUSH_RE = re.compile(r"(?:^|[\s;&(])docker\s+(?:push|login)\s+(?:-{1,2}[A-Za-z-]{1,30}(?:[= ](?!-)[^\s;&|]{1,100})?\s+){0,6}([^\s;&|\"']{1,200}|[\"'][^\"']{1,200}[\"'])")
REGISTRY_KEY_RE = re.compile(r"^\s*(?:- )?(registry|tags|images?)\s*:\s*(.*)\Z")
HOST_RE = re.compile(r"^[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){1,8}(?::\d{1,5})?\Z")

EXIT_ZERO_RE = re.compile(r"(\|\|\s*(?:exit\s+0|:|/bin/true)|;\s*(?:true|exit\s+0))\s*[\"']?\s*\Z")
TOOL_FLAG_RE = re.compile(r"(?<=\s)(--exit-zero|--passWithNoTests|--pass-with-no-tests|--exit-code[= ]0)(?=[\s\"';&|)]|\Z)")
SOFT_INPUT_RE = re.compile(r"^\s*(fail[_-]ci[_-]if[_-]error|fail[_-]on[_-]error|fail[_-]on[_-]failure)\s*:\s*['\"]?false['\"]?\s*\Z|^\s*(soft[_-]fail)\s*:\s*['\"]?true['\"]?\s*\Z")
ALWAYS_RE = re.compile(r"^\s*if\s*:\s*['\"]?(?:\$\{\{\s*)?always\(\)(?:\s*\}\})?['\"]?\s*\Z")
READS_NEEDS_RE = re.compile(r"needs(?:\.[A-Za-z0-9_*-]{1,100}\.result|\s*\)|\.\*)|toJSON\(\s{0,8}needs\b", re.IGNORECASE)


def scan(lines, add, on, lists=None):
    if not on:
        return
    program = commands(lines)
    if "compromised_action" in on:
        _compromised(lines, add, lists)
    if "moving_tag" in on or "tag_pin" in on:
        _pins(lines, add, lists)
    if "bot_automerge" in on:
        _automerge(lines, add, program)
    if "artifact_retention" in on or "image_registry" in on:
        if _publishes(lines, program):
            _retention(lines, add)
            _registries(lines, add, program, lists)
    for index, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        line, number = code(raw), index + 1
        soft = SOFT_INPUT_RE.match(line)
        if soft:
            add("false_green", number, soft.group(1) or soft.group(2), kind="input")
        kind, column = program.get(index, ("", 0))
        if kind != "run":
            continue
        text = line[column:].rstrip()
        found = EXIT_ZERO_RE.search(text)
        if found:
            add("false_green", number, " ".join(found.group(1).split()), kind="exit_zero")
        flag = TOOL_FLAG_RE.search(" " + text)
        if flag:
            add("false_green", number, flag.group(1), kind="tool_flag")
    for start, end, name in jobs(lines):
        _gate(lines, add, start, end, name)


def _compromised(lines, add, lists):
    """An action of the built-in list is a finding when it is named by anything but a commit; one of the person's own list always, unless the entry names a reference."""
    own = [str(item).strip().lower() for item in (lists or {}).get("compromised_actions", ())]
    for index, raw in enumerate(lines):
        uses = USES_RE.match(raw)
        if not uses:
            continue
        spec = uses.group(1)
        name, _at, ref = spec.lower().partition("@")
        if name in own or spec.lower() in own:
            add("compromised_action", index + 1, spec[:200], kind="listed", span=uses.span(1))
        elif name in COMPROMISED and not SHA_RE.match(ref):
            add("compromised_action", index + 1, spec[:200], kind=COMPROMISED[name], span=uses.span(1))


def _pins(lines, add, lists):
    lists = lists or {}
    moving = MOVING_TAGS + tuple(str(item).lower() for item in lists.get("moving_tags", ()))
    needs_tag = NEEDS_TAG + tuple(str(item).lower().strip("/") for item in lists.get("tag_required", ()))
    for index, raw in enumerate(lines):
        uses = USES_RE.match(raw)
        if not uses:
            continue
        spec = uses.group(1)
        name, at, ref = spec.partition("@")
        if spec.startswith((".", "docker://")):
            continue      # local, or an image: `unpinned_image` judges those
        by_tag = any(name.lower() == item or name.lower().startswith(item + "/") for item in needs_tag)
        if not at or by_tag:      # nothing to pin, or an action that must be named by its tag
            continue
        if fnmatchcase_any(ref.lower(), moving):
            add("moving_tag", index + 1, spec[:200], span=uses.span(1))
        elif not SHA_RE.match(ref):
            add("tag_pin", index + 1, spec[:200], span=uses.span(1))


def fnmatchcase_any(text, patterns):
    return any(fnmatch.fnmatchcase(text, pattern) for pattern in patterns)


def _automerge(lines, add, program):
    texts = [code(raw) for raw in lines]
    bot = any(BOT_RE.search(line) for line in texts)
    limited = any(LIMIT_RE.search(line) for line in texts)
    for index, line in enumerate(texts):
        uses = USES_RE.match(line)
        if uses and uses.group(1).split("@", 1)[0].lower() in MERGE_ACTIONS:
            if bot and not limited:
                add("bot_automerge", index + 1, uses.group(1)[:200], kind="unlimited")
            continue
        if program.get(index, ("",))[0] != "run":
            continue
        merge = MERGE_RE.search(line)
        if not merge:
            continue
        flags = merge.group(1).split()
        if "--admin" in flags:
            add("bot_automerge", index + 1, "gh pr merge --admin", kind="admin")
        elif bot and ("--auto" not in flags or not limited):
            add("bot_automerge", index + 1, "gh pr merge" + (" --auto" if "--auto" in flags else ""), kind="unlimited" if "--auto" in flags else "no_checks")


def _publishes(lines, program):
    for index, raw in enumerate(lines):
        line = code(raw)
        uses = USES_RE.match(line)
        action = uses.group(1).split("@", 1)[0].lower() if uses else ""
        if action in PUBLISH_ACTIONS or (action == "docker/build-push-action") or (program.get(index, ("",))[0] == "run" and PUBLISH_RE.search(line)):
            return True
    return False


def _retention(lines, add):
    for index, raw in enumerate(lines):
        uses = USES_RE.match(raw)
        if uses and "uses:" in raw and uses.group(1).split("@", 1)[0].lower() == "actions/upload-artifact" and not any("retention-days" in line for line in step_of(lines, index)):
            add("artifact_retention", index + 1, "", span=uses.span(1))


def _host(reference):
    """The registry named by an image reference or a host, or "" when it is the default one or cannot be known."""
    text = reference.strip().strip("\"'").lower()
    if "$" in text.split("/", 1)[0]:
        return ""
    first = text.split("//")[-1].split("/", 1)[0]
    return first if HOST_RE.match(first) and ("/" in text or ":" not in first) else ""


def _registries(lines, add, program, lists):
    allowed = set(ALLOWED_REGISTRIES) | {str(item).strip().lower() for item in (lists or {}).get("allowed_registries", ())}
    above, told = parents(lines), set()

    def judge(reference, index):
        host = _host(reference)
        if host and host not in allowed and host not in told:
            told.add(host)
            add("image_registry", index + 1, host)

    block = None      # (column) of a `tags: |` block
    for index, raw in enumerate(lines):
        line = code(raw).rstrip()
        if block is not None:
            if line.strip() and len(line) - len(line.lstrip()) > block:
                judge(line.strip(), index)
                continue
            block = None
        if program.get(index, ("",))[0] == "run":
            for pushed in PUSH_RE.finditer(line):
                if "/" in pushed.group(1) or "login" in pushed.group(0):
                    judge(pushed.group(1), index)
            continue
        key = REGISTRY_KEY_RE.match(line)
        if key and "with" in above[index]:
            value = key.group(2).strip()
            if value[:1] in ("|", ">"):
                block = len(line) - len(line.lstrip())
            elif key.group(1) == "registry":
                judge(value, index)
            else:
                for part in value.split(","):
                    if "/" in part:
                        judge(part, index)


def _gate(lines, add, start, end, name):
    """A last job that always runs after others and never asks how they ended."""
    body = [lines[i] for i in range(start + 1, end)]
    level = next((len(x) - len(x.lstrip()) for x in body if x.strip() and not x.lstrip().startswith("#")), 0)
    own = [(i, x) for i, x in enumerate(body) if len(x) - len(x.lstrip()) == level]
    if not any(re.match(r"\s*needs\s*:", x) for _i, x in own):
        return
    always = next((i for i, x in own if ALWAYS_RE.match(code(x))), None)
    if always is None or any(READS_NEEDS_RE.search(code(x)) for x in body):
        return
    if re.search(r"gate|all[-_]|[-_]ok\Z|success|required|status|result", name, re.IGNORECASE):
        add("false_green", start + 2 + always, name, kind="gate")
