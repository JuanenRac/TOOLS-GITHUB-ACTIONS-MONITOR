#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The verdict of a run in four states, and the advisory mode that never fails a build.

  clear    everything was read and nothing reaches `warn`
  review   everything was read and there are findings of `warn` that a person should look at
  block    at least one finding of `bad`
  unknown  something could not be read: the run says nothing about it, it is NEVER `clear`

`block` wins over `unknown`; `unknown` wins over `review` and `clear`. A rule that only informs (`archived_action`) never moves the verdict."""
STATES = ("clear", "review", "block", "unknown")


def decide(findings, unread=0):
    seen = {f["severity"] for f in findings if f["rule"] != "archived_action"}
    if "bad" in seen:
        return "block"
    if unread:
        return "unknown"
    return "review" if "warn" in seen else "clear"


def exit_code(state, advisory=False, fail_on_hit=False, unread=0, not_read_code=2):
    """The exit code of a run: 0 in advisory mode (the verdict is still printed), else the usual one."""
    if advisory:
        return 0
    if fail_on_hit:
        return 1
    return not_read_code if unread else 0
