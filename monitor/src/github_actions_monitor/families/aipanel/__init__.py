# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The panel of the AI: what the AI of the monitor has said (analyses of red runs, advice, summaries, answers to messages), kept with a bound, with what it has spent today against its caps, in a tab of
the page and on a wall screen (panel_engine.py does the work). Off by default, and so is showing it on a wall and, separately, writing to it from a wall.

Everything this part adds to the monitor is declared in FAMILY (families/declare.py says what each field is). Its texts go in i18n/<language>.json and its page in page.js and page.css,
all inside this folder."""
from github_actions_monitor.families.declare import Family, Route, Setting


def _engine():
    from github_actions_monitor.families.aipanel import panel_engine as engine
    return engine


def _view(request):
    return _engine().view(request.config)


def _clear(request):
    return _engine().clear()


def _wall_ask(request):
    return _engine().wall_ask(request.config, request.body.get("message"), request.body.get("history"), request.user)


def _s(key, kind, bounds=None, secure=False, unit=None):
    return Setting("ai", "ai_panel", "ai.panel." + key, kind, bounds=bounds, restart=False, secure=secure, unit=unit)


FAMILY = Family(
    "aipanel",
    defaults={"ai": {"panel": {"enabled": False, "history": 100, "keep_days": 7, "wall": False, "wall_write": False, "wall_daily_limit": 10}}},
    settings=(_s("enabled", "bool", secure=True), _s("history", "int", (10, 500)), _s("keep_days", "int", (1, 90), unit="d"), _s("wall", "bool", secure=True),
              _s("wall_write", "bool", secure=True), _s("wall_daily_limit", "int", (0, 200), unit="calls")),
    routes=(
        Route("GET", "/api/aipanel", _view, "what the AI of the monitor has said (ai.panel.enabled): analyses of red runs, advice, summaries and answers to messages, newest first, and what it has spent today against its caps; read only, no model is called"),
        Route("POST", "/api/aipanel/clear", _clear, "the history of the panel of the AI is emptied", this_computer=True, audit="ai_panel_clear", max_body=64),
        Route("POST", "/api/screens/ai", _wall_ask, "a message typed on the wall screen /screen/ai (ai.panel.wall_write, off by default): body {message, history}; the AI reads only what a wall screen may show, spends from a cap of its own and from the budget of the AI, and can only leave a proposal that a person approves on the computer",
              role="viewer", audit="ai_wall_chat", max_body=6000),
    ),
)
