# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Who spends the allowance: the trend of the consumption of the account against the consumption of the monitor itself. Standard library only.

At every cycle the monitor notes the calls left of each allowance it reads (the free `rate_limit` call: the user's, and the ones of the GitHub App or the second account) and how many calls that COST
allowance it has made itself (an answer 304 and `rate_limit` cost none). Inside the same hourly window (the same renewal time) the drops of all of them are what the account spent and the monitor's own
calls are what it spent of that, never more than the whole: the rest is spent by OTHER tools (GitHub does not say which). When the monitor's share is small and the rest is
large the page and the brief say so, so the person knows where the allowance goes. Nothing is stored on disk and no call is made.
"""
from collections import deque

_HIST = {}                # source -> samples
MIN_MINUTES = 5           # not before five minutes of samples inside one window
OTHERS_PER_HOUR = 300     # calls an hour spent by others from which it is worth saying so


def note(remaining, limit, reset, own_calls, now, source="user"):
    """One sample of one allowance; `own_calls` = the running count of the calls of the monitor that cost allowance."""
    if not isinstance(remaining, int) or isinstance(remaining, bool):
        return
    _HIST.setdefault(source, deque(maxlen=240)).append({"t": float(now), "left": remaining, "limit": limit, "reset": reset, "own": int(own_calls)})


def _window(samples):
    """(minutes, first, last) of the samples of the current window of one allowance, or None when there are not enough."""
    if len(samples) < 2:
        return None
    last = samples[-1]
    window = [s for s in samples if s["reset"] == last["reset"]]
    minutes = (last["t"] - window[0]["t"]) / 60
    return (minutes, window[0], last) if len(window) > 1 and minutes >= MIN_MINUTES else None


def trend(now=None):
    """{"minutes", "own_per_hour", "all_per_hour", "others_per_hour", "others_warn"} over the current windows, or {} when there are not enough samples."""
    windows = [w for w in map(_window, _HIST.values()) if w]
    if not windows:
        return {}
    minutes, first, last = max(windows, key=lambda w: w[0])
    spent = sum(max(0, a["left"] - b["left"]) / (m / 60) for m, a, b in windows)
    own = min(spent, max(0, last["own"] - first["own"]) / (minutes / 60))      # the account cannot spend less than the monitor: what is counted twice or late is cut
    others = spent - own
    out = {"minutes": round(minutes), "own_per_hour": round(own), "all_per_hour": round(spent), "others_per_hour": round(others)}
    out["others_warn"] = out["others_per_hour"] >= OTHERS_PER_HOUR and out["others_per_hour"] > 3 * max(1, out["own_per_hour"])
    return out


def reset():
    _HIST.clear()
