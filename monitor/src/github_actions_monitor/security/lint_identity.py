#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules `oidc_identity` and `oidc_subject` of the workflow linter and the inventory of the identities that a workflow takes from a cloud by OIDC. Optional (off until `lint.rules.<rule>.enabled`), no network, no YAML parser.
`oidc_untrusted_action` is the trust policy of the cloud, with a conservative default: in a job that can ask for the identity token, a third-party action is trusted only when it is named by its full commit AND
its owner is one that you listed in `lint.cloud_trust_owners` (empty by default: nothing is trusted yet); anything else is reported (`not_pinned`, `owner_not_listed`), never blocked.
`oidc_subject` says when the claim that the cloud sees is weak for another reason than the missing environment: the file also runs on an event that outsiders start, or the token permission is given to the whole file.

A job that has `id-token: write` and signs in with a known action (AWS, Azure, Google Cloud, Vault, octo-sts) gets credentials in the name of the SUBJECT that GitHub puts in the token. Without an `environment:`
that subject is only the repository and a branch (`repo:OWNER/REPO:ref:refs/heads/BRANCH`) or, in a pull request, the repository and the word pull_request: anything that runs on that branch or in a pull request of the
repository can take the same credentials. The inventory (`lint-workflows --oidc-inventory PATH`) lists each such job with the subject that its trust policy has to accept. What the cloud trusts is not
read: only what the workflow says."""
import re

from github_actions_monitor.security.lint_attack import KEY_RE, USES_RE, code, jobs, triggers

RULES = ("oidc_identity", "oidc_subject", "oidc_untrusted_action")

# events that people outside the repository can start: the claim that the cloud sees then says little about who runs
OUTSIDERS = ("pull_request_target", "issue_comment", "issues", "discussion", "discussion_comment", "workflow_run", "fork")
SIGN_IN = {"aws-actions/configure-aws-credentials": "aws", "azure/login": "azure", "google-github-actions/auth": "gcp", "hashicorp/vault-action": "vault", "octo-sts/action": "octo-sts"}
ID_TOKEN_RE = re.compile(r"^\s*id-token\s*:\s*['\"]?write['\"]?\s*(?:#.*)?\Z")
ENV_PLACEHOLDER = "<owner>/<repo>"


def _writes_id_token(lines, first, last):
    return any(ID_TOKEN_RE.match(line) for line in lines[first:last])


def _environment(lines, first, last):
    """The name of the `environment:` of the job ("" when it has none; "?" when it is an expression or a block with no readable name)."""
    level = None
    for index in range(first + 1, last):
        line = lines[index]
        if not line.strip() or line.strip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        level = indent if level is None else level
        match = KEY_RE.match(line)
        if indent == level and match and match.group(3) == "environment":
            value = code(match.group(4) or "").strip().strip("'\"")
            if value:
                return "?" if "${{" in value else value[:100]
            for follow in lines[index + 1:last]:
                named = KEY_RE.match(follow)
                if named and named.group(3) == "name" and len(follow) - len(follow.lstrip()) > indent:
                    name = code(named.group(4) or "").strip().strip("'\"")
                    return "?" if not name or "${{" in name else name[:100]
                if follow.strip() and len(follow) - len(follow.lstrip()) <= indent:
                    break
            return "?"
    return ""


def inventory(lines):
    """[{"job", "line", "provider", "environment", "events", "subject"}] of the jobs that sign in to a cloud with an OIDC token; `subject` is what the trust policy has to accept."""
    events = triggers(lines)
    first_job = jobs(lines)[0][0] if jobs(lines) else len(lines)
    top = _writes_id_token(lines, 0, first_job)
    out = []
    for first, last, name in jobs(lines):
        job_level = _writes_id_token(lines, first, last)
        if not (top or job_level):
            continue
        environment = _environment(lines, first, last)
        for index in range(first, last):
            match = USES_RE.match(lines[index])
            provider = SIGN_IN.get(match.group(1).partition("@")[0].lower()) if match else None
            if not provider:
                continue
            pull = bool(events & {"pull_request", "pull_request_target"})
            subject = f"repo:{ENV_PLACEHOLDER}:environment:{environment}" if environment else f"repo:{ENV_PLACEHOLDER}:pull_request" if pull else f"repo:{ENV_PLACEHOLDER}:ref:refs/heads/<branch>"
            out.append({"job": name, "line": index + 1, "provider": provider, "environment": environment, "events": sorted(events)[:12], "subject": subject, "pull_request": pull,
                        "workflow_level": top and not job_level, "outsiders": sorted(events & set(OUTSIDERS))})
    return out


SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")


def untrusted(lines, owners=()):
    """[(line, spec, kind)] of the third-party steps (and reusable workflows) of the jobs that can ask for the identity token (`id-token: write` in the job or in the whole file) that the policy does not trust:
    `not_pinned` (the reference is not a full commit) or `owner_not_listed` (pinned, but its owner is not in `owners`). Local paths and images are not third-party actions."""
    listed = {str(owner).lower() for owner in owners}
    blocks = jobs(lines)
    top = _writes_id_token(lines, 0, blocks[0][0] if blocks else len(lines))
    out = []
    for first, last, _name in blocks:
        if not (top or _writes_id_token(lines, first, last)):
            continue
        for index in range(first, last):
            match = USES_RE.match(lines[index])
            if not match:
                continue
            path, _at, ref = match.group(1).partition("@")
            if path.startswith(("./", "docker://")) or "/" not in path:
                continue
            if not SHA_RE.match(ref):
                out.append((index + 1, match.group(1)[:200], "not_pinned"))
            elif path.split("/", 1)[0].lower() not in listed:
                out.append((index + 1, match.group(1)[:200], "owner_not_listed"))
    return out


def scan(lines, add, on, lists=None):
    """`add(rule, line, detail, kind=)`: `oidc_identity` for each job that signs in with a subject that is no environment; `oidc_subject` for each job whose claim says little about who runs
    (`outsider_event`: the file also runs on an event that outsiders start; `workflow_level`: `id-token: write` is given to every job of the file, not to this one). One reading of the file serves both."""
    if not set(on).intersection(RULES):
        return
    if "oidc_untrusted_action" in on:
        for number, spec, kind in untrusted(lines, (lists or {}).get("cloud_trust_owners", ())):
            add("oidc_untrusted_action", number, spec, kind=kind)
    for item in inventory(lines) if on.intersection(("oidc_identity", "oidc_subject")) else ():
        if "oidc_identity" in on and not item["environment"]:
            add("oidc_identity", item["line"], item["provider"], kind="pull_request_subject" if item["pull_request"] else "no_environment")
        if "oidc_subject" in on:
            kind = "outsider_event" if item["outsiders"] else ("workflow_level" if item["workflow_level"] else "")
            if kind:
                add("oidc_subject", item["line"], item["provider"] + (" " + ",".join(item["outsiders"]) if item["outsiders"] else ""), kind=kind)
