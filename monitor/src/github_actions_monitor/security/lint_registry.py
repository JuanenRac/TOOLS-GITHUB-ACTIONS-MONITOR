#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The registry of the rules of the workflow linter: everything that is known about a rule, in one place, so the engine, the settings and every output say the same. Pure data, no I/O.

The title and the way to fix a rule are translated texts: `lint.rule.<rule>` and `lint.fix.<rule>`. A new rule is added here (and its two texts in the eight languages) and nowhere else."""

CATEGORIES = ("supply_chain", "permissions", "secrets", "injection", "triggers", "reliability", "maintenance")
CONFIDENCES = ("low", "medium", "high")      # how likely the finding is right; independent of how serious it would be (the severity)


DOCS = "https://docs.github.com/en/actions/"
HARDENING = DOCS + "security-for-github-actions/security-guides/security-hardening-for-github-actions"
SYNTAX = DOCS + "writing-workflows/workflow-syntax-for-github-actions"
SEVERITIES = ("info", "warn", "bad")


def _rule(category, severity, confidence, reference, optional=False, kinds=None, fixed_severity=False):
    """`optional` = off until the person switches it on. `kinds` = {class of the finding: confidence} for the rules whose certainty depends on what was matched. `fixed_severity` = it only informs."""
    return {"category": category, "severity": severity, "confidence": confidence, "reference": reference, "optional": optional, "kinds": dict(kinds or {}), "fixed_severity": fixed_severity}


RULES = {      # the order is the one of the settings screen
    "unpinned_uses": _rule("supply_chain", "warn", "high", HARDENING + "#using-third-party-actions"),
    "permissions": _rule("permissions", "warn", "high", SYNTAX + "#permissions"),
    "secrets_in_clear": _rule("secrets", "bad", "medium", HARDENING + "#using-secrets", kinds={"known_pattern": "high", "high_entropy": "medium", "unknown_value": "low", "filler": "low"}),
    "injection": _rule("injection", "warn", "high", HARDENING + "#understanding-the-risk-of-script-injections"),
    "pr_target": _rule("triggers", "bad", "medium", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#pull_request_target"),      # the checkout is found by looking at the lines that follow it
    "no_timeout": _rule("reliability", "warn", "high", SYNTAX + "#jobsjob_idtimeout-minutes", optional=True),
    "secrets_inherit": _rule("secrets", "warn", "high", SYNTAX + "#jobsjob_idsecretsinherit", optional=True),
    "own_action_main": _rule("supply_chain", "info", "high", HARDENING + "#using-third-party-actions", optional=True),
    "permissions_top": _rule("permissions", "info", "high", SYNTAX + "#permissions", optional=True),
    "archived_action": _rule("maintenance", "info", "high", "https://docs.github.com/en/repositories/archiving-a-github-repository/archiving-repositories", optional=True, kinds={"inactive": "medium"}, fixed_severity=True),
    "container_input_name": _rule("reliability", "warn", "medium", DOCS + "sharing-automations/creating-actions/metadata-syntax-for-github-actions#inputs", optional=True),
    "hidden_unicode": _rule("injection", "bad", "high", HARDENING, optional=True),
    "self_hosted_fork": _rule("triggers", "bad", "medium", HARDENING + "#hardening-for-self-hosted-runners", optional=True),
    "cache_poisoning": _rule("triggers", "warn", "medium", DOCS + "writing-workflows/choosing-what-your-workflow-does/caching-dependencies-to-speed-up-workflows", optional=True),
    "fork_artifact": _rule("triggers", "warn", "medium", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows" + "#workflow_run", optional=True),
    "unsafe_pr_checkout": _rule("triggers", "bad", "high", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows" + "#pull_request_target", optional=True),
    "bot_condition": _rule("triggers", "warn", "medium", HARDENING, optional=True),
    "input_injection": _rule("injection", "warn", "high", HARDENING + "#understanding-the-risk-of-script-injections", optional=True),
    "env_file_write": _rule("injection", "warn", "medium", DOCS + "writing-workflows/choosing-what-your-workflow-does/workflow-commands-for-github-actions#environment-files", optional=True, kinds={"privileged": "low"}),
    "agent_surface": _rule("injection", "warn", "medium", HARDENING, optional=True),
    "checkout_credentials": _rule("secrets", "info", "high", HARDENING, optional=True),
    "static_cloud_key": _rule("secrets", "warn", "high", DOCS + "security-for-github-actions/security-hardening-your-deployments/about-security-hardening-with-openid-connect", optional=True),
    "github_app_scope": _rule("permissions", "warn", "high", SYNTAX + "#permissions", optional=True),
    "secret_in_command": _rule("secrets", "warn", "medium", HARDENING + "#using-secrets", optional=True),
    "secret_build_arg": _rule("secrets", "warn", "high", HARDENING + "#using-secrets", optional=True),
    "context_dump": _rule("secrets", "bad", "high", HARDENING + "#using-secrets", optional=True, kinds={"dynamic": "medium"}),
    "debug_access": _rule("secrets", "bad", "medium", HARDENING, optional=True, kinds={"remote_shell": "high", "runner_debug": "high"}),
    "publish_job": _rule("supply_chain", "warn", "medium", DOCS + "managing-workflow-runs-and-deployments/managing-deployments/managing-environments-for-deployment", optional=True),
    "pipe_to_shell": _rule("supply_chain", "warn", "high", HARDENING, optional=True),
    "unpinned_image": _rule("supply_chain", "warn", "high", HARDENING, optional=True),
    "unlocked_install": _rule("supply_chain", "warn", "medium", HARDENING, optional=True, kinds={"branch_dependency": "high"}),
    "masked_failure": _rule("reliability", "info", "high", SYNTAX + "#jobsjob_idstepscontinue-on-error", optional=True),
    "write_unused": _rule("permissions", "info", "low", SYNTAX + "#permissions", optional=True),
    "static_publish_credential": _rule("secrets", "warn", "high", DOCS + "security-for-github-actions/security-hardening-your-deployments/about-security-hardening-with-openid-connect", optional=True),
    "unmasked_secret": _rule("secrets", "warn", "high", HARDENING + "#using-secrets", optional=True),
    "obfuscated_code": _rule("supply_chain", "bad", "medium", HARDENING, optional=True),
    "with_injection": _rule("injection", "warn", "medium", HARDENING + "#understanding-the-risk-of-script-injections", optional=True),
    "privilege_escalation": _rule("permissions", "warn", "medium", HARDENING, optional=True),
    "secret_egress": _rule("secrets", "bad", "medium", HARDENING + "#using-secrets", optional=True),
    "fork_code_with_secrets": _rule("triggers", "bad", "medium", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows" + "#pull_request_target", optional=True),
    "moving_pr_ref": _rule("triggers", "warn", "high", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows" + "#pull_request_target", optional=True),
    "no_concurrency": _rule("reliability", "info", "high", SYNTAX + "#concurrency", optional=True),
    "deprecated_runner_syntax": _rule("maintenance", "warn", "high", DOCS + "writing-workflows/choosing-what-your-workflow-does/workflow-commands-for-github-actions#environment-files", optional=True),
    "adhoc_install": _rule("supply_chain", "info", "medium", HARDENING, optional=True),
    "tainted_output": _rule("injection", "warn", "medium", HARDENING + "#understanding-the-risk-of-script-injections", optional=True),
    "build_of_fork_code": _rule("triggers", "bad", "medium", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows" + "#pull_request_target", optional=True),
    "mutable_remote_code": _rule("supply_chain", "warn", "medium", HARDENING, optional=True),
    "unsigned_release": _rule("supply_chain", "info", "low", DOCS + "security-for-github-actions/using-artifact-attestations", optional=True),
    "app_key_in_pr": _rule("secrets", "warn", "medium", HARDENING + "#using-secrets", optional=True),
    "sha_without_version": _rule("maintenance", "info", "high", HARDENING + "#using-third-party-actions", optional=True),
    "broad_trigger": _rule("triggers", "info", "high", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows", optional=True),
    "unknown_needs": _rule("reliability", "warn", "high", SYNTAX + "#jobsjob_idneeds", optional=True),
    "unknown_step_ref": _rule("reliability", "warn", "medium", SYNTAX + "#jobsjob_idstepsid", optional=True),
    "duplicate_step_id": _rule("reliability", "warn", "high", SYNTAX + "#jobsjob_idstepsid", optional=True),
    "invalid_cron": _rule("reliability", "warn", "high", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule", optional=True),
    "outdated_action": _rule("maintenance", "info", "high", HARDENING + "#using-third-party-actions", optional=True),
    "typosquat_action": _rule("supply_chain", "bad", "medium", HARDENING + "#using-third-party-actions", optional=True),
    "forbidden_action": _rule("supply_chain", "warn", "high", HARDENING, optional=True),
    "cache_write_privileged": _rule("triggers", "warn", "medium", HARDENING, optional=True),
    "unnamed_definition": _rule("maintenance", "info", "high", HARDENING, optional=True),
    "dynamic_vars": _rule("injection", "warn", "medium", HARDENING, optional=True),
    "escalation_pair": _rule("permissions", "bad", "medium", HARDENING, optional=True),
    "dependabot_exec": _rule("supply_chain", "warn", "high", HARDENING, optional=True),
    "repo_jacking": _rule("supply_chain", "bad", "medium", HARDENING, optional=True, kinds={"owner_gone": "high"}),
    "ref_version_mismatch": _rule("supply_chain", "warn", "high", HARDENING, optional=True),
    "impostor_commit": _rule("supply_chain", "bad", "low", HARDENING, optional=True, kinds={"unknown_commit": "medium"}),
    "false_green": _rule("reliability", "info", "medium", SYNTAX + "#jobsjob_idstepscontinue-on-error", optional=True),
    "artifact_retention": _rule("reliability", "info", "high", DOCS + "writing-workflows/choosing-what-your-workflow-does/storing-and-sharing-data-from-a-workflow", optional=True),
    "image_registry": _rule("supply_chain", "warn", "medium", HARDENING, optional=True),
    "workflow_owners": _rule("permissions", "info", "high", "https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners", optional=True, kinds={}),
    "bot_automerge": _rule("permissions", "warn", "medium", HARDENING, optional=True, kinds={"admin": "high"}),
    "moving_tag": _rule("supply_chain", "warn", "high", HARDENING + "#using-third-party-actions", optional=True),
    "tag_pin": _rule("supply_chain", "info", "high", HARDENING + "#using-third-party-actions", optional=True),
    "package_registry": _rule("supply_chain", "warn", "high", HARDENING, optional=True),
    "package_lifecycle": _rule("supply_chain", "info", "high", HARDENING, optional=True),
    "package_cooldown": _rule("supply_chain", "info", "medium", HARDENING, optional=True),
    "lockfile_integrity": _rule("supply_chain", "warn", "high", HARDENING, optional=True),
    "versioned_binary": _rule("supply_chain", "warn", "high", HARDENING, optional=True),
    "sts_policy": _rule("permissions", "warn", "medium", HARDENING, optional=True),
    "self_repository": _rule("supply_chain", "info", "high", SYNTAX + "#jobsjob_idstepsuses", optional=True),
    "dependabot_cooldown": _rule("maintenance", "info", "high", HARDENING, optional=True),
    "evil_merge": _rule("supply_chain", "warn", "medium", HARDENING, optional=True),
    "compromised_action": _rule("supply_chain", "bad", "high", HARDENING + "#using-third-party-actions", optional=True),
    "advisory_action": _rule("supply_chain", "bad", "high", HARDENING + "#using-third-party-actions", optional=True),
    "composite_action": _rule("supply_chain", "warn", "high", HARDENING + "#using-third-party-actions", optional=True),
    "fresh_action": _rule("supply_chain", "info", "high", HARDENING + "#using-third-party-actions", optional=True),
    "missing_action": _rule("reliability", "warn", "medium", HARDENING + "#using-third-party-actions", optional=True, kinds={"not_visible": "low"}),
    "no_actions_updates": _rule("maintenance", "info", "high", HARDENING, optional=True),
    "unknown_key": _rule("reliability", "warn", "medium", HARDENING, optional=True),
    "invalid_matrix": _rule("reliability", "warn", "medium", HARDENING, optional=True),
    "invalid_glob": _rule("reliability", "warn", "medium", HARDENING, optional=True),
    "action_metadata": _rule("reliability", "warn", "high", HARDENING, optional=True),
    "context_unavailable": _rule("reliability", "warn", "medium", HARDENING, optional=True),
    "unknown_function": _rule("reliability", "warn", "medium", HARDENING, optional=True),
    "unreachable_job": _rule("reliability", "info", "medium", HARDENING, optional=True),
    "attack_path": _rule("triggers", "bad", "medium", HARDENING, optional=True),
    "reusable_call": _rule("reliability", "warn", "high", HARDENING, optional=True),
    "undeclared_reference": _rule("reliability", "warn", "medium", HARDENING, optional=True),
    "unknown_with": _rule("reliability", "warn", "high", HARDENING, optional=True),
    "actionlint": _rule("maintenance", "warn", "medium", HARDENING, optional=True),
    "zizmor": _rule("maintenance", "warn", "medium", HARDENING, optional=True),
    "shellcheck": _rule("maintenance", "warn", "medium", HARDENING, optional=True),
    "custom": _rule("maintenance", "info", "high", SYNTAX, optional=True),      # the rules written by the person (`custom` of the policy file)
    "image_index_digest": _rule("reliability", "info", "high", HARDENING, optional=True),
    "image_stale_digest": _rule("maintenance", "warn", "medium", HARDENING, optional=True, kinds={"gone": "high"}),
    "executed_sha": _rule("supply_chain", "info", "high", HARDENING + "#using-third-party-actions", optional=True),
    "mutable_ref_moved": _rule("supply_chain", "bad", "high", HARDENING + "#using-third-party-actions", optional=True),
    "unresolved_action": _rule("reliability", "warn", "medium", HARDENING + "#using-third-party-actions", optional=True, kinds={"ref_not_found": "high", "moved": "high", "no_action_file": "high"}),
    "oidc_exchange": _rule("permissions", "warn", "medium", HARDENING + "#considering-cross-repository-access", optional=True, kinds={"no_token_permission": "high", "token_expired": "high", "provider_missing": "high"}),
    "oidc_identity": _rule("permissions", "warn", "medium", HARDENING + "#considering-cross-repository-access", optional=True, kinds={"pull_request_subject": "high"}),
    "oidc_untrusted_action": _rule("supply_chain", "warn", "medium", HARDENING + "#using-third-party-actions", optional=True, kinds={"not_pinned": "high"}),
    "oidc_subject": _rule("permissions", "warn", "medium", HARDENING + "#considering-cross-repository-access", optional=True, kinds={"outsider_event": "high", "workflow_level": "low"}),
    "phone_home_action": _rule("supply_chain", "info", "high", HARDENING + "#using-third-party-actions", optional=True, kinds={"listed": "medium", "mirror": "medium"}),
    "workflow_lockfile": _rule("supply_chain", "warn", "high", HARDENING + "#using-third-party-actions", optional=True, kinds={"stale": "medium", "unowned": "medium", "repo_gone": "medium", "ref_gone": "medium"}),
}
NAMES = tuple(RULES)
OPTIONAL = tuple(name for name, rule in RULES.items() if rule["optional"])
DEFAULT_SEVERITY = {name: rule["severity"] for name, rule in RULES.items()}


def category(rule):
    return RULES[rule]["category"]


def confidence(rule, kind=""):
    entry = RULES[rule]
    return entry["kinds"].get(kind, entry["confidence"])


def title_key(rule):
    return "lint.rule." + rule


def fix_key(rule):
    return "lint.fix." + rule


def metadata(rule, translate=None):
    """Everything about one rule as plain data. `translate` (key -> text) adds the title and the way to fix it in the language of the reader."""
    entry = RULES[rule]
    out = {"rule": rule, "category": entry["category"], "severity": entry["severity"], "confidence": entry["confidence"], "confidence_by_kind": dict(entry["kinds"]), "optional": entry["optional"],
           "fixed_severity": entry["fixed_severity"], "reference": entry["reference"], "title_key": title_key(rule), "fix_key": fix_key(rule)}
    if translate:
        out.update(title=translate(title_key(rule)), fix=translate(fix_key(rule)))
    return out
