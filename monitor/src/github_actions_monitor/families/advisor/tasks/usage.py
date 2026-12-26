# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Consumption and risk of GitHub Actions (panel A7 and the idle forks of A6): spikes, repositories that run very often, budgets, quota and Actions left enabled where nothing uses them. Accounts can be
suspended for abuse of Actions, so these warnings come early."""
from github_actions_monitor.families.advisor import tasks

PANELS = ("a7",)
QUESTION = ("These are figures of the consumption of GitHub Actions of one account, which can be suspended for abusive use. Say what is unusual, the most likely cause (schedules, workflows that trigger "
            "each other or touch other repositories, retries, large matrices) and the concrete change that lowers it. Say what cannot be known from the figures.")
SPIKE_MINUTES = 60      # a day under this is never a spike
SPIKES_LISTED = 10      # when more repositories than this are above their usual day, the biggest are listed and the account is told as a whole
SPIKE_TIMES = 3         # of the average day of the rest of the week
MANY_RUNS = 40          # runs in a day of one repository


def findings(ctx):
    out = []
    snap = ctx["snapshot"] or {}
    a7 = snap.get("a7") or {}
    spikes = []
    for row in a7.get("rows") or []:
        day, week, runs = row.get("min24") or 0, row.get("min7d") or 0, row.get("runs24") or 0
        usual = max(0, week - day) / 6
        facts = [f"last 24 h: {day} min, {runs} runs", f"last 7 days: {week} min"]
        if day >= SPIKE_MINUTES and day > SPIKE_TIMES * usual:
            spikes.append((day - usual, row.get("repo"), day, usual, facts))
        elif runs >= MANY_RUNS:
            out.append(tasks.finding("a7", "many_runs", row.get("repo"), f"{runs} runs in 24 h ({day} min)", facts=facts))
    runs_of = {row.get("repo"): row.get("runs24") or 0 for row in a7.get("rows") or []}
    spikes.sort(key=lambda s: -s[0])
    if len(spikes) > SPIKES_LISTED:
        total = [f"{len(spikes)} repositories are far above their usual day: {sum(s[2] for s in spikes)} min in 24 h against about {round(sum(s[3] for s in spikes))} min; the {SPIKES_LISTED} biggest are listed"]
    else:
        total = []
    for _extra, repo, day, usual, facts in spikes[:SPIKES_LISTED]:
        # one day far above the usual is what a release or a batch of pushes looks like: it is urgent only when the repository also ran very many times (a loop, retries, a schedule)
        out.append(tasks.finding("a7", "spike", repo, f"{day} min in 24 h against about {round(usual)} min on a usual day", level="bad" if runs_of.get(repo, 0) >= MANY_RUNS else "warn", facts=total + facts))
    for row in a7.get("budget") or []:
        if row.get("level") != "ok":
            out.append(tasks.finding("a7", "budget", row.get("ecosystem"), f"{row.get('used')} of {row.get('limit')} min ({row.get('period')})", level="bad" if row.get("level") == "over" else "warn"))
    rate = snap.get("rate") or {}
    if rate.get("limit") and (rate.get("remaining") or 0) < rate["limit"] * 0.2:
        out.append(tasks.finding("a7", "quota", "GitHub API", f"{rate.get('remaining')} of {rate.get('limit')} requests left this hour"))
    for repo in ((snap.get("a6") or {}).get("forks_idle")) or []:
        out.append(tasks.finding("a7", "idle_actions", repo, "Actions is enabled and nothing uses it", level="info"))
    return out
