# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What the diagnosis of an alert can add about the workflow of a red run (`ai_alerts.diagnose.enabled`; each one has its own switch, both off):

  startup_lint     (`ai_alerts.diagnose.startup_lint`) a run that GitHub did not start (`startup_failure`) has no log: the workflow file of that commit is read and checked with the validity rules of the linter,
                   so the alert names the line that stopped it (a job that needs another that is not there, a repeated step id, a schedule GitHub cannot follow...)
  executed_refs    (`ai_alerts.diagnose.executed_refs`) the log of the first job says which commit each action really ran (`Download action repository 'owner/repo@v4' (SHA:...)`): a tag or branch that now ran
                   ANOTHER commit than the last time is named in the alert, and an action that the log could not resolve is told apart: renamed or moved (where it lives now) from gone.

There is ONE reading of those lines and ONE memory of the commits, the ones of the log rules of the linter (`security/lint_runlog.py`: `executed`, `unresolved`, `Ledger`); this module only asks GitHub for the
log or the file and puts the answer in the form of the diagnosis. Everything costs calls of `gh` (read only) inside the budget of the diagnosis of the cycle; everything that is said goes through the same
cleaning as the rest of the diagnosis; a read that fails says nothing."""
import base64
import json
import re

from github_actions_monitor.integrations import ai_alerts
from github_actions_monitor.security import lint_runlog
from github_actions_monitor.storage import locks

STORE = "executed_refs.json"
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}\Z")
MAX_FILE = 400_000
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
STARTUP_NAMES = ("unknown_needs", "unknown_step_ref", "duplicate_step_id", "invalid_cron", "unknown_key", "invalid_matrix", "invalid_glob", "context_unavailable", "unknown_function", "reusable_call")


def startup_rules(rules=None):
    """The rules of the linter that can explain a run GitHub did not start: only the validity ones that exist in this version, on; every other rule off."""
    from github_actions_monitor.cli import lint_workflows as lw
    rules = {name: dict(value) if isinstance(value, dict) else value for name, value in (rules or lw.settings(None)["rules"]).items()}
    for name in lw.RULES:
        rules[name] = {**rules[name], "enabled": name in STARTUP_NAMES}
    return rules


def explain_file(text, name="workflow.yml", rules=None):
    """["line N: what it is (rule)"] of a workflow file that GitHub refuses to start; empty when the file has nothing of that kind."""
    from github_actions_monitor.cli import lint_workflows as lw
    from github_actions_monitor.security import lint_registry
    out = []
    for found in lw.lint_text(text, name, startup_rules(rules)):
        title = found.get("title") or lint_registry.title_key(found["rule"])
        out.append("line %s: %s (%s)" % (found.get("line"), found.get("detail") or title, found["rule"]))
    return out


def _json(runner, endpoint):
    code, out, _err = runner(["api", endpoint], 60)
    if code != 0:
        return None
    try:
        return json.loads(out)
    except ValueError:
        return None


def _fit(run, step, lines, max_bytes):
    cleaned = ai_alerts.redact("\n".join(lines)).split("\n")
    result = {"run": run, "step": ai_alerts.redact(step, 160), "lines": cleaned}
    while cleaned and len(json.dumps(result, ensure_ascii=False).encode("utf-8")) > max_bytes:
        cleaned.pop(0)
    return result


def startup(owner, repo, url, runner, count=10, max_bytes=1500, rules=None):
    """The diagnosis {"run", "step", "lines"} of a run that did not start, from the workflow file of its commit; None when it cannot be told (nothing is invented)."""
    run = ai_alerts.run_id_of(url)
    if not run or not NAME_RE.match(str(repo)):
        return None
    try:
        info = _json(runner, f"repos/{owner}/{repo}/actions/runs/{run}")
        path, sha = str((info or {}).get("path") or ""), str((info or {}).get("head_sha") or "")
        if not path.startswith(".github/workflows/") or "?" in path or ".." in path or not SHA_RE.match(sha):
            return None
        meta = _json(runner, f"repos/{owner}/{repo}/contents/{path}?ref={sha}")
        if not isinstance(meta, dict) or meta.get("encoding") != "base64":
            return None
        text = base64.b64decode(meta.get("content") or "").decode("utf-8", "replace")[:MAX_FILE]
    except (ValueError, OSError, AttributeError):
        return None
    lines = explain_file(text, path.rsplit("/", 1)[-1], rules)[:count]
    if not lines:
        return None
    return _fit(run, "startup_failure: " + path.rsplit("/", 1)[-1], lines, max_bytes)


def executed(owner, repo, url, runner, folder, count=10, max_bytes=1500):
    """The diagnosis {"run", "step", "lines"} with the references that now ran another commit, from the log of the first job; None when the log cannot be read or nothing moved.
    The commit of each reference is kept in the ledger of the linter (`<folder>/executed_refs.json`)."""
    run = ai_alerts.run_id_of(url)
    if not run or not NAME_RE.match(str(repo)):
        return None
    try:
        jobs = _json(runner, f"repos/{owner}/{repo}/actions/runs/{run}/jobs?per_page=1")
        job = ((jobs or {}).get("jobs") or [{}])[0].get("id")
        if not isinstance(job, int) or isinstance(job, bool):
            return None
        code, log, _err = runner(["api", f"repos/{owner}/{repo}/actions/jobs/{job}/logs"], 90)
    except (ValueError, OSError, AttributeError, IndexError):
        return None
    if code != 0:
        return None
    seen = [(spec, sha) for _n, spec, sha, _raw in lint_runlog.executed(lint_runlog.bounded(str(log)[:lint_runlog.MAX_CHARS]))
            if not SHA_RE.match(spec.rpartition("@")[2])]      # a commit names itself: nothing moves under it
    if not seen:
        return None
    path = folder / STORE
    changes = []
    try:
        with locks.os_lock(path, 5.0):
            ledger = lint_runlog.Ledger(path)
            if ledger.error:
                return None      # a file that cannot be read is never replaced
            for spec, sha in seen:
                before = ledger.observe(f"{repo}:{spec}", sha)      # each repository has its own memory
                if before:
                    changes.append((spec, before, sha))
            ledger.save()
    except (OSError, TimeoutError):
        return None
    if not changes:
        return None
    lines = ["%s ran %s, it ran %s the last time (a moved reference)" % (spec, now[:12], before[:12]) for spec, before, now in changes][:count]
    return _fit(run, "Set up job", lines, max_bytes)


def moved_action(runner, lines, count=3):
    """["owner/repo now lives at ..."] for the actions that the log says GitHub could not resolve: one read of the repository of each (at most `count`), to tell a repository that was renamed or moved from one
    that is gone. Nothing is said when the repository answers under its own name (then the reference is the problem, and the log already says so)."""
    seen = []
    for _number, spec, _kind, _raw in lint_runlog.unresolved([str(line) for line in lines or []]):
        owner_repo = spec.partition("@")[0].split("/")
        pair = (owner_repo[0], owner_repo[1]) if len(owner_repo) >= 2 and all(NAME_RE.match(x) for x in owner_repo[:2]) else None
        if pair and pair not in seen and len(seen) < count:
            seen.append(pair)
    out = []
    for name, repo in seen:
        code, text, error = runner(["api", f"repos/{name}/{repo}"], 60)
        if code == 0:
            try:
                full = str(json.loads(text).get("full_name") or "")
            except (ValueError, AttributeError):
                continue
            if full and full.lower() != f"{name}/{repo}".lower():
                out.append(f"{name}/{repo} now lives at {full} (the action was moved or renamed)")
        elif "404" in (error or "") or "not found" in (error or "").lower():
            out.append(f"{name}/{repo} is not there any more (deleted, renamed or made private)")
    return out
