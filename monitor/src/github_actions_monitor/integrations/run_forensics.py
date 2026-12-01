# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Two more things a red run can say about its own workflow, read when the diagnosis of an alert is made (`ai_alerts.diagnose.enabled`; each one has its own switch, both off):

  startup_lint     (`ai_alerts.diagnose.startup_lint`) a run that GitHub did not start (`startup_failure`) has no log: the workflow file of that commit is read and checked with the validity rules of the linter,
                   so the alert names the line that stopped it (a job that needs another that is not there, a repeated step id, a schedule GitHub cannot follow...)
  executed_refs    (`ai_alerts.diagnose.executed_refs`) the log of the first job says which commit each action really ran (`Download action repository 'owner/repo@v4' (SHA:...)`): the commit is kept per
                   repository and a tag or branch that now ran ANOTHER commit than the last time is named in the alert (a mutable reference seen moving). Without the log nothing is said.
                   The same switch tells, for a red run whose log says an action could not be resolved, whether the repository of that action was renamed or is gone (one read each, at most three).

Both cost calls of `gh` (read only) inside the budget of the diagnosis of the cycle; everything that is said goes through the same cleaning as the rest of the diagnosis; a read that fails says nothing."""
import base64
import json
import re
import time

from github_actions_monitor.integrations import ai_alerts
from github_actions_monitor.security import private_io
from github_actions_monitor.storage import locks

DOWNLOAD_RE = re.compile(r"Download action repository '([A-Za-z0-9._-]{1,100}/[A-Za-z0-9._/-]{1,150})@([^'\s]{1,200})' \(SHA:([0-9a-f]{40})\)")
UNRESOLVED_RE = re.compile(r"Unable to resolve action [`']([A-Za-z0-9._-]{1,100})/([A-Za-z0-9._-]{1,100})(?:/[^@`'\s]{0,150})?@[^`'\s]{1,200}[`']")
STORE = "executed_refs.json"
MAX_REPOS, MAX_REFS = 200, 200
MAX_LOG = 200_000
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
    cleaned = ai_alerts.redact("\n".join(lines)).split("\n")
    result = {"run": run, "step": ai_alerts.redact("startup_failure: " + path.rsplit("/", 1)[-1], 160), "lines": cleaned}
    while cleaned and len(json.dumps(result, ensure_ascii=False).encode("utf-8")) > max_bytes:
        cleaned.pop(0)
    return result


def parse_setup(log):
    """{(action, ref): sha} of every action the log says it downloaded; only the first mention of each counts."""
    found = {}
    for match in DOWNLOAD_RE.finditer(str(log or "")[:MAX_LOG]):
        found.setdefault((match.group(1), match.group(2)), match.group(3))
    return found


def moved(store, repo, seen):
    """[(action, ref, before, now)] of the mutable references (a tag or a branch, not a commit) whose commit is not the one seen last time, and the store with what was seen now."""
    kept = store.setdefault("repos", {}).setdefault(repo, {})
    out = []
    for (action, ref), sha in seen.items():
        if SHA_RE.match(ref):
            continue      # pinned by commit: it cannot move
        key = f"{action}@{ref}"
        before = (kept.get(key) or {}).get("sha")
        if before and before != sha:
            out.append((action, ref, before, sha))
        if key in kept or len(kept) < MAX_REFS:
            kept[key] = {"sha": sha, "seen": int(time.time())}
    if len(store["repos"]) > MAX_REPOS:
        for name in sorted(store["repos"], key=lambda n: max([v.get("seen", 0) for v in store["repos"][n].values()] or [0]))[:len(store["repos"]) - MAX_REPOS]:
            store["repos"].pop(name, None)
    return out


def moved_action(runner, lines, count=3):
    """["owner/repo now lives at ..."] for the actions that the log says GitHub could not resolve: one read of the repository of each (at most `count`), to tell a repository that was renamed or moved from one that is
    gone. Nothing is said when the repository answers under its own name (then the reference is the problem, and the log already says so)."""
    seen, out = [], []
    for line in lines or []:
        for match in UNRESOLVED_RE.finditer(str(line)):
            pair = (match.group(1), match.group(2))
            if pair not in seen and len(seen) < count:
                seen.append(pair)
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


def executed(owner, repo, url, runner, folder, count=10, max_bytes=1500):
    """The diagnosis {"run", "step", "lines"} with the references that now ran another commit, from the log of the first job; None when the log cannot be read or nothing moved."""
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
    seen = parse_setup(log if code == 0 else "")
    if not seen:
        return None
    path = folder / STORE
    try:
        with locks.os_lock(path, 5.0):
            try:
                store = json.loads(path.read_text(encoding="utf-8"))
                store = store if isinstance(store, dict) else {}
            except (OSError, ValueError):
                store = {}
            changes = moved(store, repo, seen)
            private_io.write_private(path, json.dumps(store, ensure_ascii=False))
    except (OSError, TimeoutError):
        return None
    if not changes:
        return None
    lines = ["%s@%s ran %s, it ran %s the last time (a moved reference)" % (action, ref, now[:12], before[:12]) for action, ref, before, now in changes][:count]
    result = {"run": run, "step": "Set up job", "lines": ai_alerts.redact("\n".join(lines)).split("\n")}
    while result["lines"] and len(json.dumps(result, ensure_ascii=False).encode("utf-8")) > max_bytes:
        result["lines"].pop(0)
    return result
