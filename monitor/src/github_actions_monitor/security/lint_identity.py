# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Rules of the workflow linter about the cloud identities a workflow can take (OpenID Connect): an inventory of them and the places where the claim that names the caller is weak. Pure text, no I/O, no
YAML parser; both rules are optional (off until `lint.rules.<rule>.enabled`). `scan` has the same contract as `lint_attack.scan`. The trust itself (the policy of the cloud) is not readable from here: the
rules say which identity the file asks for and under what conditions, so it can be compared with the policy by whoever owns it.

  oidc_identity  information: a step that takes an identity of a cloud (AWS role, Google workload identity provider, Azure client, Vault role) in a job that may ask for the identity token
  oidc_subject   the same step where the `sub` claim that the cloud sees says little about who runs: an event that outsiders start (`outsider_event`), a job without `environment:` (`no_environment`, the
                 claim is then only the repository and the ref) or `id-token: write` given to every job of the file (`workflow_level`)"""
import re

from github_actions_monitor.security.lint_attack import USES_RE, code, jobs, triggers
from github_actions_monitor.security.lint_flow import steps_of

RULES = ("oidc_identity", "oidc_subject")
OUTSIDERS = ("pull_request_target", "issue_comment", "issues", "discussion", "discussion_comment", "workflow_run", "fork")
ACTIONS = {"aws-actions/configure-aws-credentials": ("aws", ("role-to-assume",)), "google-github-actions/auth": ("gcp", ("workload_identity_provider", "service_account")),
           "azure/login": ("azure", ("client-id",)), "hashicorp/vault-action": ("vault", ("role",))}
ID_TOKEN_RE = re.compile(r"^\s*id-token\s*:\s*['\"]?write['\"]?\s*(?:#.*)?\Z")
ENVIRONMENT_RE = re.compile(r"^\s{2,}environment\s*:\s*\S")
WITH_RE = re.compile(r"^\s+([a-z_-]{3,40})\s*:\s*['\"]?([^'\"\s#][^'\"#]*?)['\"]?\s*(?:#.*)?\Z")


def _identity(lines, first, after, keys):
    """The value the step gives for the first of `keys`, cut short, or the name of the key when it is built at run time."""
    for index in range(first, after):
        match = WITH_RE.match(code(lines[index]))
        if match and match.group(1) in keys:
            value = match.group(2).strip()
            return ("secrets.NAME" if "${{" in value and "secrets." in value else value)[:200], index
    return "", first


def scan(lines, add, on):
    if not on:
        return
    blocks = jobs(lines)
    inside = {i for start, end, _n in blocks for i in range(start, end)}
    workflow_level = any(ID_TOKEN_RE.match(line) for i, line in enumerate(lines) if i not in inside)
    outsiders = sorted(triggers(lines).intersection(OUTSIDERS))
    for start, end, _name in blocks:
        job_level = any(ID_TOKEN_RE.match(lines[i]) for i in range(start, end))
        if not (job_level or workflow_level):
            continue
        has_environment = any(ENVIRONMENT_RE.match(lines[i]) for i in range(start, end))
        for first, after in steps_of(lines, start, end):
            for index in range(first, after):
                match = USES_RE.match(lines[index])
                known = ACTIONS.get(match.group(1).split("@", 1)[0].lower()) if match else None
                if not known:
                    continue
                cloud, keys = known
                detail, at = _identity(lines, first, after, keys)
                detail = detail or cloud
                add("oidc_identity", index + 1, detail, kind=cloud, span=match.span(1))
                kind = "outsider_event" if outsiders else ("no_environment" if not has_environment else ("workflow_level" if workflow_level and not job_level else ""))
                if kind:
                    add("oidc_subject", index + 1, detail, kind=kind, span=match.span(1))
                break
