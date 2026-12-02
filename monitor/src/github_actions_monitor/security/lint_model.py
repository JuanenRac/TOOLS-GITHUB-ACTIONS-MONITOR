#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The one shape of a finding of the workflow linter. Every rule builds its findings here:

  file, line, end_line   where it is (lines start at 1; `end_line` >= `line`)
  rule, category         which rule and what it is about (`lint_registry`)
  severity, confidence   how serious it would be (info/warn/bad) and how sure the linter is (low/medium/high): two different things
  detail, kind           what the rule names and, for some rules, the class of what was matched
  col, end_col           the span in characters, from 1 (`end_col` is the column after it) on `line` and `end_line`. Equal when there is no span to give: the whole file, or a line that could hold a secret
                         (its length would say how long the secret is)
  observed, expected     what the file says and what it should say, as workflow syntax (the same in every language); `observed` is "" when the thing is missing. Never the value of a secret
  snippet                the line of the file, shortened; EMPTY whenever the line could hold a secret
  fingerprint            "<recipe>:<32 hex>": the same finding keeps it when the file is edited elsewhere. It identifies a finding inside ONE repository (key it by repository and fingerprint)

Recipe "1" of the fingerprint: the first 32 hex characters of the SHA-256 of recipe, rule, path, anchor and occurrence, joined with U+001F. The path is the one under `.github/workflows/`. The anchor is
what the finding is about, never its line number: the action without its ref for the rules about `uses:`, what the rule names (`detail`) for a secret, a job or a whole file, and otherwise the line without
comment and extra spaces (the extract, so its first 197 characters). A line that could hold a secret is never hashed. The occurrence counts equal anchors from the top. A change of any of this is a NEW recipe number, never a silent change of "1".
"""
import hashlib
import re

from github_actions_monitor.security import lint_registry, redactor

MAX_SNIPPET = 200
SECRET_REF = "${{ secrets.NAME }}"
PERMISSIONS = "permissions: { contents: read }"
FINGERPRINT_RECIPE = "1"
USES_ANCHORED = ("unpinned_uses", "own_action_main", "archived_action", "checkout_credentials", "fork_artifact", "static_cloud_key", "github_app_scope", "sha_without_version", "outdated_action", "typosquat_action")      # about the action, whatever its ref says today
DETAIL_ANCHORED = ("custom", "secrets_in_clear", "no_timeout", "container_input_name", "publish_job", "write_unused", "fork_code_with_secrets", "build_of_fork_code")
USES_ANCHORED = ("unpinned_uses", "own_action_main", "archived_action", "checkout_credentials", "fork_artifact", "static_cloud_key", "github_app_scope", "sha_without_version", "outdated_action", "typosquat_action", "executed_sha", "mutable_ref_moved", "unresolved_action", "phone_home_action", "workflow_lockfile")      # about the action, whatever its ref says today
DETAIL_ANCHORED = ("oidc_exchange", "secrets_in_clear", "no_timeout", "container_input_name", "publish_job", "write_unused", "fork_code_with_secrets", "build_of_fork_code")
COMMENT_RE = re.compile(r"(^|\s)#.*$")


def snippet(text, secret_like=False):
    """The line as it can be shown, or "" when it may carry a secret (`secret_like`: the caller's own patterns matched) or the redactor would change it. Never a masked secret: nothing at all."""
    line = str(text or "").strip()
    if secret_like or not line or redactor.redact(line) != line:
        return ""
    return line if len(line) <= MAX_SNIPPET else line[:MAX_SNIPPET - 3] + "..."


def _path(file):
    name = str(file).replace("\\", "/")
    marker = ".github/workflows/"
    return name.split(marker, 1)[1] if marker in name else name


def _anchor(item):
    if item["rule"] in USES_ANCHORED:
        return str(item["detail"]).split("@", 1)[0].lower()
    if item["rule"] in DETAIL_ANCHORED or not item["snippet"]:      # an empty extract: the whole file, or a line that must not be hashed
        return str(item["detail"])
    return " ".join(COMMENT_RE.sub("", item["snippet"]).split())


def fingerprint(rule, file, anchor, occurrence=0):
    text = "\x1f".join((FINGERPRINT_RECIPE, rule, _path(file), anchor, str(occurrence)))
    return FINGERPRINT_RECIPE + ":" + hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:32]


def seal(findings):
    """Gives every finding of ONE file (or of one run over several) its fingerprint, in place; returns the list."""
    seen = {}
    for item in sorted(findings, key=lambda f: (f["file"], f["line"])):
        key = (item["rule"], item["file"], _anchor(item))
        seen[key] = seen.get(key, -1) + 1
        item["fingerprint"] = fingerprint(item["rule"], item["file"], key[2], seen[key])
    return findings


def expectation(rule, detail=""):
    """(observed, expected) of a finding, from its rule and what the rule names. `injection` gives the observed expression itself, so its caller passes it."""
    ref = detail.split("@", 1)[1] if "@" in detail else ""
    pairs = {
        "unpinned_uses": ("@" + ref, "@<40-hex commit SHA>"),
        "own_action_main": ("@" + ref, "@<tag | commit SHA>"),
        "permissions": ("permissions: write-all" if detail == "write-all" else "", PERMISSIONS),
        "permissions_top": ("", PERMISSIONS),
        "secrets_in_clear": (detail + ": ***", SECRET_REF),
        "injection": (detail, 'env: VALUE: ${{ ... }}  +  "$VALUE"'),
        "pr_target": ("pull_request_target + ref: <pull request>", "pull_request"),
        "no_timeout": ("", "timeout-minutes: <n>"),
        "secrets_inherit": ("secrets: inherit", "secrets: { NAME: " + SECRET_REF + " }"),
        "archived_action": (detail, "<maintained action>"),
        "container_input_name": (detail, detail.replace("-", "_")),
        "hidden_unicode": (detail, "<visible characters only>"),
        "self_hosted_fork": ("runs-on: self-hosted", "runs-on: ubuntu-latest"),
        "cache_poisoning": (detail, "key: ${{ hashFiles(...) }}"),
        "fork_artifact": (detail, "<check the artifact before using it>"),
        "unsafe_pr_checkout": ("allow-unsafe-pr-checkout: true", "allow-unsafe-pr-checkout: false"),
        "bot_condition": (detail, "github.event.pull_request.user.login + github.event_name"),
        "input_injection": (detail, 'env: VALUE: ${{ ... }}  +  "$VALUE"'),
        "env_file_write": (detail, "<validated value, never text of an outsider>"),
        "agent_surface": (detail, "<trusted input only>"),
        "checkout_credentials": ("", "persist-credentials: false"),
        "static_cloud_key": ("aws-access-key-id", "role-to-assume + permissions: { id-token: write }"),
        "github_app_scope": (detail, "permission-<name>: read"),
        "secret_in_command": ("${{ secrets.%s }}" % detail, "env: VALUE: " + SECRET_REF),
        "secret_build_arg": ("build-args: ${{ secrets.%s }}" % detail, "secrets: (BuildKit)"),
        "context_dump": (detail, SECRET_REF),
        "debug_access": (detail, "<remove>"),
        "publish_job": (detail, "environment: <name>"),
        "pipe_to_shell": ("curl ... | sh", "download + checksum + run"),
        "unpinned_image": (detail, "image@sha256:<digest>"),
        "unlocked_install": (detail, "npm ci --ignore-scripts"),
        "masked_failure": (detail, "<let the step fail>"),
        "write_unused": (detail, PERMISSIONS),
        "static_publish_credential": (detail, "trusted publishing + permissions: { id-token: write }"),
        "unmasked_secret": ("fromJSON(secrets.%s)" % detail, SECRET_REF),
        "obfuscated_code": (detail, "<readable script in the repository>"),
        "with_injection": (detail, 'env: VALUE: ${{ ... }}  +  "$VALUE"'),
        "privilege_escalation": (detail, "<only the access the step needs>"),
        "secret_egress": (detail, "<only hosts you trust>"),
        "fork_code_with_secrets": (detail, "<no secrets next to the code of a pull request>"),
        "moving_pr_ref": (detail, "ref: ${{ github.event.pull_request.head.sha }}"),
        "no_concurrency": ("", "concurrency: { group: release }"),
        "deprecated_runner_syntax": (detail, ">> $GITHUB_OUTPUT"),
        "adhoc_install": (detail, "<manifest with locked versions>"),
        "tainted_output": (detail, 'env: VALUE: ${{ ... }}  +  "$VALUE"'),
        "build_of_fork_code": (detail, "on: pull_request"),
        "mutable_remote_code": (detail, "<URL of a commit or a version + checksum>"),
        "unsigned_release": ("", "actions/attest-build-provenance"),
        "app_key_in_pr": (detail, "<environment with required reviewers>"),
        "sha_without_version": (detail, "uses: owner/action@<SHA> # v1.2.3"),
        "broad_trigger": (detail, "branches: / types:"),
        "unknown_needs": (detail, "needs: <an existing job>"),
        "unknown_step_ref": ("steps." + detail, "id: " + detail),
        "duplicate_step_id": ("id: " + detail, "id: <unique>"),
        "invalid_cron": (detail, "cron: '*/15 * * * *'"),
        "outdated_action": (detail, "<current major version>"),
        "typosquat_action": (detail, "<owner and name of the action checked letter by letter>"),
        "forbidden_action": (detail, "<an action of lint.actions.allowed>"),
        "cache_write_privileged": (detail, "cache-mode: read / lookup-only: true"),
        "unnamed_definition": (detail, "name: <what it does>"),
        "dynamic_vars": (detail, "vars.NAME"),
        "escalation_pair": (detail, "<no write access and secrets in a run that outsiders start>"),
        "dependabot_exec": ("insecure-external-code-execution: allow", "insecure-external-code-execution: deny"),
        "repo_jacking": (detail, "<an action whose owner exists under that name>"),
        "ref_version_mismatch": (detail, "<the commit of the tag the comment names>"),
        "impostor_commit": (detail, "<a commit of a tag or of the default branch>"),
        "false_green": (detail, "<let the step fail>"),
        "artifact_retention": ("", "retention-days: <n>"),
        "image_registry": (detail, "<registry of lint.allowed_registries>"),
        "workflow_owners": ("", "/.github/ @owner"),
        "bot_automerge": (detail, "gh pr merge --auto + required checks"),
        "moving_tag": (detail, "uses: owner/action@<SHA> # v1.2.3"),
        "tag_pin": (detail, "uses: owner/action@<SHA> # v1.2.3"),
        "package_registry": (detail, "https + token from the environment + one index"),
        "package_lifecycle": (detail, "<reviewed, or install with --ignore-scripts>"),
        "package_cooldown": (detail, "<wait some days before a new version>"),
        "lockfile_integrity": (detail, "<lockfile with a sum for every package>"),
        "versioned_binary": (detail, "<built in CI, or listed in lint.allowed_binaries>"),
        "sts_policy": (detail, "<exact subject and only the permissions needed>"),
        "self_repository": (detail, "uses: ./path"),
        "dependabot_cooldown": ("", "cooldown: { default-days: 7 }"),
        "evil_merge": (detail, "<change in a commit of its own, reviewed>"),
        "compromised_action": (detail, "uses: owner/action@<SHA> + new secrets"),
        "advisory_action": (detail, "<fixed version>"),
        "composite_action": (detail, "<every uses inside pinned to a commit>"),
        "fresh_action": (detail, "<a version older than the cooldown>"),
        "missing_action": (detail, "<the current owner, repository and reference>"),
        "no_actions_updates": ("", 'package-ecosystem: github-actions'),
        "unknown_key": (detail, '<a key GitHub knows>'),
        "invalid_matrix": (detail, 'name: [a, b]'),
        "invalid_glob": (detail, '<a filter GitHub can match>'),
        "action_metadata": (detail, '<valid action.yml>'),
        "context_unavailable": (detail, '<a context offered in this key>'),
        "unknown_function": (detail, '<a function of GitHub expressions>'),
        "unreachable_job": (detail, '<a condition that can be true>'),
        "attack_path": (detail, '<break one link: entry, way or reach>'),
        "reusable_call": (detail, '<what the called workflow declares>'),
        "undeclared_reference": (detail, '<declare it under on:>'),
        "unknown_with": (detail, '<an input of the action>'),
        "actionlint": (detail, '<actionlint clean>'),
        "zizmor": (detail, '<zizmor clean>'),
        "shellcheck": (detail, '<shellcheck clean>'),
        "custom": (detail, "<what your rule asks for>"),
        "image_index_digest": (detail, "<the digest of the index of the tag, not of one platform>"),
        "image_stale_digest": (detail, "<the digest the tag points to now>"),
        "executed_sha": (detail, "uses: owner/action@<the commit that ran> # v1.2.3"),
        "mutable_ref_moved": (detail, "<the same commit as before, or a new version you reviewed>"),
        "unresolved_action": (detail, "<the current owner, repository and a reference that exists>"),
        "oidc_exchange": (detail, "id-token: write + the audience and the subject of the trust policy"),
        "oidc_identity": (detail, "environment: <name> + a trust policy on repo:OWNER/REPO:environment:<name>"),
        "oidc_subject": (detail, "<id-token: write only in the job that needs it, with an environment, and no event that outsiders start in the same file>"),
        "phone_home_action": (detail, "<an action whose destination you accept, or lint.phone_home_allowed>"),
        "workflow_lockfile": (detail, "<every uses: in .github/workflows.lock.json, with its commit>"),
    }
    observed, expected = pairs[rule]
    safe = rule == "secrets_in_clear" or redactor.redact(observed) == observed      # for a secret it is built from the name alone
    return (observed if safe else ""), expected


def finding(file, line, rule, severity, detail="", kind="", end_line=None, text="", secret_like=False, span=None, observed=None, message=""):
    """`span` = (start, end) indexes in `text` of what was matched; without it the span is the line without its indentation. `observed` replaces the one the rule gives."""
    shown, expected = expectation(rule, detail if observed is None or rule != "injection" else observed)
    start, end = span if span else (len(text) - len(text.lstrip()), len(text.rstrip()))
    if secret_like and not (span and rule == "secrets_in_clear" and kind != "known_pattern"):      # only the name of a variable has a length that says nothing
        end = start
    out = {"col": start + 1, "end_col": max(start, end) + 1, "observed": shown, "expected": expected, "file": file, "line": line, "end_line": max(line, end_line or line), "rule": rule, "category": lint_registry.category(rule), "severity": severity,
            "confidence": lint_registry.confidence(rule, kind), "detail": detail, "kind": kind,
            "snippet": "" if rule in ("secrets_in_clear", "hidden_unicode") else snippet(text, secret_like)}
    if message:      # only the rules of the person carry their own message
        out["message"] = message
    return out
