#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that follow how things move inside a file: from a step to a later one, from a secret to the network, from the code of a pull request to a job with privileges.
Pure text, no I/O, no YAML parser; every rule is optional (off until `lint.rules.<rule>.enabled`). `scan` has the same contract as `lint_attack.scan`. Each pass over the file is linear."""
import re

from github_actions_monitor.security.lint_attack import (BUILD_RE, FETCH_RE, INPUT_RE, KEY_RE, PUBLISH_ACTIONS, PUBLISH_RE, SHELLS_RE, UNTRUSTED_RE, USES_RE, code, commands, jobs, parents,
                                                         triggers)

RULES = ("write_unused", "static_publish_credential", "unmasked_secret", "obfuscated_code", "with_injection", "privilege_escalation", "secret_egress", "fork_code_with_secrets",
         "moving_pr_ref", "no_concurrency", "deprecated_runner_syntax", "adhoc_install", "tainted_output", "build_of_fork_code", "mutable_remote_code", "unsigned_release",
         "app_key_in_pr", "sha_without_version", "broad_trigger")
MAX_JOINED = 12

PRIVILEGED = {"pull_request_target", "workflow_run", "issue_comment"}
LATE_REVIEW = {"pull_request_target", "issue_comment", "pull_request_review", "pull_request_review_comment"}
READERS = ("actions/checkout", "actions/cache", "actions/upload-artifact", "actions/download-artifact")
HARMLESS_RE = re.compile(r"^\s*(?:(?:echo|ls|cat|pwd|cd|test|grep|pytest|ruff|mypy)(?:\s|\Z)|(?:npm|pnpm|yarn)\s+(?:ci|test|run\s+(?:lint|test|build))(?:\s|\Z)|cargo\s+(?:test|fmt|clippy|build|check)(?:\s|\Z)"
                         r"|go\s+(?:test|vet|build)(?:\s|\Z)|python3?\s+-m\s+(?:pytest|unittest|mypy|ruff)(?:\s|\Z))")
OUTSIDE_RE = re.compile(r"\$\(|`|\bgit\s+push\b|\bgh\s|\bcurl\s|\bwget\s|\.sh\b|\bpublish\b")
SCOPE_RE = re.compile(r"^\s+([a-z-]+)\s*:\s*write\s*\Z")
PUBLISH_ENV_RE = re.compile(r"^\s*(NODE_AUTH_TOKEN|NPM_TOKEN|TWINE_PASSWORD|PYPI_API_TOKEN|CARGO_REGISTRY_TOKEN|GEM_HOST_API_KEY|NUGET_API_KEY)\s*:\s*['\"]?\$\{\{\s*secrets\.")
PASSWORD_RE = re.compile(r"^\s*password\s*:\s*['\"]?\$\{\{\s*secrets\.")
FROM_JSON_RE = re.compile(r"(?i)\bfromJSON\(\s{0,8}secrets\.([A-Za-z0-9_]{1,100})")
DECODE_RE = re.compile(r"\bbase64\s+(?:-[A-Za-z]*[dD][A-Za-z]*|--decode)\b|\bxxd\s+-r\b")
EVAL_DECODE_RE = re.compile(r"\beval\s+[\"']?\$\([^)]{0,200}?(?:base64\s+(?:-d|--decode)|xxd\s+-r)")
ENCODED_PS_RE = re.compile(r"(?i)\b(?:pwsh|powershell)(?:\.exe)?\b[^|;&]{0,80}?\s-(?:e|ec|enc|encodedcommand)\s+[A-Za-z0-9+/=]{24,}")
EXECUTING_INPUTS = ("inlinescript", "command", "commands", "pre-command", "post-command")
MODE_RE = re.compile(r"\bchmod\s+(?:-[A-Za-z]+\s+){0,3}(?:0?777|[ugoa]{0,4}\+[rwx]{0,3}s)(?:\s|\Z)")
HOST_ACCESS_RE = re.compile(r"(?:\s|^|[\"'=])(--privileged)(?:\s|\Z|[\"'])|(/var/run/docker\.sock)")
SEND_RE = re.compile(r"\s(?:-d|--data(?:-[a-z]+)?|--json|-F|--form|-T|--upload-file|--post-data|--post-file|-Body|(?:-X|--request|-Method)\s*[\"']?(?:POST|PUT|PATCH))(?=[\s=\"'@]|\Z)")
URL_RE = re.compile(r"https?://(?:[^\s/@\"']{1,100}@)?([A-Za-z0-9.-]{1,200})")
TRUSTED_HOSTS = ("github.com", "githubusercontent.com", "ghcr.io", "localhost", "127.0.0.1")
FORK_CHECKOUT_RE = re.compile(r"^\s*ref\s*:.{0,200}?(?:github\.head_ref|github\.event\.pull_request\.head\.|github\.event\.workflow_run\.head_|refs/pull/)")
MOVING_REF_RE = re.compile(r"^\s*ref\s*:.{0,200}?(github\.head_ref|github\.event\.pull_request\.head\.ref|refs/pull/.{1,100}?/(?:head|merge))")
OLD_SYNTAX_RE = re.compile(r"::(set-output|save-state|set-env|add-path)(?=[\s:])")
UNSECURE_RE = re.compile(r"^\s*(ACTIONS_ALLOW_UNSECURE_COMMANDS)\s*:\s*['\"]?(?:true|1)\b", re.IGNORECASE)
INSTALL_RE = re.compile(r"(?:^|[;&(|])\s*(?:sudo\s+)?(?:python3?\s+-m\s+)?(pip3?\s+install|npx|go\s+install|cargo\s+install|gem\s+install)\s+([^;&|<>)]{1,400})")
BASIC_PACKAGES = ("pip", "setuptools", "wheel")
OUTPUT_WRITE_RE = re.compile(r"\$\{?(?:env:)?GITHUB_OUTPUT\}?")
STEP_OUTPUT_RE = re.compile(r"\$\{\{\s*steps\.([A-Za-z0-9_-]{1,100})\.outputs\.([A-Za-z0-9_-]{1,100})")
TOOL_RUN_RE = re.compile(r"(?:^|[\s;&(])(?:npm (?:test|run [A-Za-z0-9:_-]+)|yarn (?:test|build)|pytest|make(?=\s|\Z)|\./gradlew|\./configure|cargo (?:test|run)|go (?:test|run|generate)|tox)(?=[\s;&)]|\Z)")
MUTABLE_URL_RE = re.compile(r"https://(?:raw\.githubusercontent\.com/[^/\s\"']{1,100}/[^/\s\"']{1,100}/(?:refs/heads/[^/\s\"']{1,100}|main|master|HEAD|develop)/"
                            r"|github\.com/[^/\s\"']{1,100}/[^/\s\"']{1,100}/(?:releases/latest/download/|archive/refs/heads/|raw/(?:main|master|HEAD|develop)/))[^\s\"']{0,200}")
RELEASE_RE = re.compile(r"(?:^|[\s;&(])gh release (?:create|upload)\b")
RELEASE_ACTIONS = ("softprops/action-gh-release", "ncipollo/release-action")
SIGNING_RE = re.compile(r"(?i)attest|cosign|sigstore|\bgpg\b|minisign|slsa|signtool|codesign|ssh-keygen\s+-Y\s+sign")
APP_KEY_RE = re.compile(r"^\s*(?:app[-_])?private[-_]key\s*:\s*['\"]?\$\{\{\s*secrets\.([A-Za-z0-9_]{1,100})", re.IGNORECASE)
PINNED_RE = re.compile(r"^[^@\s]{1,200}@[0-9a-f]{40}\Z")
# a version in the comment, plain or in the words of the tools that pin: "v1.2.3", "tag=v3", "pin@v3", "ratchet:owner/action@v3", "renovate: tag=v3"
VERSION_NOTE_RE = re.compile(r"#.{0,100}?(?:\bv?\d+(?:\.\d+)*\b)|#\s*(?:ratchet:[^\s@]{1,200}@|pin@|tag=|frizbee:\s*)[A-Za-z0-9._/-]{1,100}")


def steps_of(lines, start, end):
    """[(first index, index after the last)] of the steps of the job in lines[start:end]."""
    at = next((i for i in range(start + 1, end) if re.match(r"\s+steps\s*:\s*(?:#.*)?\Z", lines[i])), None)
    if at is None:
        return []
    column, firsts, stop = None, [], end
    for index in range(at + 1, end):
        stripped = lines[index].strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(lines[index]) - len(lines[index].lstrip())
        if column is None:
            column = indent
        if indent < column:
            stop = index
            break
        if indent == column and stripped.startswith("-"):
            firsts.append(index)
    return [(first, firsts[i + 1] if i + 1 < len(firsts) else stop) for i, first in enumerate(firsts)]


def _action(lines, first, after):
    for index in range(first, after):
        match = USES_RE.match(lines[index])
        if match:
            return index, match.group(1).split("@", 1)[0].lower()
    return None, ""


def scan(lines, add, on):
    if not on:
        return
    events, above, program = triggers(lines), parents(lines), commands(lines)
    blocks = [(start, end, name, steps_of(lines, start, end)) for start, end, name in jobs(lines)]
    _lines(lines, add, events, above, program)
    for start, end, name, steps in blocks:
        _grants(lines, add, above, program, start, end, name, steps)
        _outputs(lines, add, program, steps)
        _fork_code(lines, add, events, program, start, end, name, steps)
        for first, after in steps:
            _egress(lines, add, program, first, after)
    _release(lines, add, program)
    _triggers(lines, add, events, above)


def _lines(lines, add, events, above, program):
    from_pull = bool(events & {"pull_request", "pull_request_target"})
    late = bool(events & LATE_REVIEW)
    pypi_columns = set()
    for index, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        number, line, keys = index + 1, code(raw), above[index]
        match = KEY_RE.match(line)
        key = match.group(3) if match else ""
        kind, column = program.get(index, ("", 0))
        uses = USES_RE.match(line)
        if uses:
            spec = uses.group(1)
            name = spec.split("@", 1)[0].lower()
            if PINNED_RE.match(spec) and not spec.startswith(("./", "docker://")) and not VERSION_NOTE_RE.search(raw):
                add("sha_without_version", number, spec, span=uses.span(1))
            if name == "pypa/gh-action-pypi-publish":
                pypi_columns.add(keys)
        published = PUBLISH_ENV_RE.match(line)
        if published:
            add("static_publish_credential", number, published.group(1))
        elif PASSWORD_RE.match(line) and keys and keys[-1] == "with" and keys[:-1] in pypi_columns:
            add("static_publish_credential", number, "password")
        parsed = FROM_JSON_RE.search(line)
        if parsed:
            add("unmasked_secret", number, parsed.group(1), span=parsed.span())
        if "with" in keys or key == "with":
            holder = key.lower() if key.lower() in EXECUTING_INPUTS else (keys[-1].lower() if keys and keys[-1].lower() in EXECUTING_INPUTS else "")
            found = (UNTRUSTED_RE.search(line) or INPUT_RE.search(line)) if holder else None
            if found:
                add("with_injection", number, found.group(0)[:200], kind=holder, span=found.span())
        host = HOST_ACCESS_RE.search(line)
        if host and (kind or key in ("options", "volumes") or "volumes" in keys or "options" in keys):
            add("privilege_escalation", number, host.group(1) or host.group(2), kind="host")
        unsecure = UNSECURE_RE.match(line)
        if unsecure:
            add("deprecated_runner_syntax", number, unsecure.group(1).upper(), kind="unsecure")
        if late and FORK_CHECKOUT_RE.match(line):
            moving = MOVING_REF_RE.match(line)
            if moving:
                add("moving_pr_ref", number, moving.group(1), span=moving.span(1))
        app_key = APP_KEY_RE.match(line)
        if app_key and from_pull:
            add("app_key_in_pr", number, app_key.group(1))
        if kind:
            _command(line[column:], number, add, kind)


def _command(text, number, add, kind):
    old = OLD_SYNTAX_RE.search(text)
    if old:
        add("deprecated_runner_syntax", number, "::" + old.group(1), kind="removed")
    url = MUTABLE_URL_RE.search(text)
    if url:
        add("mutable_remote_code", number, url.group(0)[:200])
    if kind != "run":
        return
    parts = text.split("|")
    decoded = next((i for i, part in enumerate(parts) if DECODE_RE.search(part)), None)
    if (decoded is not None and any(SHELLS_RE.match(part) for part in parts[decoded + 1:])) or EVAL_DECODE_RE.search(text) or ENCODED_PS_RE.search(text):
        add("obfuscated_code", number, "base64")
    mode = MODE_RE.search(text)
    if mode:
        add("privilege_escalation", number, " ".join(mode.group(0).split()), kind="mode")
    elif "NOPASSWD" in text:
        add("privilege_escalation", number, "NOPASSWD", kind="sudoers")
    for install in INSTALL_RE.finditer(text):
        package = _loose(" ".join(install.group(1).split()), install.group(2).split())
        if package:
            add("adhoc_install", number, package[:100])
            break


def _loose(tool, words):
    """The first package of an ad hoc install that follows no manifest and names no exact version, or ""."""
    plain = [w.strip("\"'") for w in words]
    if tool.startswith("pip"):
        if any(w in ("-r", "-c", "-e", "--requirement", "--constraint", "--editable", "--require-hashes") or w.startswith(("--requirement=", "--constraint=")) for w in plain):
            return ""
        names = [w for w in plain if w and not w.startswith(("-", ".", "/", "$", "git+", "http")) and "==" not in w and not w.endswith((".whl", ".tar.gz", ".zip")) and "/" not in w]
        return next((w for w in names if w.lower() not in BASIC_PACKAGES), "")
    first = next((w for w in plain if w and not w.startswith("-")), "")
    if not first or first.startswith(("$", ".", "/")):
        return ""
    if tool == "npx":
        return first if ("-y" in plain or "--yes" in plain) and not re.search(r".@\d", first) else ""
    if tool == "go install":
        return first if first.endswith("@latest") else ""
    if tool == "cargo install":
        return "" if "--locked" in plain or any(w.startswith("--version") for w in plain) or "--path" in plain else first
    return "" if "-v" in plain or "--version" in plain or ":" in first else first


def _grants(lines, add, above, program, start, end, name, steps):
    """A job that asks for write access while every step only reads."""
    scopes = [(i, m.group(1)) for i in range(start + 1, end) if above[i][-1:] == ("permissions",) and len(above[i]) == 3 for m in [SCOPE_RE.match(code(lines[i]).rstrip())] if m and m.group(1) != "id-token"]
    if not scopes or not steps:
        return
    for first, after in steps:
        index, action = _action(lines, first, after)
        if index is not None:
            if not (action in READERS or action.startswith("actions/setup-")):
                return
        for at in range(first, after):
            if "github.token" in lines[at] or "GITHUB_TOKEN" in lines[at]:
                return
            kind, column = program.get(at, ("", 0))
            if kind and (kind != "run" or not HARMLESS_RE.match(lines[at][column:]) or OUTSIDE_RE.search(lines[at][column:])):
                return
    add("write_unused", scopes[0][0] + 1, name, kind=scopes[0][1])


def _outputs(lines, add, program, steps):
    """A step writes text of an outsider to its output and a later step pastes that output into a script."""
    tainted = set()
    for first, after in steps:
        step_id, writes = "", False
        for index in range(first, after):
            found = re.match(r"\s*(?:- +)?id\s*:\s*['\"]?([A-Za-z0-9_-]{1,100})", lines[index])
            if found and index not in program:
                step_id = found.group(1)
            if index not in program:
                continue
            text = lines[index][program[index][1]:]
            for use in STEP_OUTPUT_RE.finditer(text):
                if use.group(1) in tainted:
                    add("tainted_output", index + 1, "steps.%s.outputs.%s" % (use.group(1), use.group(2)))
                    break
            if OUTPUT_WRITE_RE.search(text) and (UNTRUSTED_RE.search(text) or INPUT_RE.search(text)):
                writes = True
        if step_id and writes:
            tainted.add(step_id)


def _fork_code(lines, add, events, program, start, end, name, steps):
    """A run with privileges that checks out the code of a pull request, and then holds secrets or builds it."""
    if not events & PRIVILEGED:
        return
    checkout = None
    for first, after in steps:
        index, action = _action(lines, first, after)
        if checkout is None:
            if action == "actions/checkout" and any(FORK_CHECKOUT_RE.match(code(lines[i])) for i in range(first, after)):
                checkout = index
            continue
        for at in range(first, after):
            kind, column = program.get(at, ("", 0))
            if kind == "run" and (BUILD_RE.search(lines[at][column:]) or TOOL_RUN_RE.search(lines[at][column:])):
                add("build_of_fork_code", at + 1, name)
                break
        else:
            continue
        break
    if checkout is not None and any("secrets." in code(lines[i]) for i in range(start, end)):
        add("fork_code_with_secrets", checkout + 1, name)


def _egress(lines, add, program, first, after):
    """A step that holds a secret and sends data to a host that is not GitHub."""
    if not any("secrets." in code(lines[i]) for i in range(first, after)):
        return
    index = first
    while index < after:
        if program.get(index, ("",))[0] != "run":
            index += 1
            continue
        at, parts = index, [lines[index][program[index][1]:]]
        while parts[-1].rstrip().endswith(("\\", "`")) and index + 1 < after and len(parts) < MAX_JOINED:
            index += 1
            parts[-1] = parts[-1].rstrip()[:-1]
            parts.append(lines[index])
        index += 1
        text = " " + " ".join(parts)
        if FETCH_RE.search(text) and SEND_RE.search(text):
            for url in URL_RE.finditer(text):
                host = url.group(1).lower().rstrip(".")
                if not any(host == trusted or host.endswith("." + trusted) for trusted in TRUSTED_HOSTS):
                    add("secret_egress", at + 1, host)
                    return


def _release(lines, add, program):
    publishes, releases = 0, 0
    for index, raw in enumerate(lines):
        line = code(raw)
        uses = USES_RE.match(line)
        action = uses.group(1).split("@", 1)[0].lower() if uses else ""
        run = program.get(index, ("",))[0] == "run"
        if not publishes and (action in PUBLISH_ACTIONS or run and PUBLISH_RE.search(line)):
            publishes = index + 1
        if not releases and (action in RELEASE_ACTIONS or run and RELEASE_RE.search(line)):
            releases = index + 1
    if publishes and not any(re.match(r"\s*concurrency\s*:", line) for line in lines):
        add("no_concurrency", publishes, "")
    if releases and not any(SIGNING_RE.search(code(line)) for line in lines):
        add("unsigned_release", releases, "")


def _triggers(lines, add, events, above):
    for event, wanted in (("workflow_run", "branches"), ("issue_comment", "types")):
        if event not in events:
            continue
        number, narrowed = 0, False
        for index, raw in enumerate(lines):
            keys = above[index]
            if raw.lstrip().startswith("#"):
                continue
            match = KEY_RE.match(code(raw))
            key = match.group(3).strip("\"'") if match else ""
            if not number and event in code(raw) and (keys in ((), ("on",))):
                number = index + 1
            if len(keys) >= 2 and keys[0] == "on" and keys[1] == event and key in (wanted, wanted + "-ignore"):
                narrowed = True
        if number and not narrowed:
            add("broad_trigger", number, event)
