# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Slow and flaky workflows (panel A12): probable cause, from the durations and the steps the monitor measured, and what to change."""
from github_actions_monitor.families.advisor import tasks

PANELS = ("a12",)
QUESTION = ("These workflows are slower than usual or pass and fail on the same commit. From the step durations say the most likely cause and the concrete change (cache, matrix, timeouts, a test that "
            "depends on time or network). Say what cannot be known from the figures.")


def _steps(analytics, repo, workflow):
    mine = [s for s in (analytics or {}).get("steps") or [] if s.get("repo") == repo and s.get("workflow") == workflow]
    return [f"step {s.get('step')}: usually {round(s.get('p50') or 0)} s, 95% under {round(s.get('p95') or 0)} s" for s in sorted(mine, key=lambda s: -(s.get("p50") or 0))[:4]]


def findings(ctx):
    a, out = ctx["analytics"] or {}, []
    for r in a.get("slower") or []:
        name = r.get("workflow") or r.get("name")
        out.append(tasks.finding("a12", "slow", r.get("repo"), f"{name}: {round(r.get('p50') or 0)} s against {round(r.get('usual') or 0)} s usual", facts=_steps(a, r.get("repo"), name)))
    for r in a.get("flaky") or []:
        out.append(tasks.finding("a12", "flaky", r.get("repo"), f"{r.get('workflow')}: {r.get('flaky')} of {r.get('total')} runs passed only on a retry", facts=_steps(a, r.get("repo"), r.get("workflow"))))
    return out
