# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Triage: the AI of the monitor looks at each new real red run by itself, once, inside its own caps, and puts what it found next to the alert (triage_engine.py does the work). Off by default.

Everything this part adds to the monitor is declared in FAMILY (families/declare.py says what each field is). Its texts go in i18n/<language>.json and its page in page.js and page.css,
all inside this folder."""
from github_actions_monitor.families.declare import Family, Route, Setting


EXPLAIN_PATH = "/api/triage/explain"      # the command `ai explain` asks here


def _engine():
    from github_actions_monitor.families.triage import triage_engine as engine
    return engine


def _view(request):
    return _engine().view(request.config)


def _vote(request):
    return _engine().vote(request.config, request.body.get("id"), request.body.get("useful"), request.body.get("reset") is True)


def _lesson(request):
    return _engine().decide_lesson(request.config, request.body.get("id"), request.body.get("action"))


def _explain(request):
    return _engine().explain_now(request.config, request.body.get("repo"), request.body.get("run"))


def _tick(config, data):
    _engine().tick(config, data)


def _s(key, kind, bounds=None, secure=False, unit=None):
    return Setting("ai", "ai_auto", "ai.auto." + key, kind, bounds=bounds, restart=False, secure=secure, unit=unit)


FAMILY = Family(
    "triage",
    defaults={"ai": {"auto": {"enabled": False, "daily_limit": 100, "repo_daily_limit": 10, "daily_cost_limit": 0.5, "max_per_cycle": 3, "history": 5, "min_useful_percent": 60,
                              "propose_lessons": True, "notify": True, "changes": True}}},
    settings=(_s("enabled", "bool", secure=True), _s("daily_limit", "int", (0, 500), unit="calls"), _s("repo_daily_limit", "int", (1, 100), unit="calls"),
              _s("daily_cost_limit", "float", (0.0, 100000.0)), _s("max_per_cycle", "int", (1, 10)), _s("history", "int", (0, 10)), _s("min_useful_percent", "int", (0, 100), unit="%"),
              _s("propose_lessons", "bool"), _s("notify", "bool"), _s("changes", "bool")),
    routes=(
        Route("GET", "/api/triage", _view, "the automatic analyses of the red runs (ai.auto.enabled): cause, where, what to do, confidence, the quoted line and whether it is in the log, the advice of the rules next to it, the calls and cost of today against their caps, the votes and the proposed lessons; read only"),
        Route("POST", "/api/triage/vote", _vote, "say whether an analysis was useful; body {id, useful} or {reset: true} to forget the votes; under ai.auto.min_useful_percent the automatic analysis stops",
              role="maintainer", exempt="only a vote kept on this computer: nothing of the monitor or of GitHub changes", max_body=256),
        Route("POST", "/api/triage/lesson", _lesson, "approve or reject a lesson proposed from a red run that a later commit fixed; body {id, action: approve|reject}; approving needs lessons.allow_write",
              role="admin", this_computer=True, audit="triage_lesson", max_body=256),
        Route("POST", EXPLAIN_PATH, _explain, "analyse one failed run now; body {repo, run}; counts against ai.daily_limit like any question to the AI, nothing is run on GitHub",
              role="maintainer", this_computer=True, exempt="only asks the model about one failed run: nothing of the monitor or of GitHub changes", max_body=256),
    ),
    ticks=(_tick,),
)
