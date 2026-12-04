# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The runs that are in progress, followed closely: run, jobs and steps with their state, what each job waits for, its runner, its annotations and, once a job has ended, the log of each step
(follow_engine.py does the work). Off by default; it only reads while somebody has the list open.

Everything this part adds to the monitor is declared in FAMILY (families/declare.py says what each field is). Its texts go in i18n/<language>.json and its page in page.js and page.css,
all inside this folder."""
from github_actions_monitor.families.declare import Family, Route, Setting


def _engine():
    from github_actions_monitor.families.follow import follow_engine as engine
    return engine


def _view(request):
    return _engine().FOLLOWER.view(request.config)


def _now(request):
    return _engine().FOLLOWER.check_now(request.config)


def _log(request):
    return _engine().FOLLOWER.step_log(request.config, request.body.get("repo"), request.body.get("run"), request.body.get("job"), request.body.get("step"))


def _s(key, kind, bounds=None, secure=False, unit=None):
    return Setting("follow", "follow", "follow." + key, kind, bounds=bounds, restart=False, secure=secure, unit=unit)


FAMILY = Family(
    "follow",
    defaults={"follow": {"enabled": False, "interval_s": 8, "max_runs": 5, "max_calls_per_hour": 600, "quota_floor": 1000, "dependencies": True, "annotations": False, "step_logs": False,
                         "wake_on_webhook": False}},
    settings=(_s("enabled", "bool", secure=True), _s("interval_s", "int", (5, 60), unit="s"), _s("max_runs", "int", (1, 15)), _s("max_calls_per_hour", "int", (60, 3000)), _s("quota_floor", "int", (0, 5000)),
              _s("dependencies", "bool"), _s("annotations", "bool", secure=True), _s("step_logs", "bool", secure=True), _s("wake_on_webhook", "bool")),
    settings_tabs=(("follow", "traffic"),),
    routes=(Route("GET", "/api/follow", _view, "the runs in progress as the follower holds them: jobs, steps, what each job waits for, runner, annotations; it makes the follower go on while somebody asks"),
            Route("POST", "/api/follow/now", _now, "read the followed runs now, without waiting for the next turn (at most once every 5 seconds)", role="maintainer",
                  exempt="only brings the next reading forward: nothing of the monitor or of GitHub changes", max_body=64),
            Route("POST", "/api/follow/log", _log, "the last lines, cleaned, of one step of a job that has ended; body {repo, run, job, step} (follow.step_logs)", role="maintainer",
                  exempt="reads the log of one finished job: nothing of the monitor or of GitHub changes", max_body=512)),
)
