#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A small linter for the workflow files of a repository (`.github/workflows/*.yml`), to run BEFORE you push. Read-only and local: it opens files, nothing else.

  py -3 bin/lint_workflows.py [PATH ...] [--use-settings] [--remote OWNER/REPO ... [--anon]] [--check-actions] [--inactive-years N] [--details] [--json] [--fail-on info|warn|bad] [--lang CODE]

With no PATH it looks at `.github/workflows` of the current folder. A PATH is a workflow file or a folder that holds them (or a repository root). `--remote OWNER/REPO` reads the workflow
files of a repository from GitHub through `gh` instead (no clone; one call for the list and one for each file) and says why when it cannot (SSO not authorised, no access). With `--anon` (and
`lint.anonymous_public` on, off by default) a PUBLIC repository is read with no credential at all: the files come from raw.githubusercontent.com, which spends no allowance of your token; a private
or missing repository says "not found".

Rules (each one can be switched off and given another severity in actions_monitor.json, `lint.rules.<rule>`):

  unpinned_uses      `uses:` of an action or reusable workflow that is not pinned to a full commit SHA (a tag or branch can be moved by its owner)
  permissions        no `permissions:` block (the token gets the default, broader permissions) or `write-all`
  secrets_in_clear   what looks like a token, key or password written in the file instead of coming from `secrets.*`. Only a value that LOOKS real is serious (a known token format, or
                     a long string with the entropy of a key); a readable filler (`placeholder`, `dummy`, `changeme`, `ci`...) is only information and any other value is a warning
  injection          a text controlled by someone else (`github.event.*.title`, `body`, `head_ref`...) pasted into a `run:` script
  pr_target          `pull_request_target` together with a checkout of the pull request's code (it runs untrusted code with the repository's permissions)

Optional rules (off until `lint.rules.<rule>.enabled` is true):

  no_timeout         a job without `timeout-minutes` (a stuck job runs for six hours; a call of a reusable workflow carries the limit of the called one)
  secrets_inherit    `secrets: inherit` in a call of a reusable workflow (the called workflow receives every secret of the caller)
  own_action_main    a `uses:` of an action of your own account that follows a branch (`@main`, `@master`) instead of a tag or a commit
  permissions_top    no `permissions:` block at the top of the file even though the jobs have their own (a job added later would get the broader default token)
  archived_action    an action (or reusable workflow) of GitHub whose repository is ARCHIVED and, if `lint.maintenance.inactive` is on, one with no push for `lint.maintenance.inactive_years` years (2). It
                     only informs (always `info`, it never makes the linter fail), asks GitHub once per action (`--check-actions` here; the monitor reads it through its own allowance, with a cache),
                     and says so, instead of judging, when GitHub cannot be reached

  container_input_name  an action of your own that runs in a container (`runs.using: docker`) and declares an input with a hyphen (`fail-on-findings`): GitHub hands it to the program as
                     `INPUT_FAIL-ON-FINDINGS`, hyphens kept, so a script that reads `INPUT_FAIL_ON_FINDINGS` never sees the value (a mode that "warns only" silently stops working). It reads the
                     `action.yml` at the root of the folder and the entrypoint scripts next to it; it also names the shell form `$INPUT_FAIL-ON-FINDINGS`, which the shell cuts at the hyphen

Attack rules, all optional (`security/lint_attack.py`; what each one finds and how to fix it is in docs/CONSOLE_TOOLS.md and in `--details`):

  hidden_unicode self_hosted_fork cache_poisoning fork_artifact unsafe_pr_checkout bot_condition input_injection env_file_write agent_surface checkout_credentials static_cloud_key
  github_app_scope secret_in_command secret_build_arg context_dump debug_access publish_job pipe_to_shell unpinned_image unlocked_install masked_failure

Flow rules, all optional too (`security/lint_flow.py`):

  write_unused static_publish_credential unmasked_secret obfuscated_code with_injection privilege_escalation secret_egress fork_code_with_secrets moving_pr_ref
  no_concurrency deprecated_runner_syntax adhoc_install tainted_output build_of_fork_code mutable_remote_code unsigned_release app_key_in_pr sha_without_version broad_trigger

Validity rules, all optional too (`security/lint_validity.py`):

  unknown_needs unknown_step_ref duplicate_step_id invalid_cron outdated_action typosquat_action

Identity rules, optional too (`security/lint_identity.py`): oidc_identity; `--oidc-inventory` lists the jobs that take cloud credentials by OIDC and the subject that the trust policy has to accept.

Actions that send data about the run to a service of their maker, optional too (`security/lint_phone.py`, a table of known cases): phone_home_action

Hygiene rules, all optional too (`security/lint_hygiene.py`):

  false_green artifact_retention image_registry bot_automerge moving_tag tag_pin compromised_action

Rules that read the log of a run, only from the command line, with `--use-settings --log FILE` (`security/lint_runlog.py`; no network): executed_sha mutable_ref_moved (this one also needs `--ledger FILE` or `lint.ledger_file`) unresolved_action (asks GitHub only when it may, with the same limit of calls) oidc_exchange

The lockfile of the workflows (`.github/workflows.lock.json`, format in the guide), only when a local folder is linted: workflow_lockfile (asks GitHub only for the numbers of the repositories, with the same limit); `--make-lock PATH` prints one

Rules that ask GitHub, only from the command line (`security/lint_online.py`, at most `lint.online.max_calls` calls): advisory_action composite_action fresh_action missing_action

About other files of the repository, only when a local folder is linted (`security/lint_repo.py`): workflow_owners evil_merge dependabot_cooldown self_repository sts_policy versioned_binary lockfile_integrity package_registry package_lifecycle package_cooldown

`unpinned_uses` tells an action of your own account (`lint.own_owners`, plus `github_owner`) from one of a third party in the `kind` of the finding; `lint.unpinned_own` can lower the own ones to
information (`info`) or leave them out (`ignore`); the default (`same`) treats them like the rest.

A finding can be silenced where it is, with a comment on the same line or on the line before: `# monitor-lint: ignore secrets_in_clear because it is a filler for docker compose config`
(a rule name, or `all`). The monitor also reads `lint.ignore` (patterns `repository:file:rule`, with `*`). The VALUE of a suspected secret is never printed or stored: a finding names the
line, the variable and the kind of pattern only.

The reading is textual (there is no YAML parser on purpose); a line it cannot understand is skipped, never guessed. Exit code: 0 when nothing reaches --fail-on (default `bad`), 1 otherwise.
"""
import argparse
import fnmatch
import json
import math
import os
import re
import sys
from pathlib import Path

from github_actions_monitor import i18n  # noqa: E402
from github_actions_monitor.integrations import action_health, action_refs, external_linters, image_digests  # noqa: E402
from github_actions_monitor.util import paths  # noqa: E402
from github_actions_monitor.security import lint_cap  # noqa: E402
from github_actions_monitor.security import config_guard, lint_attack, lint_context, lint_expr, lint_images, lint_places, lint_flow, lint_model, lint_policy, lint_project, lint_reach, lint_registry, lint_schema, lint_scripts, lint_supply, lint_uses, lint_validity  # noqa: E402
from github_actions_monitor.integrations import action_health  # noqa: E402
from github_actions_monitor.security import lint_attack, lint_flow, lint_hygiene, lint_identity, lint_lock, lint_model, lint_online, lint_phone, lint_policy, lint_registry, lint_repo, lint_runlog, lint_validity  # noqa: E402
from github_actions_monitor.security import lint_attack, lint_baseline, lint_catalog, lint_collect, lint_context, lint_custom, lint_decision, lint_exempt, lint_flow, lint_groups, lint_ignore, lint_model, lint_output, lint_policy, lint_registry, lint_run, lint_safe, lint_select, lint_validity, safe_programs  # noqa: E402

SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)")
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)")      # no two neighbouring `\s*`: on a line of thousands of spaces they took seconds
SEVERITIES = ("info", "warn", "bad")
EXIT_NOT_READ = 2      # `--remote` could not read a repository (or its name is not OWNER/REPO): never "clean"
RULES, DEFAULT_SEVERITY, OPTIONAL = lint_registry.NAMES, lint_registry.DEFAULT_SEVERITY, lint_registry.OPTIONAL      # the registry (security/lint_registry.py) is the one source of truth
OWN_MODES = ("same", "info", "ignore")
OWNER_RE = re.compile(r"^[A-Za-z0-9-]{1,39}\Z")
MOVING_REFS = ("main", "master", "develop", "dev", "trunk", "head")
LEAK_SHAPES = [
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")), ("github_fine_grained_token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}\b")), ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")), ("slack_token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")), ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
]
ASSIGN_RE = re.compile(r"""(?i)\b([\w-]*(?:password|passwd|secret|token|api[_-]?key)[\w-]*)\s*[:=]\s*['"]?([A-Za-z0-9/+_.=-]{8,})['"]?\s*(?:#.*)?$""")
FILLER = ("placeholder", "dummy", "example", "changeme", "change-me", "change_me", "fake", "sample", "not-a-real", "notreal", "redacted", "todo", "xxx", "test", "local", "demo", "nothing", "your-", "your_", "ci-", "-ci", "_ci",
          "value", "secret-here", "insert", "replace", "ignored", "unused", "empty", "none")
IGNORE_RE = re.compile(r"#\s*monitor-lint:\s*ignore\s+([a-z_]+)")
IGNORE_FILE_RE = re.compile(r"^\s*#\s*monitor-lint:\s*ignore-file\s+([a-z_]+)")      # a comment line of its own: the rule is silent in the whole file
IGNORE_PATTERN_RE = re.compile(r"^[A-Za-z0-9._*-]{1,100}:[A-Za-z0-9._*/-]{1,100}:[a-z_*]{1,30}\Z")
ORDER = {"info": 0, "warn": 1, "bad": 2}
SOURCES = ("clone", "auto", "sparse")      # where the monitor reads the workflow files: the local clones only (default), the clones and, for the repositories without one, the API of GitHub, or a sparse clone
API_DEFAULTS = {"refresh_seconds": 21600, "max_calls_per_tick": 20, "max_files_per_repo": 40}
API_RANGES = {"refresh_seconds": (600, 604800), "max_calls_per_tick": (1, 200), "max_files_per_repo": (1, 100)}
SPARSE_DEFAULTS = {"refresh_seconds": 21600, "max_repos_per_tick": 2}
SPARSE_RANGES = {"refresh_seconds": (600, 604800), "max_repos_per_tick": (1, 20)}


def entropy(text):
    """Shannon entropy in bits per character."""
    if not text:
        return 0.0
    counts = {c: text.count(c) for c in set(text)}
    return -sum(n / len(text) * math.log2(n / len(text)) for n in counts.values())


def classify_value(value):
    """"filler" (a readable stand-in), "real" (it looks like a key) or "unknown". The value itself is only read here, never returned."""
    low = value.lower()
    if value.startswith(("$", "{")) or not value:
        return "reference"
    if any(word in low for word in FILLER):
        return "filler"
    if len(value) >= 20 and entropy(value) >= 3.5 and any(c.isdigit() for c in value) and any(c.isalpha() for c in value):
        return "real"
    if len(value) < 24 and entropy(value) < 3.0:
        return "filler"
    return "unknown"
UNTRUSTED = re.compile(r"\$\{\{\s*" + lint_attack.UNTRUSTED_CONTEXTS + r"\s*(?:\}\}|\|\|)")      # the value itself (or with a fallback), not a comparison of it
CHECKOUT_REF_RE = re.compile(r"(?:^\s*|[{,]\s*)[\"']?ref[\"']?\s*:.{0,200}?(?:github\.head_ref|github\.event\.pull_request\.head\.|github\.event\.pull_request\.merge_commit_sha|refs/pull/)")
FETCH_PR_RE = re.compile(r"\bgh\s+pr\s+checkout\b|\bgit\b[^;&|\n]{0,100}?\b(?:fetch|pull)\b[^;&|\n]{0,200}?\bpull/[^;&|\n]{1,120}?/(?:head|merge)\b")


LIST_KEYS = ("allowed_registries", "moving_tags", "tag_required", "allowed_binaries", "compromised_actions", "phone_home_allowed", "phone_home_actions", "phone_home_mirrors", "cloud_trust_owners")      # lists of `lint` that some rules read


ASK_RULES = ("unresolved_action", "workflow_lockfile")      # rules of the logs that may also ask GitHub, with the same limit of calls

ONLINE_RANGES = {"max_calls": (1, 500), "cooldown_days": (1, 365)}      # `lint.online`
def _on(user, key):
    block = user.get(key)
    return isinstance(block, dict) and block.get("enabled") is True


def settings(config):
    """`lint` of the configuration: {"enabled", "refresh_seconds", "rules": {rule: {"enabled", "severity"}}}, merged over the defaults."""
    out = {"enabled": True, "refresh_seconds": 3600, "in_report": True, "ignore": [], "rules": {r: {"enabled": r not in OPTIONAL, "severity": DEFAULT_SEVERITY[r]} for r in RULES},
           "source": "clone", "api": dict(API_DEFAULTS), "sparse": dict(SPARSE_DEFAULTS), "maintenance": action_health.settings(None)}
    out["rules"]["_own"] = {"owners": [], "unpinned": "same"}      # not a rule: who counts as "own" and what to do with an own action that is not pinned
    if config is not None:
        from github_actions_monitor.app import toolconfig
        mine = toolconfig.github_owner(config)
        if mine:
            out["rules"]["_own"]["owners"].append(mine.lower())
    out["policy"] = {"state": "off", "errors": []}
    out["ignore_errors"] = []
    user = (config or {}).get("lint")
    if not isinstance(user, dict):
        return out
    out["rules"]["_actions"] = lint_supply.lists(user.get("actions"))      # not a rule: the lists of forbidden_action
    out["rules"]["_exposure"] = isinstance(user.get("exposure"), dict) and user["exposure"].get("enabled") is True
    branches = user.get("branches") if isinstance(user.get("branches"), dict) else {}
    most = branches.get("max")
    most = most if isinstance(most, int) and not isinstance(most, bool) and 1 <= most <= 20 else 5
    out["rules"]["_branches"] = most if branches.get("enabled") is True else 0
    if user.get("source") in SOURCES:
        out["source"] = user["source"]
    for block, defaults, ranges in (("api", API_DEFAULTS, API_RANGES), ("sparse", SPARSE_DEFAULTS, SPARSE_RANGES)):
        given = user.get(block)
        for key in defaults if isinstance(given, dict) else ():
            value = given.get(key)
            if isinstance(value, int) and not isinstance(value, bool) and ranges[key][0] <= value <= ranges[key][1]:
                out[block][key] = value
    out["maintenance"] = action_health.settings(user.get("maintenance"))
    if _on(user, "evaluate"):
        out["rules"]["_evaluate"] = True
    if _on(user, "simulate"):
        out["rules"]["_simulate"] = True
    if _on(user, "local_actions"):
        out["rules"]["_local_actions"] = True
    if _on(user, "actions_table"):
        out["rules"]["_actions"] = lint_validity.user_table(paths.folder("config") / "lint_actions.json")
    if _on(user, "scripts"):
        out["rules"]["_scripts"] = True
    if isinstance(user.get("own_owners"), list):
        out["rules"]["_own"]["owners"] += [x.lower() for x in user["own_owners"] if isinstance(x, str) and OWNER_RE.match(x)]
    if user.get("unpinned_own") in OWN_MODES:
        out["rules"]["_own"]["unpinned"] = user["unpinned_own"]
    if isinstance(user.get("lock_max_age_days"), int) and not isinstance(user.get("lock_max_age_days"), bool) and 1 <= user["lock_max_age_days"] <= 1000:
        out["rules"].setdefault("_options", {})["lock_max_age_days"] = user["lock_max_age_days"]
    if isinstance(user.get("immutable_release_ok"), bool):
        out["rules"].setdefault("_options", {})["immutable_release_ok"] = user["immutable_release_ok"]
    if isinstance(user.get("ledger_file"), str) and 0 < len(user["ledger_file"].strip()) <= 260:
        out["rules"].setdefault("_options", {})["ledger_file"] = user["ledger_file"].strip()
    for key in LIST_KEYS:
        if isinstance(user.get(key), list):
            out["rules"].setdefault("_lists", {})[key] = [x.strip() for x in user[key][:200] if isinstance(x, str) and 0 < len(x.strip()) <= 300]
    given = user.get("online")
    for key, (low, high) in ONLINE_RANGES.items():
        value = given.get(key) if isinstance(given, dict) else None
        if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
            out["rules"].setdefault("_limits", {})[key] = value
    if isinstance(user.get("ignore"), list):
        good = lambda x: isinstance(x, str) and bool(IGNORE_PATTERN_RE.match(x))      # noqa: E731
        lint_safe.safety_list(user["ignore"], good, "lint.ignore", out["ignore_errors"])      # a mistake is said; the good entries still apply (an exemption less, never one more)
        out["ignore"] = [x for x in user["ignore"] if good(x)]
    elif user.get("ignore") is not None:
        out["ignore_errors"].append("lint.ignore: not a list")
    if isinstance(user.get("enabled"), bool):
        out["enabled"] = user["enabled"]
    if isinstance(user.get("in_report"), bool):
        out["in_report"] = user["in_report"]
    if isinstance(user.get("refresh_seconds"), int) and not isinstance(user.get("refresh_seconds"), bool) and 60 <= user["refresh_seconds"] <= 86400:
        out["refresh_seconds"] = user["refresh_seconds"]
    rules = user.get("rules")
    if isinstance(rules, dict):
        for rule in RULES:
            item = rules.get(rule)
            if isinstance(item, dict):
                if isinstance(item.get("enabled"), bool):
                    out["rules"][rule]["enabled"] = item["enabled"]
                if item.get("severity") in SEVERITIES and rule != "archived_action":      # that one only informs, whatever the file says
                    out["rules"][rule]["severity"] = item["severity"]
    if lint_policy.enabled(config):      # last: the policy file has the final word over the single switches above
        policy = lint_policy.load()
        out["policy"] = {"state": policy["state"], "errors": policy["errors"]}
        if policy["state"] == "ok":
            lint_policy.apply(out["rules"], policy["data"])
    return out


MAX_TEXT = 1_048_576      # characters of one workflow file that are read (a real one is a few kilobytes; a hostile one with anchors that expand or one endless line is cut here, never expanded)
MAX_LINES = 20000
MAX_LINE = 4000


def bounded(text):
    """The lines of a workflow file within the limits above. The linter never parses YAML (so an anchor or an alias is just text and nothing expands); the limits also keep the regular expressions short."""
    lines = str(text)[:MAX_TEXT].replace("\r\n", "\n").split("\n")[:MAX_LINES]
    return [line[:MAX_LINE] for line in lines]


def lint_text(text, name="workflow.yml", rules=None, maintenance=None, cut=None):
    """The findings of one workflow file, each in the shape of `security/lint_model.py`. `rules` = settings()["rules"] (all on when None). `maintenance` = an `action_health.Health` (or None): only
    then, and only when the rule `archived_action` is on, are the actions named by the file looked up for being archived or without activity. A file with more findings than
    `security/lint_cap.py` keeps is named in the list `cut`: what went over the limit was not judged."""
    rules = rules or settings(None)["rules"]
    lines = bounded(text)
    found = []
    cap = lint_cap.Cap()
    whole = {match.group(1) for line in lines for match in [IGNORE_FILE_RE.match(line)] if match}
    never = rules.get("_never") or ()

    def silenced(number, rule):
        if rule in never:      # no comment can silence it
            return False
        if whole & {rule, "all"}:
            return True
        for index in (number - 1, number - 2):      # the line itself and the one before
            if 0 <= index < len(lines):
                match = IGNORE_RE.search(lines[index])
                if match and match.group(1) in (rule, "all"):
                    return True
        return False

    def add(rule, line, detail="", severity=None, kind="", end_line=None, whole_file=False, span=None, observed=None, message=""):
        cfg = rules.get(rule) or {}
        if cfg.get("enabled", rule not in OPTIONAL) and not silenced(line, rule):
            base = DEFAULT_SEVERITY[rule] if lint_registry.RULES[rule]["fixed_severity"] else cfg.get("severity", DEFAULT_SEVERITY[rule])      # a rule that only informs never goes above it
            if severity and ORDER[severity] < ORDER[base]:
                base = severity      # a weaker class never gets more serious than the rule says, only less
            if not cap.room(rule, base):
                return
            text = "" if whole_file else lines[line - 1]
            secret_like = any(pattern.search(text) for _label, pattern in LEAK_SHAPES) or bool(ASSIGN_RE.search(text))
            found.append(lint_model.finding(name, line, rule, base, detail, kind, end_line, text, secret_like, span, observed, message))

    context = rules.get("_context") is True
    own_info = rules.get("_own") or {}
    own_owners, own_mode = set(own_info.get("owners") or ()), own_info.get("unpinned", "same")
    has_permissions = any(re.match(r"^permissions\s*:", l) for l in lines)
    has_job_permissions = any(re.match(r"^\s{2,}permissions\s*:", l) for l in lines)
    in_run = False
    run_indent = 0
    pr_target = "pull_request_target" in lint_attack.triggers(lines) or any(re.match(r"""^\s*(?:["']?on["']?\s*:\s*\[?.*)?pull_request_target\b""", l) or re.match(r"""^\s+["']?pull_request_target["']?\s*:""", l) for l in lines)
    checks_out_pr = pr_target and any(kind == "run" and FETCH_PR_RE.search(lines[index][column:]) for index, (kind, column) in lint_attack.commands(lines).items())
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#") or not stripped:
            continue
        uses = USES_RE.match(line)
        if uses:
            spec = uses.group(1)
            if not spec.startswith(("./", "docker://")) and "@" in spec and not SHA_RE.match(spec.split("@", 1)[1]):
                own = spec.split("/", 1)[0].lower() in own_owners
                if own and own_mode == "ignore":
                    pass
                else:
                    add("unpinned_uses", number, spec, severity="info" if (own and own_mode == "info") else None, kind="own" if own else "third_party", span=uses.span(1))
                if own and spec.split("@", 1)[1].lower() in MOVING_REFS:
                    add("own_action_main", number, spec, span=uses.span(1))
            if maintenance is not None and (rules.get("archived_action") or {}).get("enabled", False):
                verdict = maintenance.verdict(spec)
                if verdict:
                    add("archived_action", number, verdict[1], kind=verdict[0], span=uses.span(1))
            if maintenance is not None and not spec.startswith(("./", "docker://")):
                for rule, what, why in maintenance.refs.findings(spec, line, [r for r in action_refs.RULES if (rules.get(r) or {}).get("enabled", False)]):
                    add(rule, number, what, kind=why, span=uses.span(1))
            if spec.lower().startswith("actions/checkout") and pr_target and not checks_out_pr:
                checks_out_pr = any(CHECKOUT_REF_RE.search(lint_attack.code(item)) for item in lint_attack.step_of(lines, number - 1))
        if re.match(r"^\s*permissions\s*:\s*write-all\s*$", line):
            add("permissions", number, "write-all")
        if re.match(r"^\s*secrets\s*:\s*inherit\s*(?:#.*)?$", line):
            add("secrets_inherit", number, "")
        known, hit = next(((label, found_at) for label, pattern in LEAK_SHAPES for found_at in [pattern.search(line)] if found_at), (None, None))
        if known:
            add("secrets_in_clear", number, known, kind="known_pattern", span=hit.span())
        else:
            assign = ASSIGN_RE.search(line)
            if assign and "secrets." not in line and "${{" not in line:
                kind = classify_value(assign.group(2))
                if kind == "real":
                    add("secrets_in_clear", number, assign.group(1), kind="high_entropy", span=assign.span(1))
                elif kind == "unknown":
                    add("secrets_in_clear", number, assign.group(1), severity="warn", kind="unknown_value", span=assign.span(1))
                elif kind == "filler":
                    add("secrets_in_clear", number, assign.group(1), severity="info", kind="filler", span=assign.span(1))
        run = re.match(r"^(\s*(?:-\s*)?)run:\s*(\|[+-]?|>[+-]?)?\s*(.*)$", line)
        if run:
            in_run = True
            run_indent = len(run.group(1))
            inline = UNTRUSTED.search(line, run.start(3)) if run.group(3) else None
            if inline:
                add("injection", number, "", span=inline.span(), observed=inline.group(0))
        elif in_run:
            indent = len(line) - len(line.lstrip())
            if indent <= run_indent and stripped:
                in_run = False
            elif UNTRUSTED.search(line):
                inline = UNTRUSTED.search(line)
                add("injection", number, "", span=inline.span(), observed=inline.group(0))
    if not has_permissions and not has_job_permissions and any(re.match(r"^jobs\s*:", l) for l in lines):
        add("permissions", 1, "missing", whole_file=True)
    if pr_target and checks_out_pr:
        add("pr_target", 1, "", whole_file=True)
    if not has_permissions and has_job_permissions and any(re.match(r"^jobs\s*:", l) for l in lines):
        add("permissions_top", 1, "", whole_file=True)
    if (rules.get("no_timeout") or {}).get("enabled", False):
        for start, job in jobs_without_timeout(lines):
            add("no_timeout", start, job, end_line=block_end(lines, start))
    lint_attack.scan(lines, add, {rule for rule in lint_attack.RULES if (rules.get(rule) or {}).get("enabled", False)})
    lint_flow.scan(lines, add, {rule for rule in lint_flow.RULES if (rules.get(rule) or {}).get("enabled", False)})
    lint_hygiene.scan(lines, add, {rule for rule in lint_hygiene.RULES if (rules.get(rule) or {}).get("enabled", False)}, rules.get("_lists"))
    lint_identity.scan(lines, add, {rule for rule in lint_identity.RULES if (rules.get(rule) or {}).get("enabled", False)}, rules.get("_lists"))
    lint_phone.scan(lines, add, {rule for rule in lint_phone.RULES if (rules.get(rule) or {}).get("enabled", False)}, rules.get("_lists"))
    lint_online.scan(lines, add, {rule for rule in lint_online.RULES if (rules.get(rule) or {}).get("enabled", False)}, rules.get("_online"))
    lint_validity.scan(lines, add, {rule for rule in lint_validity.RULES if (rules.get(rule) or {}).get("enabled", False)}, rules.get("_actions"))
    lint_schema.scan(lines, add, {rule for rule in lint_schema.RULES if (rules.get(rule) or {}).get("enabled", False)})
    lint_places.scan(lines, add, {rule for rule in lint_places.RULES if (rules.get(rule) or {}).get("enabled", False)})
    lint_supply.scan(lines, add, {rule for rule in lint_supply.RULES if (rules.get(rule) or {}).get("enabled", False)}, rules.get("_actions"))
    if rules.get("_evaluate"):
        found = lint_expr.prune(found, lines)
    lint_reach.scan(lines, add, {rule for rule in lint_reach.RULES if (rules.get(rule) or {}).get("enabled", False)})
    if rules.get("_simulate"):
        found = lint_reach.behind_gates(found, lines)
    if maintenance is not None and any((rules.get(r) or {}).get("enabled", False) for r in image_digests.RULES):
        asked = [r for r in image_digests.RULES if (rules.get(r) or {}).get("enabled", False)]
        for number, image, span in lint_images.refs(lines):
            for rule, what, why in maintenance.images.findings(image, asked):
                add(rule, number, what, kind=why, span=span)
    if rules.get("_exposure"):
        by_exposure(found, lint_attack.triggers(lines))
    if (rules.get("custom") or {}).get("enabled", False) and rules.get("_custom"):
        lint_custom.scan(lines, add, rules["_custom"])
    if cap.full:
        lint_cap.mark(cut, name)
    if context:      # only when a report or a trigger class is asked for: the shape of a finding does not change otherwise
        kinds, digest = lint_context.classes(lint_context.events(lines)), lint_context.sha(text)
        found = [dict(f, triggers=kinds, text_sha=digest) for f in found]
    return lint_select.shown(lint_model.seal(found), rules.get("_show"), never)      # sealed first: a fingerprint never depends on what is shown


ANYONE_EVENTS = ("pull_request_target", "issues", "issue_comment", "discussion", "discussion_comment", "fork", "watch", "workflow_run")
LIMITED_EVENTS = ("pull_request", "pull_request_review", "pull_request_review_comment")
EXPOSED_CATEGORIES = ("injection", "triggers")


def exposure(events):
    """Who can start the workflow: "anyone", "pull_request" (a fork, without secrets) or "team" (only who can already write)."""
    if events.intersection(ANYONE_EVENTS):
        return "anyone"
    return "pull_request" if events.intersection(LIMITED_EVENTS) else "team"


def by_exposure(found, events):
    """`lint.exposure.enabled`: says who can reach each finding and, when only the team can, lowers by one step the severity of the rules about triggers and injection (it never raises one)."""
    who = exposure(events)
    for item in found:
        item["exposure"] = who
        if who == "team" and item["category"] in EXPOSED_CATEGORIES and ORDER[item["severity"]] > 0:
            item["severity"] = SEVERITIES[ORDER[item["severity"]] - 1]


def block_end(lines, start):
    """The last line (from 1) of the block that opens at line `start`: everything indented more than it, without the trailing blank lines and comments."""
    indent = len(lines[start - 1]) - len(lines[start - 1].lstrip())
    end = start
    for number in range(start + 1, len(lines) + 1):
        line = lines[number - 1]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if len(line) - len(line.lstrip()) <= indent:
            break
        end = number
    return end


def jobs_without_timeout(lines):
    """[(line, job name)] of the jobs of a workflow that have no `timeout-minutes` (a call of a reusable workflow has no steps of its own and is left out)."""
    jobs_at = next((i for i, line in enumerate(lines) if re.match(r"jobs\s*:\s*$", line)), None)
    if jobs_at is None:
        return []
    starts = [(i, m.group(1)) for i, line in enumerate(lines[jobs_at + 1:], jobs_at + 1) for m in [re.match(r"^  ([A-Za-z0-9_-]+)\s*:\s*$", line)] if m]
    out = []
    for index, (start, job) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        block = lines[start + 1:end]
        if any(re.match(r"^    uses\s*:", line) for line in block):
            continue
        if not any(re.match(r"^    timeout-minutes\s*:", line) for line in block):
            out.append((start + 1, job))
    return out


INPUT_DECL_RE = re.compile(r"^  ([A-Za-z0-9_-]+)\s*:\s*(?:#.*)?\Z")
ENV_READ_RE = re.compile(r"INPUT_([A-Za-z0-9_-]+)")
MAX_SCRIPTS = 8
MAX_SCRIPT = 65536


def declared_inputs(action_text):
    """Names of the inputs an `action.yml` declares (the keys under the top-level `inputs:`), and whether it runs in a container."""
    lines = bounded(action_text)
    names, in_inputs, docker = [], False, False
    for line in lines:
        if re.match(r"^inputs\s*:", line):
            in_inputs = True
            continue
        if in_inputs:
            if line.strip() and not line.startswith(" "):
                in_inputs = False
            else:
                match = INPUT_DECL_RE.match(line)
                if match:
                    names.append(match.group(1))
        if re.match(r"^\s+using\s*:\s*['\"]?docker['\"]?\s*(?:#.*)?$", line):
            docker = True
    return names, docker


def container_action_traps(action_text, scripts, name="action.yml"):
    """[(file, line, detail)]: for an action that runs in a container, every place where an entrypoint script reads an input with a hyphen the way GitHub does NOT write it. `scripts` = {file: text}."""
    names, docker = declared_inputs(action_text)
    if not docker:
        return []
    hyphenated = {n.upper(): n for n in names if "-" in n}
    found = []
    for file, text in sorted(scripts.items()):
        for number, line in enumerate(bounded(text), 1):
            for match in ENV_READ_RE.finditer(line):
                word = match.group(1).upper()
                if word in hyphenated:      # the form GitHub really writes: fine when read through env/printenv, a trap in the shell where the hyphen ends the name
                    if re.search(r"\$\{?INPUT_" + re.escape(match.group(1)), line):
                        found.append((file, number, hyphenated[word]))
                    continue
                for upper, real in hyphenated.items():
                    if word == upper.replace("-", "_"):      # the underscore form: GitHub never writes it
                        found.append((file, number, real))
    return found


def action_files(path):
    """(action.yml text, {script: text}) at the root of a folder, or None when there is no action there."""
    base = Path(path)
    if base.is_file():
        return None
    for name in ("action.yml", "action.yaml"):
        text = lint_repo.read(base, name, MAX_TEXT)      # a regular file inside the folder, read up to a limit
        if text is None:
            continue
        scripts = {}
        try:
            candidates = sorted(p for p in base.iterdir() if p.is_file() and (p.suffix in (".sh", ".py", ".bash") or p.name.lower().startswith("entrypoint")))
        except OSError:
            candidates = []
        for script in candidates[:MAX_SCRIPTS]:
            body = lint_repo.read(base, script.name, MAX_SCRIPT)
            if body is not None:
                scripts[script.name] = body
        return text, scripts
    return None


def workflow_files(path):
    path = Path(path)
    if path.is_file():
        return [path]
    base = path / ".github" / "workflows" if (path / ".github" / "workflows").is_dir() else path
    try:
        return sorted(p for p in base.iterdir() if p.is_file() and p.suffix in (".yml", ".yaml"))
    except OSError:
        return []


def files_inside(path):
    """(the workflow files that are regular files inside the folder that was asked for, the ones that leave it). A file named by the person is theirs to name."""
    files = workflow_files(path)
    if Path(path).is_file():
        return files, []
    inside = [f for f in files if lint_safe.inside(path, f.resolve()) is not None]
    return inside, [f for f in files if f not in inside]


def lint_path_status(path, rules=None, root=None, maintenance=None):
    """(findings, problems) of every workflow file under `path`; file names are shown relative to `root` when given. A file that cannot be read is skipped and named in `problems` as
    (file, reason): one bad file never stops the others and never reads as a clean one. A path that does not exist gives ([], [(path, "not_found")]), never a clean bill of health."""
    out, problems, cut = [], [], []
    if not Path(path).exists():
        return out, [(str(path), "not_found")]
    for file in workflow_files(path):
        if Path(path).is_dir() and lint_safe.inside(path, file.resolve()) is None:      # a link that leaves the folder that was asked for is not followed
            problems.append((str(file), "outside"))
            continue
        try:
            with open(file, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read(MAX_TEXT)
        except OSError as error:
            problems.append((str(file), type(error).__name__))
            continue
        label = str(file.relative_to(root)).replace("\\", "/") if root and Path(root) in file.parents else file.name
        out += lint_text(text, label, rules, maintenance, cut)
    base = repo_root(path, root)
    if base is not None and workflow_files(path):
        texts = {file.name: _read_inside(base, ".github/workflows/" + file.name) or "" for file in files_inside(path)[0]}
        out += lint_cap.trim(lint_project.scan(texts, lambda name: _read_inside(base, name), rules or settings(None)["rules"], (rules or {}).get("_with_reader")), cut)
    if base is not None and (rules or {}).get("_local_actions"):
        out += lint_project.composite_findings(texts, lambda name: _read_inside(base, name), lambda text, name: lint_text(text, name, rules, cut=cut))
    if base is not None and (rules or {}).get("_scripts"):
        under = sorted(p.relative_to(base).as_posix() for p in (base / ".github").rglob("*") if p.suffix in lint_scripts.SUFFIXES and p.is_file())[:lint_scripts.MAX_FILES]
        out += lint_scripts.scan(texts, lambda name: _read_inside(base, name), lambda text, name: lint_text(text, name, rules, cut=cut), under)
    if any(((rules or {}).get(tool) or {}).get("enabled", False) for tool in external_linters.RULES):
        extra, failed = external_linters.scan(files_inside(path)[0], rules, cut=cut)
        out += extra
        problems += [(tool, "not_run") for tool in failed]      # a tool that is on and did not run is never a clean file
    cfg = (rules or {}).get("container_input_name") or {}
    if cfg.get("enabled", False):      # optional: the action and its scripts are read only when the rule is on
        action = action_files(root or path)
        if action:
            traps = []
            for file, number, declared in container_action_traps(action[0], action[1]):
                traps.append(lint_model.finding(file, number, "container_input_name", cfg.get("severity", DEFAULT_SEVERITY["container_input_name"]), declared))
            out += lint_model.seal(traps)
    if ((rules or {}).get("dependabot_exec") or {}).get("enabled", False):
        out += lint_dependabot(_read_text(Path(root or path) / ".github" / "dependabot.yml"), rules, cut)
    out += repository_findings(root or path, rules, cut)
    return out, problems + [(name, "too_many") for name in cut]



def _read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read(MAX_TEXT)
    except OSError:
        return ""


def lint_dependabot(text, rules, cut=None):
    """The findings of `.github/dependabot.yml` (rule `dependabot_exec`)."""
    lines, found = bounded(text or ""), []
    severity = (rules.get("dependabot_exec") or {}).get("severity", DEFAULT_SEVERITY["dependabot_exec"])

    def add(rule, line, detail=""):
        found.append(lint_model.finding(".github/dependabot.yml", line, rule, severity, detail, text=lines[line - 1]))

    lint_supply.dependabot_findings(lines, add)
    return lint_model.seal(lint_cap.trim(found, cut))


def repository_findings(root, rules, cut=None):
    """The findings of the rules about files that are not workflows, for a local folder; nothing is read when none of them is on."""
    wanted = {rule for rule in lint_repo.RULES if ((rules or {}).get(rule) or {}).get("enabled", False)}
    if not wanted or Path(root).is_file():
        return []
    found = []

    def add(rule, file, line, detail="", kind=""):
        found.append(lint_model.finding(file, line, rule, rules[rule].get("severity", DEFAULT_SEVERITY[rule]), detail, kind))

    lint_repo.scan(root, add, wanted, rules.get("_lists"), rules.get("_online"), rules.get("_options"))
    return lint_model.seal(lint_cap.trim(found, cut))
def repo_root(path, root=None):
    """The folder of the repository a linted path belongs to, or None when it cannot be told."""
    if root:
        return Path(root)
    path = Path(path).resolve()
    for folder in (path, *path.parents):
        if (folder / ".github").is_dir() or (folder / ".git").exists():
            return folder
    return None


def _read_inside(base, name):
    """The text of a file of the repository, or None; a path (or a link) that leaves the folder is never read."""
    try:
        target = (base / name).resolve()
        target.relative_to(base.resolve())
        with open(target, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read(MAX_TEXT)
    except (OSError, ValueError):
        return None


def lint_path(path, rules=None, root=None, maintenance=None):
    """The findings of every workflow file under `path` (see lint_path_status for the files that could not be read)."""
    return lint_path_status(path, rules, root, maintenance)[0]


def ignored(repo, finding, patterns):
    """True when a `lint.ignore` pattern (`repository:file:rule`, with `*`) matches the finding."""
    names = {finding["file"], finding["file"].rsplit("/", 1)[-1]}      # the path inside the repository or just the file name
    return any(fnmatch.fnmatchcase(f"{repo}:{name}:{finding['rule']}", pattern) for name in names for pattern in patterns or ())


def scan_clones(workspace_root, repos, rules=None, ignore=None, maintenance=None, cut=None):
    """{repo: [findings]} for the repositories that have a clone with workflows, read from the default branch of the remote that the clone knows (`git show`, no fetch, no network) and, when it has
    none, from the working tree. `ignore` = the patterns of lint.ignore. `cut` (a list) receives `repository/file` of every file with more findings than are kept."""
    from github_actions_monitor.delivery import mainsource
    result = {}
    for repo in repos:
        clone = Path(workspace_root) / repo
        if not (clone / ".github" / "workflows").is_dir() and not (clone / ".git").exists():
            continue
        texts, _note = mainsource.workflow_texts(clone)      # the default branch of the remote, not the working tree: a clone on an old branch is judged by what main says
        found = _lint_repo(repo, texts, rules, ignore, maintenance, lambda name, at=clone: mainsource.read_file(at, name)[0], cut)
        if ((lint_policy.rules_for(rules, repo) or {}).get("dependabot_exec") or {}).get("enabled", False):
            many = []
            more = lint_dependabot(mainsource.read_file(clone, ".github/dependabot.yml")[0], rules, many)
            for name in many:
                lint_cap.mark(cut, f"{repo}/{name}")
            found += [f for f in more if not ignored(repo, f, ignore) and not lint_policy.exempted(rules, repo, f)]
        if (rules or {}).get("_branches"):
            for branch, other in mainsource.branch_workflow_texts(clone, rules["_branches"], texts):
                more = _lint_repo(repo, other, rules, ignore, maintenance, cut=cut)
                found += [{**f, "branch": branch, "file": f"{branch}:{f['file']}"} for f in more]
        if found:
            result[repo] = found
    return result


def _lint_repo(repo, texts, rules, ignore, maintenance, read=None, cut=None):
    """The findings of the files of one repository, with what the policy says about it and without what it or `lint.ignore` exempts."""
    mine = lint_policy.rules_for(rules, repo)
    never = (mine or {}).get("_never") or ()
    many = []
    found = [f for name in sorted(texts) for f in lint_text(texts[name], ".github/workflows/" + name, mine, maintenance, many)]
    if read is not None and texts:
        found += lint_cap.trim(lint_project.scan(texts, read, mine or settings(None)["rules"]), many)
    if read is not None and (mine or {}).get("_local_actions"):
        found += lint_project.composite_findings(texts, read, lambda text, name: lint_text(text, name, mine, cut=many))
    if read is not None and (mine or {}).get("_scripts"):
        found += lint_scripts.scan(texts, read, lambda text, name: lint_text(text, name, mine, cut=many))
    for name in many:      # marked before anything is exempted
        lint_cap.mark(cut, f"{repo}/{name}")
    return [f for f in found if f["rule"] in never or (not ignored(repo, f, ignore) and not lint_policy.exempted(mine, repo, f))]


def lint_remote(reader, repos, rules=None, ignore=None, maintenance=None, cut=None):
    """{repo: [findings]} for the repositories whose workflow files were read without a clone (`remote_workflows.Reader`). Same rules and same `ignore` as `scan_clones`; no network here."""
    result = {}
    for repo in repos:
        found = _lint_repo(repo, reader.texts(repo), rules, ignore, maintenance, cut=cut)
        if found:
            result[repo] = found
    return result


def lint_remote_status(name, read=None, anon=False, config=None, maintenance=None, rules=None):
    """`(findings, failure)` for `OWNER/REPO` read through the API of GitHub (no clone). `failure` is None when the repository was read, otherwise the reason why it was not (the name is not OWNER/REPO, the
    repository does not exist or the token cannot see it, SSO not authorised, no network...). Each failure is printed on the standard error. "Not read" is never the same as "read and clean"."""
    from github_actions_monitor.integrations import remote_workflows
    owner, _, repo = str(name).partition("/")
    if not (remote_workflows.NAME_RE.match(owner) and remote_workflows.NAME_RE.match(repo)):
        print(i18n.t("lint.remote_bad_name", name=str(name)[:80]), file=sys.stderr)
        return [], "bad_name"
    if anon:      # without any credential, public repositories only: the files come from raw.githubusercontent.com (lint.anonymous_public, off by default)
        from github_actions_monitor.app import updatecheck
        problem = "anon_off" if not anonymous_allowed(config) else "airgapped" if updatecheck.settings(config)["airgapped"] else ""
        if problem:
            print(i18n.t("lint.remote_failed", name=f"{owner}/{repo}", reason=i18n.t("lint.reason." + problem)), file=sys.stderr)
            return [], problem
        read = read or remote_workflows.anonymous_reader()
    read = read or remote_workflows.gh_read
    reader = remote_workflows.Reader(read, lambda: owner)
    reader.refresh(repo, 400, 100)
    state = reader.state(repo) or {}
    reason = state.get("reason", "error") if state.get("state") == "not_evaluable" else ""
    if not reason and not (reader.texts(repo) or {}):
        try:      # no workflow folder: a repository without workflows, or a repository that is not there for this token
            read(f"repos/{owner}/{repo}")
        except Exception as error:      # noqa: BLE001 - the answer is the reason, never a traceback
            reason = remote_workflows.reason_of(error)
    if reason:
        print(i18n.t("lint.remote_failed", name=f"{owner}/{repo}", reason=i18n.t("lint.reason." + reason)), file=sys.stderr)
        return [], reason
    cut = []
    found = lint_remote(reader, [repo], rules=rules, maintenance=maintenance, cut=cut).get(repo, [])
    if cut:
        print(i18n.t("lint.remote_failed", name=f"{owner}/{repo}", reason=i18n.t("lint.reason.too_many")), file=sys.stderr)
        return found, "too_many"
    return found, None


def anonymous_allowed(config):
    """`lint.anonymous_public` (off by default): true only when the person switched the anonymous read of public repositories on."""
    block = (config or {}).get("lint") if isinstance((config or {}).get("lint"), dict) else {}
    return block.get("anonymous_public") is True


def make_lock(path, logs, resolve):
    """Prints the lockfile of the workflows under `path` (`security/lint_lock.py`) and says how many references it could not lock (a commit comes from the reference itself, from a log or, with `resolve`, from GitHub)."""
    if not (Path(path) / ".github" / "workflows").is_dir():
        print(i18n.t("lint.path_unread", name=str(path), reason=i18n.t("lint.reason.not_found")), file=sys.stderr)
        return EXIT_NOT_READ
    shas = {}
    for name in logs or []:
        text = ""
        try:
            with open(name, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read(lint_runlog.MAX_CHARS)
        except OSError:
            print(i18n.t("lint.path_unread", name=name, reason=i18n.t("lint.reason.error")), file=sys.stderr)
        for _number, spec, sha, _raw in lint_runlog.executed(lint_runlog.bounded(text)):
            shas.setdefault(spec.lower(), sha)
    online = None
    if resolve:
        from github_actions_monitor.app import toolconfig, updatecheck
        if updatecheck.settings(toolconfig.raw_config())["airgapped"]:
            print(i18n.t("lint.lock_airgapped"), file=sys.stderr)
        else:
            online = lint_online.Online(_gh_json)
    data, missing = lint_lock.make(path, shas, online)
    print(json.dumps(data, ensure_ascii=False, indent=1))
    if online is not None:
        print(i18n.t("lint.online_summary", calls=online.calls, unread=online.unread), file=sys.stderr)
    if missing:
        print(i18n.t("lint.lock_not_locked", n=len(missing), first=missing[0]), file=sys.stderr)
    return EXIT_NOT_READ if missing else 0


def oidc_inventory(paths):
    """Prints the jobs of the workflows under `paths` that sign in to a cloud with an OIDC token, as JSON: file, job, line, provider, environment and the subject that the trust policy has to accept."""
    out, unread = [], 0
    for path in paths:
        if not Path(path).exists():
            print(i18n.t("lint.path_unread", name=str(path), reason=i18n.t("lint.reason.not_found")), file=sys.stderr)
            unread += 1
            continue
        files, outside = files_inside(path)
        for file in outside:
            print(i18n.t("lint.path_unread", name=str(file), reason=i18n.t("lint.reason.error")), file=sys.stderr)
            unread += 1
        for file in files:
            try:
                with open(file, "r", encoding="utf-8", errors="replace") as handle:
                    lines = bounded(handle.read(MAX_TEXT))
            except OSError:
                print(i18n.t("lint.path_unread", name=str(file), reason=i18n.t("lint.reason.error")), file=sys.stderr)
                unread += 1
                continue
            out += [{"file": file.name, **item} for item in lint_identity.inventory(lines)]
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return EXIT_NOT_READ if unread else 0


def lint_log_file(name, rules, ledger=None):
    """`(findings, reason)` for one run log (a file, or `-` for the standard input). `reason` is None when it was read, otherwise why not; what is not read is never a clean log."""
    try:
        if name == "-":
            text = sys.stdin.read(lint_runlog.MAX_CHARS)
        else:
            with open(name, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read(lint_runlog.MAX_CHARS)
    except OSError as error:
        return [], "not_found" if isinstance(error, FileNotFoundError) else "error"
    cut = []
    found = lint_runlog.lint_log(text, "stdin" if name == "-" else Path(name).name, rules, ledger, cut)
    return found, "too_many" if cut else None


def lint_remote_name(name, read=None):
    """The findings of `OWNER/REPO` read through the API of GitHub (no clone): `[{"file", "line", "rule", "severity", "detail"}]`, file names as `.github/workflows/NAME`. A repository that cannot be
    read prints why on the standard error (SSO not authorised, no access...) and gives no findings; `lint_remote_status` also tells whether it was read."""
    return lint_remote_status(name, read)[0]


def summarize(by_repo):
    """{"findings": N, "repos": N, "bad": N, "warn": N, "info": N, "by_rule": {rule: N}, "top": [(repo, n)]} for the report."""
    counts = {"bad": 0, "warn": 0, "info": 0}
    by_rule = {}
    for items in by_repo.values():
        for item in items:
            counts[item["severity"]] += 1
            by_rule[item["rule"]] = by_rule.get(item["rule"], 0) + 1
    return {"findings": sum(counts.values()), "repos": len(by_repo), **counts, "by_rule": by_rule, "top": sorted(((r, len(v)) for r, v in by_repo.items()), key=lambda x: (-x[1], x[0]))[:5]}


def _gh_json(endpoint):
    """The JSON of one read of the API of GitHub through `gh` (raises when it cannot be read)."""
    from github_actions_monitor.integrations import remote_workflows
    return remote_workflows.gh_read(endpoint)


def details(finding):
    """The lines `--details` prints under a finding: the exact span, what the file says, what it should say, how sure the linter is and how to fix it."""
    where = f"{finding['line']}:{finding['col']}-{finding['end_line']}:{finding['end_col']}"
    lines = [f"{where}  {finding['category']}  {i18n.t('lint.confidence', level=finding['confidence'])}  {finding['fingerprint']}",
             i18n.t("lint.observed", text=lint_output.plain(finding["observed"] or "-")), i18n.t("lint.expected", text=lint_output.plain(finding["expected"])), i18n.t(lint_registry.fix_key(finding["rule"]))]
    if lint_output.link(finding):
        lines.append(i18n.t("lint.verify", url=lint_output.link(finding)))      # where a person checks the claim by themselves
    return lines


MAX_TOPIC_READS = 20


def repo_topics(name):
    """The topics of OWNER/REPO (one read); [] when they cannot be read, so the repository is NOT exempted."""
    from github_actions_monitor.integrations import remote_workflows
    owner, _, repo = str(name).partition("/")
    if not (remote_workflows.NAME_RE.match(owner) and remote_workflows.NAME_RE.match(repo)):
        return []
    try:
        names = _gh_json(f"repos/{owner}/{repo}/topics").get("names")
    except Exception:      # noqa: BLE001
        return []
    return names if isinstance(names, list) else []


def _say_maintenance(summary):
    """On the standard error, what the check of archived actions could and could not do (so a run with no network is never read as 'all actions are healthy')."""
    if summary["unread"] or summary["skipped"]:
        print(i18n.t("lint.maintenance_offline", n=summary["unread"] + summary["skipped"]), file=sys.stderr)
    print(i18n.t("lint.maintenance_summary", n=summary["checked"], archived=summary["archived"], inactive=summary["inactive"]), file=sys.stderr)


def show_questions(paths, as_json=False):
    """Prints who can start each job, whose content it takes and whether it runs (`security/lint_reach.questions`)."""
    rows = []
    for path in paths:
        files, outside = files_inside(path)
        for file in outside:
            print(i18n.t("lint.path_unread", name=str(file), reason=i18n.t("lint.reason.error")), file=sys.stderr)
        for file in files:
            try:
                with open(file, "r", encoding="utf-8", errors="replace") as handle:
                    rows += [{"file": file.name, **row} for row in lint_reach.questions(handle.read(MAX_TEXT))]
            except OSError as error:
                print(i18n.t("lint.path_unread", name=str(file), reason=type(error).__name__), file=sys.stderr)
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for row in rows:
            said = {key: "%s (%s)" % (row[key]["answer"], row[key]["certainty"]) for key in ("gate", "content", "runs")}
            print(row["file"] + ": " + i18n.t("lint.question_row", job=row["job"], line=row["line"], **said))
    return 0 if rows else EXIT_NOT_READ


def show_uses(paths, as_json=False):
    """Prints the record of every `uses:` of the workflow files and of the composite actions of the repository."""
    rows = []
    for path in paths:
        base = repo_root(path)
        files = [(".github/workflows/" + f.name, f) for f in files_inside(path)[0]]
        if base is not None:
            files += [(f.relative_to(base).as_posix(), f) for f in sorted(base.glob(".github/actions/*/action.y*ml")) + sorted(base.glob("action.y*ml"))]
        for label, file in files:
            if base is not None and lint_safe.inside(base, file.resolve()) is None:
                print(i18n.t("lint.path_unread", name=str(file), reason=i18n.t("lint.reason.error")), file=sys.stderr)
                continue
            try:
                with open(file, "r", encoding="utf-8", errors="replace") as handle:
                    rows += lint_uses.records(handle.read(MAX_TEXT), label)
            except OSError as error:
                print(i18n.t("lint.path_unread", name=str(file), reason=type(error).__name__), file=sys.stderr)
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for row in rows:
            print("%s:%d: %s %s %s %s" % (row["file"], row["line"], row["form"], row["uses"], row["ref_kind"], row["version_note"]))
    return 0 if rows else EXIT_NOT_READ


STARTUP_RULES = ("unknown_needs", "duplicate_step_id", "invalid_cron", "unknown_key", "invalid_matrix", "invalid_glob", "context_unavailable", "unknown_function", "reusable_call")


def startup_rules(rules=None):
    """The rules that explain a run GitHub did not start (STARTUP_FAILURE): every validity rule on, every other one off."""
    rules = dict(rules or settings(None)["rules"])
    for name in RULES:
        rules[name] = {**rules[name], "enabled": name in STARTUP_RULES}
    return rules


def strict_problems(config):
    """With `lint.strict_config.enabled`, the entries of the settings that are not applied; [] when it is off."""
    block = (config or {}).get("lint") if isinstance((config or {}).get("lint"), dict) else {}
    return config_guard.lint_problems(config, IGNORE_PATTERN_RE.match, OWNER_RE.match) if _on(block, "strict_config") else []


def rules_not_run(rules, online, health, paths):
    """The rules that are switched on but had nobody to ask: no reader of GitHub (isolated mode or no `--use-settings`), or no `--check-actions` for references and images."""
    on = lambda rule: ((rules or {}).get(rule) or {}).get("enabled") is True      # noqa: E731
    out = []
    if online is None:
        out += [r for r in lint_online.RULES if on(r)]
        if on("workflow_lockfile") and any((Path(p) / lint_lock.NAME).is_file() for p in paths):
            out.append("workflow_lockfile")
    if health is None:
        out += [r for r in action_refs.RULES + image_digests.RULES if on(r)]
    return out


def main(argv=None):
    i18n.cli_language()
    ap = argparse.ArgumentParser(description=i18n.t("lint.description"))
    ap.add_argument("paths", nargs="*", help=i18n.t("lint.help_paths"))
    ap.add_argument("--questions", action="store_true", help=i18n.t("lint.help_questions"))
    ap.add_argument("--check-with", action="store_true", help=i18n.t("lint.help_check_with"))
    ap.add_argument("--uses", action="store_true", help=i18n.t("lint.help_uses"))
    ap.add_argument("--startup", action="store_true", help=i18n.t("lint.help_startup"))
    ap.add_argument("--json", action="store_true", help=i18n.t("lint.help_json"))
    ap.add_argument("--details", action="store_true", help=i18n.t("lint.help_details"))
    ap.add_argument("--fail-on", choices=SEVERITIES, default="bad", help=i18n.t("lint.help_fail_on"))
    ap.add_argument("--remote", action="append", metavar="OWNER/REPO", help=i18n.t("lint.help_remote"))
    ap.add_argument("--anon", action="store_true", help=i18n.t("lint.help_anon"))
    ap.add_argument("--check-actions", action="store_true", help=i18n.t("lint.help_check_actions"))
    ap.add_argument("--inactive-years", type=int, metavar="N", default=None, help=i18n.t("lint.help_inactive_years"))
    ap.add_argument("--use-settings", action="store_true", help=i18n.t("lint.help_use_settings"))
    ap.add_argument("--sensitivity", choices=lint_select.SENSITIVITIES, help=i18n.t("lint.help_sensitivity"))
    ap.add_argument("--min-confidence", choices=lint_registry.CONFIDENCES, help=i18n.t("lint.help_min_confidence"))
    ap.add_argument("--ignore", action="append", metavar="FILE:RULE[:LINE[:COL]]", default=[], help=i18n.t("lint.help_ignore"))
    ap.add_argument("--exclude-path", action="append", metavar="GLOB", default=[], help=i18n.t("lint.help_exclude_path"))
    ap.add_argument("--exclude-message", action="append", metavar="REGEX", default=[], help=i18n.t("lint.help_exclude_message"))
    ap.add_argument("--baseline", metavar="FILE", help=i18n.t("lint.help_baseline"))
    ap.add_argument("--write-baseline", metavar="FILE", help=i18n.t("lint.help_write_baseline"))
    ap.add_argument("--never-suppress", action="append", metavar="RULE", choices=RULES, default=[], help=i18n.t("lint.help_never_suppress"))
    ap.add_argument("--preview-ignore", metavar="REPO:FILE:RULE", help=i18n.t("lint.help_preview_ignore"))
    ap.add_argument("--exempt-topic", action="append", metavar="TOPIC", default=[], help=i18n.t("lint.help_exempt_topic"))
    ap.add_argument("--group", action="append", choices=lint_groups.GROUPS, default=[], help=i18n.t("lint.help_group"))
    ap.add_argument("--skip-group", action="append", choices=lint_groups.GROUPS, default=[], help=i18n.t("lint.help_skip_group"))
    ap.add_argument("--breakdown", action="store_true", help=i18n.t("lint.help_breakdown"))
    ap.add_argument("--list-rules", action="store_true", help=i18n.t("lint.help_list_rules"))
    ap.add_argument("--select", action="append", metavar="RULE", choices=RULES, default=[], help=i18n.t("lint.help_select"))
    ap.add_argument("--repos-file", metavar="FILE", help=i18n.t("lint.help_repos_file"))
    ap.add_argument("--init", metavar="FILE", help=i18n.t("lint.help_init"))
    ap.add_argument("--format", choices=("text", "json", "github"), default="text", help=i18n.t("lint.help_format"))
    ap.add_argument("--template", metavar="TEXT", help=i18n.t("lint.help_template"))
    ap.add_argument("--policy-schema", action="store_true", help=i18n.t("lint.help_policy_schema"))
    ap.add_argument("--summary", action="store_true", help=i18n.t("lint.help_summary"))
    ap.add_argument("--changed-from", metavar="REF", help=i18n.t("lint.help_changed_from"))
    ap.add_argument("--root-aware", action="store_true", help=i18n.t("lint.help_root_aware"))
    ap.add_argument("--branches", action="append", metavar="REF", default=[], help=i18n.t("lint.help_branches"))
    ap.add_argument("--trigger-class", action="append", choices=tuple(lint_context.CLASSES), default=[], help=i18n.t("lint.help_trigger_class"))
    ap.add_argument("--report", metavar="FILE", help=i18n.t("lint.help_report"))
    ap.add_argument("--explain-diff", nargs=2, metavar=("OLD", "NEW"), help=i18n.t("lint.help_explain_diff"))
    ap.add_argument("--decision", action="store_true", help=i18n.t("lint.help_decision"))
    ap.add_argument("--advisory", action="store_true", help=i18n.t("lint.help_advisory"))
    ap.add_argument("--make-lock", metavar="PATH", help=i18n.t("lint.help_make_lock"))
    ap.add_argument("--resolve", action="store_true", help=i18n.t("lint.help_resolve"))
    ap.add_argument("--oidc-inventory", action="store_true", help=i18n.t("lint.help_oidc_inventory"))
    ap.add_argument("--log", action="append", metavar="FILE", help=i18n.t("lint.help_log"))
    ap.add_argument("--ledger", metavar="FILE", help=i18n.t("lint.help_ledger"))
    ap.add_argument("--lang", metavar="CODE", help=i18n.t("cli.help_lang"))
    args = ap.parse_args(argv)
    if sys.platform == "win32":      # the tools this run starts (git, gh, checkers) are never taken from the current folder, which is usually the repository being checked
        os.environ[safe_programs.NO_CURRENT_FOLDER] = "1"
    if args.lang:
        i18n.set_language(args.lang)
    if args.make_lock:      # prints a lockfile for the folder: from commits, from the logs given with --log and, only with --resolve, from GitHub with a limit of calls
        return make_lock(args.make_lock, args.log, args.resolve)
    if args.oidc_inventory:      # a list of what the files say, not a check: nothing is switched on and nothing is asked
        return oidc_inventory(args.paths or ["."])
    if args.questions:      # read-only and local: the three questions of every job, nothing is judged
        return show_questions(args.paths or ["."], args.json)
    if args.uses:
        return show_uses(args.paths or ["."], args.json)
    specs = [lint_ignore.parse(text) for text in args.ignore]
    wrong = [text for text, spec in zip(args.ignore, specs) if spec is None] + [text for text in args.exclude_message if lint_safe.regex_problem(text)]
    if wrong:      # a filter that is not understood never runs half
        print(i18n.t("lint.bad_filter", text=wrong[0][:80]), file=sys.stderr)
        return EXIT_NOT_READ
    if args.explain_diff:
        try:
            diff = lint_context.why(*(lint_context.load(p) for p in args.explain_diff))
        except (ValueError, KeyError, TypeError) as error:
            print(i18n.t("lint.bad_repos_file", name=" ".join(args.explain_diff), reason=str(error)[:80]), file=sys.stderr)
            return EXIT_NOT_READ
        for reason, detail in diff:
            print(f"{reason}: {detail}")
        print(i18n.t("lint.diff_summary", n=len(diff)))
        return 0
    if args.policy_schema:
        print(lint_output.policy_schema())
        return 0
    if args.list_rules:
        entries = lint_catalog.listing(i18n.t)
        if args.json:
            print(json.dumps(entries, ensure_ascii=False, indent=1))
        else:
            for e in entries:
                print(f"{e['rule']:<26} {e['category']:<13} {e['severity']:<5} {'-' if e['optional'] else '+'}  {e['title']}")
        return 0
    if args.repos_file:
        try:
            args.remote = (args.remote or []) + lint_catalog.repos_of(args.repos_file)
        except ValueError as error:
            print(i18n.t("lint.bad_repos_file", name=args.repos_file, reason=str(error)), file=sys.stderr)
            return EXIT_NOT_READ
    changed, skipped, calls, unread_branches = None, [], 0, 0
    if args.changed_from:
        try:
            changed = lint_run.changed_workflows((args.paths or ["."])[0], args.changed_from)
        except ValueError as error:
            print(i18n.t("lint.bad_ref", ref=args.changed_from[:80], reason=str(error)), file=sys.stderr)
            return EXIT_NOT_READ
    known = set()
    if args.baseline:
        try:
            known = lint_baseline.load(args.baseline)
        except ValueError as error:      # a baseline half understood would hide what it did not mean to
            print(i18n.t("lint.bad_baseline", name=args.baseline, reason=str(error)[:80]), file=sys.stderr)
            return EXIT_NOT_READ
    findings = []
    unread = 0
    health, rules, ignore = None, None, None
    if args.use_settings:      # asked on purpose: the optional rules and lists of actions_monitor.json
        from github_actions_monitor.app import toolconfig
        mine = settings(toolconfig.raw_config())
        rules, ignore = mine["rules"], mine["ignore"]
    if args.check_actions or args.inactive_years:      # the information rule about archived actions: asked on purpose, it reads GitHub through `gh`
        rules = rules or settings(None)["rules"]
        rules["archived_action"]["enabled"] = True
        health = action_health.Health(_gh_json, inactive=bool(args.inactive_years), inactive_years=min(10, max(1, args.inactive_years or 2)))
        health.begin(100)
    online, with_reader = None, None
    accept = bool(((rules or {}).get("_options") or {}).get("immutable_release_ok"))
    if rules and (accept or any((rules.get(rule) or {}).get("enabled") for rule in lint_online.RULES + ASK_RULES)):      # switched on in the settings and asked with --use-settings
        from github_actions_monitor.app import toolconfig, updatecheck
        if not updatecheck.settings(toolconfig.raw_config())["airgapped"]:
            limits = rules.get("_limits") or {}
            online = lint_online.Online(_gh_json, limits.get("max_calls", lint_online.MAX_CALLS), limits.get("cooldown_days", lint_online.COOLDOWN_DAYS))
            rules = dict(rules, _online=online)
    if args.check_with:      # asked on purpose: the action.yml of third-party actions is read through `gh`, capped, and kept when it is at a commit
        from github_actions_monitor.integrations import action_inputs
        rules = rules or settings(None)["rules"]
        rules["unknown_with"]["enabled"] = True
        with_reader = action_inputs.Reader(_gh_json)
        rules["_with_reader"] = with_reader.text
    if args.startup:
        rules = startup_rules(rules)
    from github_actions_monitor.app import toolconfig as _toolconfig
    wrong = strict_problems(_toolconfig.raw_config())
    for key, entry, why in wrong:
        print(i18n.t("lint.config_problem", key=key, entry=entry, why=why), file=sys.stderr)
    unread += len(wrong)      # a setting that is not applied never reads as a clean run
    if args.trigger_class or args.report:
        rules = rules or settings(None)["rules"]
        rules["_context"] = True
    if args.select or args.init:      # exactly the chosen rules; for a first policy, every rule
        rules = rules or settings(None)["rules"]
        for name in RULES:
            if args.select:
                rules[name]["enabled"] = name in args.select
            elif name not in external_linters.RULES:      # a rule that starts another program is only ever switched on by name (or in the settings)
                rules[name]["enabled"] = True
    paths = args.paths or ([] if args.remote or args.repos_file or args.log else ["."])
    if args.root_aware:      # from any folder inside a repository, its own workflows
        paths = [str((lint_collect.find_root(p) or Path(p)) if not workflow_files(p) else p) for p in paths]
    if args.branches:
        try:
            for text, refs, name in lint_collect.branch_texts(paths[0] if paths else ".", args.branches).values():      # the same text on several branches is judged once
                lines, cut = bounded(text), []
                for f in lint_text(text, name, rules, cut=cut):
                    findings.append(dict(f, branches=refs, alias_lines=lint_collect.alias_lines(lines, f)))
                for what in cut:
                    print(i18n.t("lint.path_unread", name=what, reason=i18n.t("lint.reason.too_many")), file=sys.stderr)
                    unread_branches += 1
        except ValueError as error:
            print(i18n.t("lint.bad_ref", ref=",".join(args.branches)[:80], reason=str(error)), file=sys.stderr)
            return EXIT_NOT_READ
    unread += unread_branches
    for path in paths:
        found, problems = lint_path_status(path, rules, None, health)
        findings += [f for f in found if not ignored(Path(path).resolve().name, f, ignore) and not lint_policy.exempted(rules, Path(path).resolve().name, f)]
        skipped += problems
        for name, reason in problems:      # a path that is not there, or a file that cannot be read, is said and is never a clean one
            print(i18n.t("lint.path_unread", name=name, reason=i18n.t("lint.reason." + (reason if reason in ("not_found", "too_many") else "error"))), file=sys.stderr)
            unread += 1
    ledger = None
    if (rules or {}).get("mutable_ref_moved", {}).get("enabled") and args.log:      # the ledger of the commits that mutable references had: the rule says nothing without it
        where = args.ledger or (rules.get("_options") or {}).get("ledger_file")
        ledger = lint_runlog.Ledger(where) if where else None
        if ledger is None or ledger.error:
            print(i18n.t("lint.ledger_missing" if ledger is None else "lint.ledger_unread", name=where or ""), file=sys.stderr)
            unread += 1
            ledger = None
    for name in args.log or []:      # the log of a run, read with the rules that read logs: none switched on says so, it is never a clean log
        if not any((rules or {}).get(rule, {}).get("enabled") for rule in lint_runlog.RULES):
            print(i18n.t("lint.log_no_rule", rules=" ".join(lint_runlog.RULES), name=name), file=sys.stderr)
            unread += 1
            continue
        found, reason = lint_log_file(name, rules, ledger)
        findings += found
        if reason:
            print(i18n.t("lint.path_unread", name=name, reason=i18n.t("lint.reason." + reason)), file=sys.stderr)
            unread += 1
    if ledger is not None and not ledger.save():
        print(i18n.t("lint.ledger_unsaved", name=str(ledger.path)), file=sys.stderr)
        unread += 1
    config = None
    if args.anon:
        from github_actions_monitor.app import toolconfig
        config = toolconfig.raw_config()
    for index, name in enumerate(args.remote or []):
        if args.exempt_topic and index < MAX_TOPIC_READS:      # one read per repository, capped
            topic = lint_exempt.exempt_topic(repo_topics(name), args.exempt_topic)
            if topic:
                print(i18n.t("lint.topic_exempt", name=name, topic=topic), file=sys.stderr)
                skipped.append((name, "topic:" + topic))
                continue
        found, failure = lint_remote_status(name, anon=args.anon, config=config, maintenance=health, rules=rules)
        findings += [dict(f, repo=name) for f in found]
        unread += 1 if failure else 0
        if failure:
            skipped.append((name, failure))
        calls += 0 if args.anon else 1
    if online is not None and accept:      # a tag of an immutable release is as good as a commit
        findings, accepted = lint_online.accept_immutable(findings, online)
        print(i18n.t("lint.immutable_accepted", n=accepted), file=sys.stderr)
    if online is not None:      # what was not asked is said: never read as clean
        print(i18n.t("lint.online_summary", calls=online.calls, unread=online.unread), file=sys.stderr)
    if health is not None:
        summary = health.summary()
        _say_maintenance(summary)
        unread += health.missed      # references and images; `archived_action` only informs and never moves the verdict, it just says what it could not read
    if online is not None:
        unread += online.unread
    if with_reader is not None:
        unread += with_reader.unread
    idle = rules_not_run(rules, online, health, paths)
    if idle and not args.init:      # a rule that is on and could not run is never a clean answer
        print(i18n.t("lint.rules_not_run", rules=" ".join(idle)), file=sys.stderr)
        unread += 1
    if args.trigger_class:      # a file whose events cannot be read is kept, never dropped
        findings = [f for f in findings if not f.get("triggers") or set(f["triggers"]) & set(args.trigger_class)]
    if args.report:
        flags = {k: v for k, v in vars(args).items() if v and k in ("sensitivity", "min_confidence", "group", "skip_group", "select", "trigger_class", "changed_from", "branches")}
        on = [r for r in RULES if ((rules or {}).get(r) or {}).get("enabled", r not in OPTIONAL)]
        try:
            Path(args.report).write_text(json.dumps(lint_context.report(findings, flags, on, "off"), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        except OSError as error:
            print(i18n.t("lint.bad_repos_file", name=args.report, reason=type(error).__name__), file=sys.stderr)
            return EXIT_NOT_READ
    if args.init:
        try:
            with open(args.init, "x", encoding="utf-8", newline="\n") as handle:      # never over an existing file
                handle.write(lint_catalog.first_policy(findings))
        except OSError as error:
            print(i18n.t("lint.bad_repos_file", name=args.init, reason=type(error).__name__), file=sys.stderr)
            return EXIT_NOT_READ
        print(i18n.t("lint.init_written", name=args.init, n=len(findings)))
        return 0
    if changed is not None:
        skipped.append((i18n.t("lint.unchanged_files"), str(len({f["file"] for f in findings} - {f["file"] for f in lint_run.only(findings, changed)}))))
        findings = lint_run.only(findings, changed)
    if args.summary:      # on the standard error, so the result on the standard output keeps its shape
        read = sum(len(workflow_files(p)) for p in args.paths or ([] if args.remote else ["."]))
        print(i18n.t("lint.run_summary", files=read, remote=len(args.remote or []), calls=calls, skipped=len(skipped)), file=sys.stderr)
        for name, reason in skipped:
            print(f"  {name}: {reason}", file=sys.stderr)
    findings = lint_ignore.keep(findings, specs, args.exclude_path, args.exclude_message, lambda rule: i18n.t("lint.rule." + rule), args.never_suppress)
    if args.preview_ignore:      # says what an exemption would hide; hides nothing
        hidden, kept = lint_exempt.preview(findings, args.preview_ignore, never=args.never_suppress)
        print(i18n.t("lint.preview", hidden=len(hidden), total=len(hidden) + len(kept)), file=sys.stderr)
        for f in hidden:
            print(f"  {f['file']}:{f['line']}: {f['rule']}", file=sys.stderr)
    if args.write_baseline:
        try:
            Path(args.write_baseline).write_text(lint_baseline.dump(findings), encoding="utf-8", newline="\n")
        except OSError as error:
            print(i18n.t("lint.bad_baseline", name=args.write_baseline, reason=type(error).__name__), file=sys.stderr)
            return EXIT_NOT_READ
        print(i18n.t("lint.baseline_written", n=len(findings), name=args.write_baseline), file=sys.stderr)
    findings = lint_baseline.new_only(findings, known, args.never_suppress)
    if args.sensitivity or args.min_confidence:
        findings = lint_select.shown(findings, {"sensitivity": args.sensitivity, "min_confidence": args.min_confidence})
    findings = lint_groups.choose(findings, args.group, args.skip_group, args.never_suppress)
    if args.breakdown:      # on the standard error: the output of --json stays a list of findings
        for group, row in lint_groups.breakdown(findings).items():
            print(i18n.t("lint.group_row", group=group, **row), file=sys.stderr)
    if args.json or args.format == "json":
        print(lint_output.dump_json(findings))
    elif args.template:
        for f in findings:
            print(lint_output.template(args.template, f))
    elif args.format == "github":
        for f in findings:
            sys.stdout.write(lint_output.github(f, i18n.t("lint.rule." + lint_output.safe_rule(f))) + "\n")      # the annotation carries the rule name, the place and the title of the rule, never what the file says
    else:
        for f in findings:
            sys.stdout.write(lint_output.text_line(f, i18n.t("lint.rule." + f["rule"])) + "\n")      # what the file says is shown with the hidden characters written out
            if args.details:
                for text in details(f):
                    print("    " + text)
        print(i18n.t("lint.summary", n=len(findings)))
    limit = SEVERITIES.index(args.fail_on)
    hit = any(SEVERITIES.index(f["severity"]) >= limit for f in findings if f["rule"] != "archived_action")      # that rule only informs
    state = lint_decision.decide(findings, unread)
    if args.decision or args.advisory:
        print(i18n.t("lint.decision", state=state, advisory=i18n.t("lint.advisory_on") if args.advisory else ""), file=sys.stderr)
    return lint_decision.exit_code(state, args.advisory, hit, unread, EXIT_NOT_READ)      # a repository that could not be read is not a clean one


if __name__ == "__main__":
    sys.exit(main())
