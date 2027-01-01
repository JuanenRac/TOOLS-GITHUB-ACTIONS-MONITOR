#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What can reach what in one workflow, for defence only: jobs that can never run, the simulation of `if:` for a run started by an outsider (is there a gate?), the three questions of a job
(who opens it, whose content it takes, whether it runs) and the attack path entry -> way -> reach. Nothing is executed. Every statement is `proven` (the file says it), `assumed` (it follows
unless something the file does not say stops it) or `unknown`."""
import re

from github_actions_monitor.security import lint_expr, lint_tree

RULES = ("unreachable_job", "attack_path")
PROVEN, ASSUMED, UNSURE = "proven", "assumed", "unknown"
OUTSIDER_EVENTS = ("pull_request_target", "issue_comment", "issues", "workflow_run", "discussion", "discussion_comment", "pull_request_review", "pull_request_review_comment", "fork", "watch")
PR_CHECKOUT_RE = re.compile(r"github\.(?:head_ref|event\.pull_request\.head\.(?:sha|ref)|event\.workflow_run\.head_(?:sha|branch))|refs/pull/")
OUTSIDE_TEXT_RE = re.compile(r"\$\{\{\s*github\.(?:event\.(?:issue|pull_request|comment|review|discussion)\.(?:title|body)|event\.head_commit\.message|head_ref|event\.pull_request\.head\.(?:ref|label))\b")
SECRET_RE = re.compile(r"\bsecrets\.(?!GITHUB_TOKEN\b)([A-Za-z0-9_]{1,100})")
OWN_RE = re.compile(r"github\.(repository_owner|repository)\s*==\s*'([^']{1,140})'")
STATUS_RE = re.compile(r"\b(?:always|failure|cancelled)\s*\(")


def outsider(event):
    """The context of a run that somebody without any right on the repository starts with `event`."""
    return {"github.event_name": event, "github.repository": "owner/repo", "github.repository_owner": "owner", "github.actor": "outsider", "github.triggering_actor": "outsider",
            "github.event.pull_request.head.repo.fork": True, "github.event.pull_request.head.repo.full_name": "outsider/repo", "github.event.pull_request.head.repo.owner.login": "outsider",
            "github.event.pull_request.user.login": "outsider", "github.event.pull_request.author_association": "NONE", "github.event.comment.author_association": "NONE",
            "github.event.issue.author_association": "NONE", "github.event.review.author_association": "NONE", "github.event.sender.login": "outsider", "success()": True}


def never_runs(root):
    """{job name: why} of the jobs that no event of the workflow can start: `condition` (their `if:` is false for every event) or `needs` (a job they wait for never runs)."""
    events = list(lint_tree.events(root))
    jobs = lint_tree.jobs(root)
    out = {}
    for name, job in jobs:
        contexts = [{"github.event_name": event} for event in events if event != "workflow_call"]
        if "workflow_call" in events:
            contexts = [{}]      # the event is the one of the caller
        if contexts and all(lint_expr.condition(job, context) is False for context in contexts):
            out[name] = "condition"
    changed = True
    while changed:
        changed = False
        for name, job in jobs:
            needs = job.get("needs")
            own = job.get("if")
            if name in out or needs is None or (own is not None and STATUS_RE.search(own.value)):
                continue
            if any(other in out for other in needs.items()):
                out[name] = "needs"
                changed = True
    return out


def _named(job):
    """The repository and the owner that the `if:` of a job names."""
    condition = job.get("if")
    out = {}
    for key, value in OWN_RE.findall(str(condition.value) if condition is not None else ""):
        out["github." + key] = value
    return out


def gate(job, events):
    """(answer, certainty, events that pass) to "can an outsider start this job?": "open", "closed" or "unknown"."""
    entries = [event for event in events if event in OUTSIDER_EVENTS or event == "pull_request"]
    if not entries:
        return "closed", ASSUMED, []
    own = _named(job)      # `if: github.repository == 'acme/app'` is about the real repository, not about the placeholder
    results = {event: lint_expr.condition(job, dict(outsider(event), **own)) for event in entries}
    if job.get("environment") is not None:      # an environment may or may not ask for an approval: the file does not say
        return "unknown", UNSURE, [e for e, r in results.items() if r is not False]
    passing = [event for event, result in results.items() if result is True]
    if passing:
        return "open", PROVEN if job.get("if") is None else ASSUMED, passing
    if all(result is False for result in results.values()):
        return "closed", PROVEN, []
    return "unknown", UNSURE, [e for e, r in results.items() if r is not False]


def _texts(node):
    yield node.key, node.value
    for kid in node.kids:
        yield from _texts(kid)


def content(job):
    """The ways content of an outsider gets into a job: "checkout" of a pull request, "text" pasted into a script."""
    ways = []
    for step in lint_tree.steps(job):
        uses, given, run = step.get("uses"), step.get("with"), step.get("run")
        ref = given.get("ref") if given else None
        if uses and uses.value.startswith("actions/checkout") and ref and PR_CHECKOUT_RE.search(ref.value):
            ways.append("checkout")
        if run and (OUTSIDE_TEXT_RE.search(run.value) or ("gh pr checkout" in run.value)):
            ways.append("text" if OUTSIDE_TEXT_RE.search(run.value) else "checkout")
    return sorted(set(ways))


def reach(root, job):
    """What a job could give away: "secrets", "write" (a token that writes), "self_hosted"."""
    out = []
    if any(SECRET_RE.search(value or "") for _key, value in _texts(job)) or (job.get("secrets") is not None and job.get("secrets").value == "inherit"):
        out.append("secrets")
    permissions = job.get("permissions") or root.get("permissions")
    if permissions is not None and (permissions.value == "write-all" or "write" in permissions.value or any(kid.value == "write" for kid in permissions.kids)):
        out.append("write")
    runner = job.get("runs-on")
    if runner is not None and any("self-hosted" in item for item in runner.items()):
        out.append("self_hosted")
    return out


def questions(text):
    """[{"job", "line", "gate", "content", "runs"}] with `{"answer", "certainty"}` in each of the three; empty when the shape of the file cannot be read."""
    root, sure = lint_tree.parse(str(text)[:1048576].replace("\r\n", "\n").split("\n")[:20000])
    if not sure:
        return []
    events, dead, out = lint_tree.events(root), never_runs(root), []
    for name, job in lint_tree.jobs(root):
        answer, certainty, passing = gate(job, events)
        ways = content(job)
        runs = ("no", PROVEN) if name in dead else ("yes", ASSUMED) if job.get("if") is None and job.get("needs") is None else ("unknown", UNSURE)
        out.append({"job": name, "line": job.line, "gate": {"answer": answer, "certainty": certainty, "events": passing},
                    "content": {"answer": ",".join(ways) or "own", "certainty": PROVEN if ways else ASSUMED}, "runs": {"answer": runs[0], "certainty": runs[1]}})
    return out


def paths(root):
    """[(job node, events, ways, reach, score, certainty)] of the jobs where an outsider's entry, a way in and something to reach meet. Score: 1 per way and per reach, secrets count twice."""
    events, dead, out = lint_tree.events(root), never_runs(root), []
    privileged = [event for event in events if event in OUTSIDER_EVENTS]
    for name, job in lint_tree.jobs(root):
        if name in dead or not privileged:
            continue
        answer, certainty, passing = gate(job, {event: None for event in privileged})
        ways, targets = content(job), reach(root, job)
        if answer == "closed" or not ways or not targets:
            continue
        score = len(ways) + len(targets) + (1 if "secrets" in targets else 0)
        out.append((job, passing, ways, targets, score, PROVEN if answer == "open" and certainty == PROVEN else ASSUMED if answer == "open" else UNSURE))
    return out


def behind_gates(findings, lines):
    """The same findings, those about triggers and injection of a job that no outsider can start lowered to information. Only a proven gate: an `if:` that is false for every outside event."""
    root, sure = lint_tree.parse(lines)
    if not sure:
        return findings
    events = lint_tree.events(root)
    spans = []
    for _name, job in lint_tree.jobs(root):
        answer, certainty, _passing = gate(job, events)
        if answer == "closed" and certainty == PROVEN:
            spans.append((job.line, lint_expr._last(job)))
    return [{**f, "severity": "info"} if f["category"] in ("triggers", "injection") and f["rule"] != "hidden_unicode" and any(a <= f["line"] <= b for a, b in spans) else f for f in findings]


def scan(lines, add, on):
    if not on:
        return
    root, sure = lint_tree.parse(lines)
    if not sure:
        return
    if "unreachable_job" in on:
        dead = never_runs(root)
        for name, job in lint_tree.jobs(root):
            if name in dead:
                add("unreachable_job", job.line, name[:100], kind=dead[name])
    if "attack_path" in on:
        for job, events, ways, targets, score, certainty in paths(root):
            add("attack_path", job.line, "%s > %s > %s" % (",".join(events), ",".join(ways), ",".join(targets)), severity=None if score >= 3 else "warn", kind=certainty)
