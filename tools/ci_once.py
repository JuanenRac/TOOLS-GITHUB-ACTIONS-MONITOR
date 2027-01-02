#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Runs the suite once for each tree: a push to main or of a tag whose files already have a green run of ci.yml does not repeat it.

  python tools/ci_once.py

It prints `run=true` or `run=false` (also to $GITHUB_OUTPUT). The answer is `false` only for a `push` whose git tree is the one of a finished, successful run of ci.yml: the tag of a release on the
commit main already tested, or a merge that adds nothing to what its pull request tested. A pull request and a run asked by hand always run, and so does everything that cannot be told."""
import json
import os
import subprocess
import sys


def already_green(runs, tree, own_id):
    """The id of a successful run, other than this one, whose head commit has the tree `tree`; 0 when there is none."""
    for run in runs if isinstance(runs, list) else []:
        head = run.get("head_commit") if isinstance(run, dict) else None
        if tree and isinstance(head, dict) and head.get("tree_id") == tree and run.get("conclusion") == "success" and str(run.get("id")) != str(own_id):
            return run.get("id")
    return 0


def ask(env, run=subprocess.run):
    """False when the suite is already known to pass on these very files."""
    if env.get("GITHUB_EVENT_NAME") != "push":
        return True
    try:
        tree = run(["git", "rev-parse", "HEAD^{tree}"], capture_output=True, text=True, timeout=60, check=True).stdout.strip()
        answer = run(["gh", "api", f"repos/{env['GITHUB_REPOSITORY']}/actions/workflows/ci.yml/runs?status=success&per_page=50"], capture_output=True, text=True, timeout=60, check=True).stdout
        found = already_green(json.loads(answer).get("workflow_runs"), tree, env.get("GITHUB_RUN_ID"))
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, AttributeError):
        return True      # what cannot be told is tested
    if found:
        print(f"the tree {tree} passed in the run {found}: the suite is not repeated", file=sys.stderr)
    return not found


def main(env=None):
    env = os.environ if env is None else env
    line = "run=" + ("true" if ask(env) else "false")
    print(line)
    if env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
