#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter about real attacks: triggers of forks, credentials, injection, publishing, installations and what hides in a file. Pure text, no I/O, no YAML parser; every
rule is optional (off until `lint.rules.<rule>.enabled`). `scan` walks the lines of one file once and hands each finding to the `add` of the engine (`cli/lint_workflows.lint_text`), which
applies the switch, the severity and the comment that silences. Every pattern runs in linear time over a line: a hostile file must not hold a cycle."""
import re

RULES = ("hidden_unicode", "self_hosted_fork", "cache_poisoning", "fork_artifact", "unsafe_pr_checkout", "bot_condition", "input_injection", "env_file_write", "agent_surface",
         "checkout_credentials", "static_cloud_key", "github_app_scope", "secret_in_command", "secret_build_arg", "context_dump", "debug_access", "publish_job", "pipe_to_shell",
         "unpinned_image", "unlocked_install", "masked_failure")
MAX_DEPTH, MAX_STEP = 32, 200

# zero width, bidirectional controls, invisible operators, soft hyphen and the "tag" characters
HIDDEN_RE = re.compile("[­᠎​-‏‪-‮⁠-⁤⁦-⁩﻿\U000e0000-\U000e007f]")
KEY_RE = re.compile(r"^( *)(- +)?([A-Za-z0-9_.-]+|\"on\"|'on')\s*:(?:\s+(.*))?\Z")
COMMENT_RE = re.compile(r"(?:^|\s)#.*\Z")
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)")
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)")      # no two neighbouring `\s*`: on a line of thousands of spaces they took seconds
BLOCK_SCALAR_RE = re.compile(r"^[|>][+-]?\d?\Z")
UNTRUSTED_RE = re.compile(r"\$\{\{\s*github\.(?:event\.(?:issue|pull_request|comment|review|discussion)\.(?:title|body)|event\.head_commit\.message|event\.pull_request\.head\.(?:ref|label)|head_ref)\b[^}]{0,80}\}\}")
INPUT_RE = re.compile(r"\$\{\{\s*(?:github\.event\.)?inputs\.[A-Za-z0-9_-]{1,100}[^}]{0,80}\}\}")
FORK_REF_RE = re.compile(r"github\.head_ref|github\.event\.pull_request\.(?:head\.|title|body|number)")
SECRET_USE_RE = re.compile(r"\$\{\{\s*secrets\.([A-Za-z0-9_]{1,100})")
DUMP_RE = re.compile(r"(?i)\btoJSON\(\s{0,8}(secrets|github)\s{0,8}\)")
DYNAMIC_RE = re.compile(r"\bsecrets\[\s{0,8}(?![\s'\"])")
BOT_RE = re.compile(r"github\.(?:actor|triggering_actor|event\.pull_request\.user\.login)\s{0,8}==\s{0,8}['\"]([A-Za-z0-9-]{1,60}\[bot\])['\"]")
SHELLS_RE = re.compile(r"^\s*(?:sudo\s+(?:-[A-Za-z]+\s+)*)?(?:(?:ba|z|da)?sh|python3?|perl|ruby|node|iex|Invoke-Expression)(?:\s+-(?![cem](?:\s|\Z))[^\s]*)*\s*(?:\Z|[;&)\"'])", re.IGNORECASE)
FETCH_RE = re.compile(r"(?i)(?:^|[\s;&(\"'$])(?:curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\s")
SUBSHELL_FETCH_RE = re.compile(r"(?:(?:ba|z)?sh\s+(?:-c\s+)?|source\s+)[\"']?(?:<\(|\$\()\s{0,4}(?:curl|wget)\s")
REVERSE_SHELL_RE = re.compile(r"/dev/tcp/|\b(?:nc|ncat)\s+(?:-[A-Za-z]+\s+){0,4}-e\s")
DEBUG_ACTIONS = ("mxschmitt/action-tmate", "lhotari/action-upterm", "csexton/debugger-action", "owenthereal/action-upterm")
DEBUG_ENV_RE = re.compile(r"^\s*(ACTIONS_(?:STEP|RUNNER)_DEBUG)\s*:\s*['\"]?(?:true|1)['\"]?\s*(?:#.*)?\Z", re.IGNORECASE)
ENV_FILE_RE = re.compile(r"\$\{?(?:env:)?(GITHUB_ENV|GITHUB_PATH)\}?")
AGENT_FILE_RE = re.compile(r"(?:>>?|\btee\b|\bcp\b|\bmv\b)[^;&|]{0,200}?(\.claude/|\.vscode/(?:tasks|settings)\.json|\.cursor/|CLAUDE\.md|\.mcp\.json)")
AGENT_ACTIONS = ("anthropics/claude-code-action", "anthropics/claude-code-base-action", "google-github-actions/run-gemini-cli", "openai/codex-action", "actions/ai-inference")
PUBLISH_RE = re.compile(r"(?:^|[\s;&(])(?:npm publish|pnpm publish|yarn (?:npm )?publish|twine upload|cargo publish|gem push|docker push|dotnet nuget push|gh release (?:create|upload)|poetry publish|helm push)\b")
PUBLISH_ACTIONS = ("pypa/gh-action-pypi-publish", "softprops/action-gh-release", "js-devtools/npm-publish", "actions/deploy-pages", "ncipollo/release-action")
BUILD_RE = re.compile(r"(?:^|[\s;&(])(?:npm (?:run build|ci|install)|pip install|python -m build|cargo build|docker build|make\s|mvn\s|gradle\w*\s|go build|dotnet build)")
NPM_INSTALL_RE = re.compile(r"(?:^|[\s;&(])npm\s+(?:install|i)((?:\s+-[^\s;&|]+)*)\s*(?:\Z|[;&|])")
LOCK_RE = re.compile(r"(?:^|[\s;&(])(yarn(?:\s+install)?|pnpm\s+(?:install|i))((?:\s+-[^\s;&|]+)*)\s*(?:\Z|[;&|])")
NPM_SCRIPTS_RE = re.compile(r"(?:^|[\s;&(])(?:npm\s+(?:ci|install|i)|pnpm\s+(?:install|i)|yarn\s+install)\b")
BRANCH_DEP_RE = re.compile(r"(?:git\+(?:https|ssh)://[^\s'\"@]{1,200}(?:@[^\s'\"#/]{1,100})?|github:[A-Za-z0-9_.-]{1,80}/[A-Za-z0-9_.-]{1,100}(?:#[^\s'\"]{1,100})?)")
FULL_SHA_RE = re.compile(r"[@#][0-9a-f]{40}")
INSTALLER_RE = re.compile(r"(?:^|[\s;&(])(?:pip3?|npm|pnpm|yarn)\s+(?:install|add|i)\s")


def code(line):
    """The line without its trailing comment."""
    return COMMENT_RE.sub("", line)


def parents(lines):
    """For each line, the keys of the blocks that hold it (outermost first), found by indentation."""
    stack, out = [], []
    for line in lines:
        match = KEY_RE.match(line)
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            out.append(())
            continue
        indent = len(line) - len(stripped) + (2 if match and match.group(2) else 0)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        out.append(tuple(key for _indent, key in stack))
        if match and len(stack) < MAX_DEPTH:
            stack.append((indent, match.group(3).strip("\"'")))
    return out


def triggers(lines):
    """The names of the events of `on:`."""
    for index, line in enumerate(lines):
        match = re.match(r"^(?:on|\"on\"|'on')\s*:(.*)\Z", line)
        if not match:
            continue
        inline = code(match.group(1)).strip()
        if inline:
            return set(re.findall(r"[a-z_]+", inline))
        names, level = set(), None
        for follow in lines[index + 1:]:
            stripped = follow.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(follow) - len(follow.lstrip())
            if indent == 0 and not stripped.startswith("- "):
                break
            level = indent if level is None else level
            if indent == level:
                found = re.match(r"(?:- +)?([a-z_]+)", stripped)
                if found:
                    names.add(found.group(1))
        return names
    return set()


def jobs(lines):
    """[(first index, index after the last, name)] of the jobs."""
    at = next((i for i, line in enumerate(lines) if re.match(r"jobs\s*:\s*(?:#.*)?\Z", line)), None)
    if at is None:
        return []
    starts, level, end = [], None, len(lines)
    for index in range(at + 1, len(lines)):
        line = lines[index]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if indent == 0:
            end = index
            break
        level = indent if level is None else level
        match = re.match(r"([A-Za-z0-9_-]+)\s*:\s*(?:#.*)?\Z", stripped)
        if indent == level and match:
            starts.append((index, match.group(1)))
    return [(start, starts[i + 1][0] if i + 1 < len(starts) else end, name) for i, (start, name) in enumerate(starts)]


def commands(lines):
    """{index: (kind, column)} of the lines that are program text: `run` (a shell) or `script` (of actions/github-script)."""
    out, block, column = {}, None, 0
    for index, line in enumerate(lines):
        stripped = line.strip()
        if block:
            if not stripped:
                continue
            if len(line) - len(line.lstrip()) > column:
                if not stripped.startswith("#"):
                    out[index] = (block, len(line) - len(line.lstrip()))
                continue
            block = None
        match = KEY_RE.match(line)
        if not match or match.group(3) not in ("run", "script"):
            continue
        value = (match.group(4) or "").strip()
        column = len(match.group(1)) + len(match.group(2) or "")
        if BLOCK_SCALAR_RE.match(code(value).strip()):
            block = match.group(3)
        elif value:
            out[index] = (match.group(3), match.start(4))
    return out


def step_of(lines, index):
    """The lines of the step that holds the `uses:` of line `index` (at most MAX_STEP on each side)."""
    line = lines[index]
    column = line.index("uses:")
    start = index
    if not line.lstrip().startswith("- "):
        for back in range(index - 1, max(-1, index - MAX_STEP), -1):
            text = lines[back]
            indent = len(text) - len(text.lstrip())
            if text.lstrip().startswith("- ") and indent < column:
                start = back
                break
            if text.strip() and indent < column:
                break
    block = lines[start:index + 1]
    for follow in lines[index + 1:index + MAX_STEP]:
        if follow.strip() and len(follow) - len(follow.lstrip()) < column:
            break
        block.append(follow)
    return [code(item) for item in block]


def _image(ref):
    """None when the image is pinned by digest or not readable, else the class: `latest` (no tag or :latest) or `tag`."""
    ref = ref.strip().strip("\"'")
    if not ref or "${{" in ref or "@sha256:" in ref or " " in ref or ref.startswith(("{", "[", "./", "|", ">")):
        return None
    last = ref.rsplit("/", 1)[-1]
    return "latest" if ":" not in last or last.endswith(":latest") else "tag"


def _hidden(lines, add):
    for number, line in enumerate(lines, 1):
        if line.isascii():
            continue
        for match in HIDDEN_RE.finditer(line):
            at, char = match.start(), match.group(0)
            if char == "﻿" and number == 1 and at == 0:
                continue      # the byte order mark at the start of a file
            if char == "‍" and 0 < at < len(line) - 1 and ord(line[at - 1]) > 0x2000 and ord(line[at + 1]) > 0x2000:
                continue      # the joiner of an emoji made of several
            add("hidden_unicode", number, "U+%04X" % ord(char), span=match.span())
            break


def scan(lines, add, on):
    """`add(rule, line, detail, severity=None, kind="", span=None, end_line=None)`; `on` = the names of the rules that are switched on."""
    if not on:
        return
    if "hidden_unicode" in on:
        _hidden(lines, add)
    events, above, program = triggers(lines), parents(lines), commands(lines)
    from_fork = bool(events & {"pull_request", "pull_request_target"})
    privileged = bool(events & {"pull_request_target", "workflow_run", "issue_comment"})
    has_secrets = any("secrets." in line for line in lines)
    reads_status = any("$?" in line or "PIPESTATUS" in line or "LASTEXITCODE" in line for line in lines)

    for index, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        number, line, keys = index + 1, code(raw), above[index]
        match = KEY_RE.match(line)
        key, value = (match.group(3), (match.group(4) or "").strip()) if match else ("", "")
        kind, column = program.get(index, ("", 0))

        uses = USES_RE.match(line)
        if uses:
            _uses(lines, index, uses, add, events)

        if from_fork and (key == "runs-on" or "runs-on" in keys) and re.search(r"(?<![\w-])self-hosted(?![\w-])", line):
            job = keys[1] if len(keys) > 1 and keys[0] == "jobs" else ""
            add("self_hosted_fork", number, job)
        if key in ("key", "restore-keys") and "with" in keys or "restore-keys" in keys:
            ref = FORK_REF_RE.search(line)
            if ref:
                add("cache_poisoning", number, ref.group(0), span=ref.span())
        if key == "allow-unsafe-pr-checkout" and value.strip("\"'").lower() == "true":
            add("unsafe_pr_checkout", number, "")
        bot = BOT_RE.search(line)
        if bot:
            add("bot_condition", number, bot.group(1), span=bot.span())

        dump = DUMP_RE.search(line)
        if dump:
            what = dump.group(1).lower()
            add("context_dump", number, "toJSON(%s)" % what, kind=what, severity=None if what == "secrets" else "warn", span=dump.span())
        else:
            dynamic = DYNAMIC_RE.search(line)
            if dynamic and "${{" in line:
                add("context_dump", number, "secrets[...]", kind="dynamic", severity="warn", span=dynamic.span())

        debug = DEBUG_ENV_RE.match(raw)
        if debug:
            add("debug_access", number, debug.group(1).upper(), kind="runner_debug", severity="warn")
        if key == "continue-on-error" and value.lower() == "true":
            add("masked_failure", number, "continue-on-error: true", kind="continue_on_error")

        if "container" in keys or "services" in keys or key == "container":
            if (key == "image" and ("container" in keys or "services" in keys)) or (key == "container" and value):
                level = _image(value)
                if level:
                    add("unpinned_image", number, value.strip("\"'")[:200], kind=level, severity=None if level == "latest" else "info")

        if key == "build-args" or "build-args" in keys:
            secret = SECRET_USE_RE.search(line)
            if secret:
                add("secret_build_arg", number, secret.group(1), span=secret.span())

        if kind:
            _command(line, number, column, kind, add, privileged, has_secrets, reads_status)

    if "publish_job" in on:
        _publishing(lines, program, add)


def _uses(lines, index, uses, add, events):
    number, spec = index + 1, uses.group(1)
    name = spec.split("@", 1)[0].lower()
    span = uses.span(1)
    if spec.startswith("docker://"):
        level = _image(spec[len("docker://"):])
        if level:
            add("unpinned_image", number, spec[:200], kind=level, severity=None if level == "latest" else "info", span=span)
        return
    if name in DEBUG_ACTIONS:
        add("debug_access", number, name, kind="remote_shell", span=span)
    if name == "actions/download-artifact" or name == "dawidd6/action-download-artifact":
        if "workflow_run" in events:
            add("fork_artifact", number, name, span=span)
    if name == "actions/checkout":
        step = step_of(lines, index)
        if not any(re.search(r"persist-credentials\s*:\s*['\"]?false\b", item) for item in step):
            add("checkout_credentials", number, spec, span=span)
    elif name == "aws-actions/configure-aws-credentials":
        if any(re.match(r"\s*aws-access-key-id\s*:", item) for item in step_of(lines, index)):
            add("static_cloud_key", number, name, span=span)
    elif name in ("actions/create-github-app-token", "tibdex/github-app-token"):
        step = step_of(lines, index)
        if not any(re.match(r"\s*(?:permission-[a-z-]+|permissions)\s*:", item) for item in step):
            add("github_app_scope", number, name, kind="all_permissions", span=span)
        elif any(re.match(r"\s*skip-token-revoke\s*:\s*['\"]?true\b", item) for item in step):
            add("github_app_scope", number, name, kind="not_revoked", span=span)
    elif name in AGENT_ACTIONS:
        if any(UNTRUSTED_RE.search(item) or "github.event.comment.body" in item for item in step_of(lines, index)):
            add("agent_surface", number, name, kind="agent_input", span=span)


def _command(line, number, column, kind, add, privileged, has_secrets, reads_status):
    text = line[column:]
    value = INPUT_RE.search(text)
    untrusted = UNTRUSTED_RE.search(text)
    if value:
        add("input_injection", number, value.group(0)[:200], kind=kind, span=(column + value.start(), column + value.end()))
    elif kind == "script" and untrusted:
        add("input_injection", number, untrusted.group(0)[:200], kind=kind, span=(column + untrusted.start(), column + untrusted.end()))
    written = ENV_FILE_RE.search(text)
    if written and re.search(r">|\btee\b|Out-File|Add-Content", text) and (untrusted or value or privileged):
        add("env_file_write", number, written.group(1), kind="untrusted" if untrusted or value else "privileged", severity=None if untrusted or value else "info")
    agent = AGENT_FILE_RE.search(text)
    if agent:
        add("agent_surface", number, agent.group(1), kind="agent_config")
    secret = SECRET_USE_RE.search(text)
    if secret and kind == "run":
        add("secret_in_command", number, secret.group(1), span=(column + secret.start(), column + secret.end()))
    if kind != "run":
        return
    if REVERSE_SHELL_RE.search(text):
        add("debug_access", number, "reverse shell", kind="remote_shell")
    parts = text.split("|")
    if SUBSHELL_FETCH_RE.search(text) or any(FETCH_RE.search(left) and SHELLS_RE.match(right) for left, right in zip(parts, parts[1:])):
        add("pipe_to_shell", number, "")
    if re.search(r"\|\|\s*(?:true|:|exit\s+0)\s*(?:\Z|[;)])", text):
        add("masked_failure", number, "|| true", kind="ignored_exit")
    elif re.search(r"\|\|\s*echo\b(?![^\n]{0,400}?\bexit\b)", text):
        add("masked_failure", number, "|| echo", kind="ignored_exit")
    elif not reads_status and re.match(r"\s*set\s+\+e\b", text):
        add("masked_failure", number, "set +e", kind="ignored_exit")
    npm = NPM_INSTALL_RE.search(text)
    lock = LOCK_RE.search(text)
    dependency = BRANCH_DEP_RE.search(text) if INSTALLER_RE.search(text) else None
    if dependency and not FULL_SHA_RE.search(dependency.group(0)):
        add("unlocked_install", number, "git dependency", kind="branch_dependency")
    elif npm and "-g" not in npm.group(1).split() and "--global" not in npm.group(1):
        add("unlocked_install", number, "npm install", kind="no_lockfile")
    elif lock and not re.search(r"--frozen-lockfile|--immutable", lock.group(2)):
        add("unlocked_install", number, " ".join(lock.group(1).split()), kind="no_lockfile")
    elif has_secrets and NPM_SCRIPTS_RE.search(text) and "--ignore-scripts" not in text:
        add("unlocked_install", number, "install scripts", kind="lifecycle_scripts", severity="info")


def _publishing(lines, program, add):
    for start, end, name in jobs(lines):
        publishes, builds, environment, secrets, level = 0, False, False, False, None
        for index in range(start + 1, end):
            line = code(lines[index])
            match = KEY_RE.match(line)
            if match and match.group(3) == "environment":
                level = len(match.group(1)) if level is None else level
                environment = environment or len(match.group(1)) <= level
            secrets = secrets or "secrets." in line
            uses = USES_RE.match(line)
            found = bool(uses and uses.group(1).split("@", 1)[0].lower() in PUBLISH_ACTIONS)
            if program.get(index, ("",))[0] == "run":
                found = found or bool(PUBLISH_RE.search(line))
                builds = builds or bool(BUILD_RE.search(line))
            if found and not publishes:
                publishes = index + 1
        if not publishes:
            continue
        if not environment:
            add("publish_job", publishes, name, kind="no_environment")
        elif builds and secrets:
            add("publish_job", publishes, name, kind="builds_too", severity="info")
