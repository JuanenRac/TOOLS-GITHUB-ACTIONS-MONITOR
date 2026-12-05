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
# the contexts whose text a person outside the project can write (the list of GitHub's hardening guide and of its security lab), shared by every rule about injection
_AT = r"(?:\[[^\]\s]{1,20}\]|\.\*)"      # an element of a list: [0] or .*
_AUTHOR = r"(?:message|(?:author|committer)\.(?:name|email))"
UNTRUSTED_CONTEXTS = (r"github\.(?:head_ref|event\.(?:"
                      r"(?:issue|pull_request|comment|review|review_comment|discussion|discussion_comment|milestone)\.(?:title|body)|"
                      r"pull_request\.head\.(?:ref|label|repo\.(?:default_branch|description|homepage))|"
                      r"head_commit\." + _AUTHOR + r"|commits(?:" + _AT + r")?(?:\." + _AUTHOR + r")|pages(?:" + _AT + r")?\.page_name|"
                      r"workflow_run\.(?:head_branch|display_title|head_commit\." + _AUTHOR + r"|head_repository\.description|pull_requests(?:" + _AT + r")?\.head\.ref)))(?![\w-])")
UNTRUSTED_RE = re.compile(r"\$\{\{\s*" + UNTRUSTED_CONTEXTS + r"[^}]{0,80}\}\}")
INPUT_RE = re.compile(r"\$\{\{\s*(?:github\.event\.)?inputs\.[A-Za-z0-9_-]{1,100}[^}]{0,80}\}\}")
INPUT_NAME_RE = re.compile(r"inputs\.([A-Za-z0-9_-]{1,100})")
TYPED_INPUTS = ("boolean", "number", "choice", "environment")
FORK_REF_RE = re.compile(r"github\.head_ref|github\.event\.pull_request\.(?:head\.|title|body)")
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
AGENT_PATH_RE = re.compile(r"(\.claude/|\.vscode/(?:tasks|settings)\.json|\.cursor/|CLAUDE\.md|\.mcp\.json)")
AGENT_FILE_RE = re.compile(r"(?:>>?|\btee\b)[^;&|]{0,200}?(\.claude/|\.vscode/(?:tasks|settings)\.json|\.cursor/|CLAUDE\.md|\.mcp\.json)")
AGENT_ACTIONS = ("anthropics/claude-code-action", "anthropics/claude-code-base-action", "google-github-actions/run-gemini-cli", "openai/codex-action", "actions/ai-inference")
PUBLISH_RE = re.compile(r"(?:^|[\s;&(])(?:npm publish|pnpm publish|yarn (?:npm )?publish|twine upload|cargo publish|gem push|docker push|dotnet nuget push|gh release (?:create|upload)|poetry publish|helm push)\b")
PUBLISH_PUSH_ACTIONS = ("docker/build-push-action",)
PUBLISH_ACTIONS = ("pypa/gh-action-pypi-publish", "softprops/action-gh-release", "js-devtools/npm-publish", "actions/deploy-pages", "ncipollo/release-action")
BUILD_RE = re.compile(r"(?:^|[\s;&(])(?:npm (?:run build|ci|install)|pip install|python -m build|cargo build|docker build|make\s|mvn\s|gradle\w*\s|go build|dotnet build)")
NPM_INSTALL_RE = re.compile(r"(?:^|[\s;&(])npm\s+(?:install|i)((?:\s+-[^\s;&|]+)*)\s*(?:\Z|[;&|])")
LOCK_RE = re.compile(r"(?:(?:^|[\s;&(])(?=yarn\s+install|pnpm\s)|(?:^|[;&(|])\s*(?=yarn))(yarn(?:\s+install)?|pnpm\s+(?:install|i))((?:\s+-[^\s;&|]+)*)\s*(?:\Z|[;&|])")
NPM_SCRIPTS_RE = re.compile(r"(?:^|[\s;&(])(?:npm\s+(?:ci|install|i)|pnpm\s+(?:install|i)|yarn\s+install)\b")
BRANCH_DEP_RE = re.compile(r"(?:git\+(?:https|ssh)://[^\s'\"@]{1,200}(?:@[^\s'\"#/]{1,100})?|github:[A-Za-z0-9_.-]{1,80}/[A-Za-z0-9_.-]{1,100}(?:#[^\s'\"]{1,100})?)")
FULL_SHA_RE = re.compile(r"[@#][0-9a-f]{40}")
INSTALLER_RE = re.compile(r"(?:^|[\s;&(])(?:pip3?|npm|pnpm|yarn)\s+(?:install|add|i)\s")


def code(line):
    """The line without its trailing comment."""
    return COMMENT_RE.sub("", line)


def shell_code(text):
    """The text of a line of a shell script without its comment: a `#` that follows a space (or starts the text) outside quotes. A line of a `run:` block is not YAML, so the YAML rule
    (any ` #` starts a comment) does not apply to it."""
    quote, skip = "", False
    for at, char in enumerate(text):
        if skip:
            skip = False
        elif char == "\\" and quote != "'":
            skip = True
        elif quote:
            quote = "" if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "#" and (at == 0 or text[at - 1].isspace()):
            return text[:at]
    return text


def written_agent_file(text):
    """The agent file that a `cp` or `mv` writes (its last argument, or the one of `-t`), or None: reading one of them is not a way in."""
    for segment in re.split(r"[;&|]", text):
        found = re.match(r"\s*(?:sudo\s+)?(?:cp|mv)\s+(.*)\Z", segment)
        if not found:
            continue
        words = []
        for word in found.group(1).split():
            if re.match(r"\d?>", word):
                break
            words.append(word.strip("\"')"))
        target = next((words[i + 1] for i, word in enumerate(words[:-1]) if word in ("-t", "--target-directory")), words[-1] if words else "")
        match = AGENT_PATH_RE.search(target + ("/" if target.endswith(".claude") else ""))
        if match:
            return match.group(1)
    return None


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
        item = (stripped.startswith("- ") or stripped == "-") and not match      # "- value" under a key written at the same column
        while stack and (stack[-1][0] > indent if item else stack[-1][0] >= indent):
            stack.pop()
        out.append(tuple(key for _indent, key in stack))
        if match and len(stack) < MAX_DEPTH:
            stack.append((indent, match.group(3).strip("\"'")))
    return out


def typed_inputs(lines, above):
    """The names of the inputs of the file that can only hold a boolean, a number, one of the options of a list or an environment, in every place that declares them."""
    safe, free = set(), set()
    for index, line in enumerate(lines):
        keys = above[index]
        if len(keys) == 4 and keys[0] in ("on", "true") and keys[2] == "inputs":
            match = KEY_RE.match(code(line))
            if match and match.group(3) == "type":
                (safe if (match.group(4) or "").strip().strip("\"'") in TYPED_INPUTS else free).add(keys[3])
    declared = set()
    for index, line in enumerate(lines):
        keys = above[index]
        if len(keys) == 3 and keys[0] in ("on", "true") and keys[2] == "inputs":
            match = KEY_RE.match(code(line))
            if match:
                declared.add(match.group(3).strip("\"'"))
    return frozenset((safe - free) & declared)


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
    safe_inputs = typed_inputs(lines, above)

    for index, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        kind, column = program.get(index, ("", 0))
        literal = bool(kind) and not (KEY_RE.match(raw) and KEY_RE.match(raw).start(4) == column and not raw[column:column + 1] in "'\"")      # a line of a block: nothing in it is a YAML comment
        number, line, keys = index + 1, raw if literal else code(raw), above[index]
        match = KEY_RE.match(line)
        key, value = (match.group(3), (match.group(4) or "").strip()) if match else ("", "")

        uses = USES_RE.match(line)
        if uses:
            _uses(lines, index, uses, add, events)

        if from_fork and (key == "runs-on" or "runs-on" in keys) and re.search(r"(?<![\w-])self-hosted(?![\w-])", line):
            job = keys[1] if len(keys) > 1 and keys[0] == "jobs" else ""
            add("self_hosted_fork", number, job)
        if key in ("key", "restore-keys") and "with" in keys or "restore-keys" in keys:
            ref = FORK_REF_RE.search(line) if from_fork or "workflow_call" in events else None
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

        in_job = len(keys) >= 2 and keys[0] == "jobs"      # `container:` and `services:` of a JOB, not any key with that name
        if (key == "image" and in_job and (keys[2:] == ("container",) or (len(keys) == 4 and keys[2] == "services"))) or (key == "container" and value and in_job and len(keys) == 2):
            level = _image(value)
            if level:
                add("unpinned_image", number, value.strip("\"'")[:200], kind=level, severity=None if level == "latest" else "info")

        if key == "build-args" or "build-args" in keys:
            secret = SECRET_USE_RE.search(line)
            if secret:
                add("secret_build_arg", number, secret.group(1), span=secret.span())

        if kind:
            _command(line, number, column, kind, add, privileged, has_secrets, reads_status, safe_inputs)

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


def _expression(text, safe):
    """The first expression of `text` that reads an input whose text is free (a boolean, a number, a choice and an environment are not)."""
    for found in INPUT_RE.finditer(text):
        if not all(name in safe for name in INPUT_NAME_RE.findall(found.group(0))):
            return found
    return None


def _command(line, number, column, kind, add, privileged, has_secrets, reads_status, safe_inputs=frozenset()):
    full = line[column:]
    value = _expression(full, safe_inputs)
    text = shell_code(full) if kind == "run" else full
    untrusted = UNTRUSTED_RE.search(text)
    if value:
        add("input_injection", number, value.group(0)[:200], kind=kind, span=(column + value.start(), column + value.end()))
    elif kind == "script" and untrusted:
        add("input_injection", number, untrusted.group(0)[:200], kind=kind, span=(column + untrusted.start(), column + untrusted.end()))
    written = ENV_FILE_RE.search(text)
    if written and re.search(r">|\btee\b|Out-File|Add-Content", text) and (untrusted or value or privileged):
        add("env_file_write", number, written.group(1), kind="untrusted" if untrusted or value else "privileged", severity=None if untrusted or value else "info")
    agent = AGENT_FILE_RE.search(text)
    agent = agent.group(1) if agent else written_agent_file(text)
    if agent:
        add("agent_surface", number, agent, kind="agent_config")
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
    text = re.sub(r"\bcorepack\s[^;&|]*", "", text)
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
            raw = lines[index]
            running = program.get(index, ("",))[0] == "run"
            line = shell_code(raw) if running and not (KEY_RE.match(raw) and KEY_RE.match(raw).start(4) == program[index][1]) else code(raw)
            if level is None and line.strip():
                level = len(raw) - len(raw.lstrip())      # the column of what the job holds: an `environment:` further in is a key of something else
            match = KEY_RE.match(line)
            if match and match.group(3) == "environment":
                environment = environment or len(match.group(1)) == level
            secrets = secrets or "secrets." in line
            uses = USES_RE.match(line)
            name_of = uses.group(1).split("@", 1)[0].lower() if uses else ""
            found = name_of in PUBLISH_ACTIONS
            if name_of in PUBLISH_PUSH_ACTIONS:
                found = any(re.match(r"\s*push\s*:\s*['\"]?(?:true|\$\{\{)", item) for item in step_of(lines, index))
            if running:
                found = found or any(PUBLISH_RE.search(part) and "--dry-run" not in part for part in re.split(r"[;&|]", line))
                builds = builds or bool(BUILD_RE.search(line))
            if found and not publishes:
                publishes = index + 1
        if not publishes:
            continue
        if not environment:
            add("publish_job", publishes, name, kind="no_environment")
        elif builds and secrets:
            add("publish_job", publishes, name, kind="builds_too", severity="info")
