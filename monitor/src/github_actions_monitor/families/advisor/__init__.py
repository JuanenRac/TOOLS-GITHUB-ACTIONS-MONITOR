# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Advisor: help from the AI of the monitor on everything the sentinels find (advisor_engine.py does the work, tasks/ has one module for each kind of work). Off by default.

Rules answer first and cost nothing: the findings of every panel are grouped when they repeat, ordered by how much they matter and told with what to do. A model is asked only when a person presses the
button (or, with `ai.advisor.auto`, for what needs attention now), inside the caps of the AI and inside a share of its own, so that the red runs keep priority. It reads what the monitor already has: no extra
call to GitHub, and nothing is ever written, dismissed or closed."""
import re

from github_actions_monitor.families.declare import Family, Route, Setting

PANELS = ("a1", "a3", "a4", "a5", "a6", "a7", "a9", "a10", "a11", "a12", "a13", "collab", "security", "delivery", "supply", "monitor")
PANEL_RE = re.compile(r"^(?:" + "|".join(PANELS) + r")\Z")


def _engine():
    from github_actions_monitor.families.advisor import advisor_engine as engine
    return engine


def _view(request):
    return _engine().view(request.config)


def _ask(request):
    return _engine().ask_group(request.config, request.body.get("id"))


def _vote(request):
    return _engine().vote(request.config, request.body.get("id"), request.body.get("useful"), request.body.get("reset") is True)


def _digest(request):
    return _engine().digest_now(request.config)


def _tick(config, data):
    _engine().tick(config, data)


def _s(key, kind, bounds=None, secure=False, unit=None):
    return Setting("ai", "ai_advisor", "ai.advisor." + key, kind, bounds=bounds, restart=False, secure=secure, unit=unit)


FAMILY = Family(
    "advisor",
    defaults={"ai": {"advisor": {"enabled": False, "panels_off": [], "auto": False, "digest": False, "daily_limit": 20, "panel_daily_limit": 5, "share_percent": 50, "daily_cost_limit": 0.2,
                                 "min_useful_percent": 60}}},
    settings=(_s("enabled", "bool", secure=True), _s("panels_off", "names", PANEL_RE), _s("auto", "bool", secure=True), _s("digest", "bool", secure=True),
              _s("daily_limit", "int", (0, 500), unit="calls"), _s("panel_daily_limit", "int", (1, 100), unit="calls"), _s("share_percent", "int", (1, 100), unit="%"),
              _s("daily_cost_limit", "float", (0.0, 100000.0)), _s("min_useful_percent", "int", (0, 100), unit="%")),
    routes=(
        Route("GET", "/api/advisor", _view, "what the sentinels found, grouped and ordered (ai.advisor.enabled): panel, repositories, how urgent, what to do by rules, the answer of the AI when it was asked, the digest of the day and the calls and cost against their caps; read only, no model is called"),
        Route("POST", "/api/advisor/ask", _ask, "ask the AI about one group of findings; body {id}; counts against ai.daily_limit and the caps of ai.advisor; nothing is done on GitHub",
              role="maintainer", this_computer=True, exempt="only asks the model about findings the monitor already has: nothing of the monitor or of GitHub changes", max_body=256),
        Route("POST", "/api/advisor/vote", _vote, "say whether an answer of the advisor was useful; body {id, useful} or {reset: true}; under ai.advisor.min_useful_percent it stops asking by itself",
              role="maintainer", exempt="only a vote kept on this computer: nothing of the monitor or of GitHub changes", max_body=256),
        Route("POST", "/api/advisor/digest", _digest, "ask the AI now for the summary of the day (what happened, what needs a person, what can wait); counts against the caps",
              role="maintainer", this_computer=True, exempt="only asks the model for a summary: nothing of the monitor or of GitHub changes", max_body=64),
    ),
    ticks=(_tick,),
)
