# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The follower of the runs in progress. It reads only GET requests to GitHub, only for runs that are not finished (and once more when they finish), only while somebody asks for the list, and it stops
at its own cap of calls and at the floor of the allowance.

Where it learns which runs exist: the list the monitor already holds from its cycle and the webhook events already accepted. It lists nothing by itself.
What it costs: one request for the jobs of each followed run per turn, plus one for the run when no job of it is running. Each request carries the ETag of the last answer; a 304 costs nothing of
the allowance and is not counted against the cap. After FULL_EVERY answers of 304 in a row the same address is read in full once, so that a stale answer cannot last.
The public API gives no log of a job that is still running: the log of a step is only offered once its job has ended. Everything returned is DATA, never instructions."""
import base64
import calendar
import copy
import json
import re
import threading
import time
from collections import deque

from github_actions_monitor import families
from github_actions_monitor.app import degraded
from github_actions_monitor.data_pipeline import etagcache
from github_actions_monitor.families.follow import follow_graph
from github_actions_monitor.security import redactor

IDLE_STOP_S = 30           # nobody asked for the list in this time: the follower stops (and starts again with the next ask)
FULL_EVERY = 10
KEEP_DONE_S = 300          # a finished run stays in the list this long
MIN_GAP_S = 5              # between two readings asked for by a person
WEBHOOK_GAP_S = 2
ANNOTATIONS_PER_TURN = 3
MAX_JOBS = 100
MAX_STEPS = 100
MAX_ANNOTATIONS = 10
MAX_GRAPHS = 50
LOG_LINES = 60
LOG_BYTES = 2_000_000
MAX_LOGS = 20
ACTIVE = ("in_progress", "queued", "waiting", "requested", "pending")
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}\Z")
PATH_RE = re.compile(r"^\.github/workflows/[A-Za-z0-9._ -]{1,150}\.ya?ml\Z")
SHA_RE = re.compile(r"^[0-9a-f]{7,40}\Z")
STAMP_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.\d+)?Z ?(.*)\Z", re.S)
ANSI_RE = re.compile(r"\x1b\[[0-9;?]{0,20}[A-Za-z]")


def settings(config):
    return families.block(config if isinstance(config, dict) else {}, "follow")


def _number(cfg, key, low, high, default):
    value = cfg.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else default


def _text(value, limit=120):
    return str(value or "")[:limit]


def _stamp(value):
    """The stamp of GitHub as it is when it has that shape, else ""."""
    return value if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", value) else ""


def _epoch(value):
    found = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})", str(value or ""))
    return calendar.timegm(time.strptime(found.group(1), "%Y-%m-%dT%H:%M:%S")) if found else None


def _iso(moment):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(moment)) if moment else None


def _url(value):
    return value if isinstance(value, str) and value.startswith("https://github.com/") else ""


class Host:
    """What the follower asks the rest of the monitor. A test gives its own."""

    def _am(self):
        from github_actions_monitor.app import actions_monitor
        return actions_monitor

    def config(self):
        from github_actions_monitor.app import toolconfig
        return toolconfig.raw_config()

    def snapshot(self):
        return self._am().STATE.get("data")

    def live(self):
        """(how many webhook events were accepted so far, the newest ones)."""
        am = self._am()
        return am.LIVE_TOTAL[0], list(am.LIVE_EVENTS)

    def demo(self):
        return bool(self._am().DEMO["on"])

    def offline(self):
        return bool(self._am().LINK.state()["offline"])

    def owner(self):
        from github_actions_monitor.app import toolconfig
        return toolconfig.github_owner(self.config())

    def run_gh(self, args):
        am = self._am()
        return am.run_gh(args)

    def run_gh_tail(self, args, limit):
        return self._am().run_gh_tail(args, limit)

    def note_charge(self):
        self._am().CALLS["n"] += 1      # a charged request is a call of this monitor (the trend of the consumption)


class Refused(Exception):
    """A read GitHub did not give: `reason` is missing, rate_limited, auth or failed."""

    def __init__(self, reason, wait=0):
        super().__init__(reason)
        self.reason, self.wait = reason, wait


def _status(low, code):
    """True when the text of an error of gh gives `code` as the status of the answer ("HTTP 404", "(404)", "status 404"), not as a number inside an address or an id."""
    return re.search(r"(?:http[/ ][0-9.]* ?|status[: ]+|\()" + code + r"\b", low) is not None


def _refusal(message, headers):
    low = message.lower()
    if "rate limit" in low or "abuse" in low or "retry-after" in headers or _status(low, "429"):
        wait = headers.get("retry-after", "")
        return Refused("rate_limited", int(wait) if wait.isdigit() else 0)
    if _status(low, "401") or "bad credentials" in low:
        return Refused("auth")
    if _status(low, "404") or "not found" in low:
        return Refused("missing")
    return Refused("failed")


class Follower:
    def __init__(self, host=None, clock=time.time, threads=True):
        self.host, self.clock, self.threads = host or Host(), clock, threads
        self.lock = threading.RLock()
        self.turn = threading.Lock()      # one reading at a time
        self.wake = threading.Event()
        self.thread = None
        self.reset_state()

    def reset_state(self):
        with self.lock:
            self.runs = {}              # (repo, id) -> entry
            self.etags = {}             # endpoint -> [etag, data, 304 in a row]
            self.graphs = {}            # (repo, path, sha) -> graph or {}
            self.logs = {}              # (repo, run, job) -> {step number: lines}
            self.spent = deque()        # moments of the requests that were charged, last hour
            self.cap = 0                # follow.max_calls_per_hour of the turn in progress
            self.asked = 0.0
            self.turned = 0.0
            self.forced = 0.0
            self.read_at = None
            self.remaining = None
            self.reset = 0
            self.pause_until = 0.0
            self.problem = ""
            self.strikes = 0
            self.more = 0
            self.live_seen = None
            self.missing = set()      # runs GitHub said it does not have: not asked again while the cycle still lists them

    # --- reading ----------------------------------------------------------------------------------------------------------------------------------------------------------------

    def _charge(self):
        now = self.clock()
        getattr(self.host, "note_charge", lambda: None)()
        with self.lock:      # `charged` empties the same queue from the thread of the page
            self.spent.append(now)
            while self.spent and now - self.spent[0] > 3600:
                self.spent.popleft()

    def _within_cap(self):
        if self.cap and self.charged() >= self.cap:
            raise Refused("hour_cap")

    def charged(self):
        now = self.clock()
        with self.lock:
            while self.spent and now - self.spent[0] > 3600:
                self.spent.popleft()
            return len(self.spent)

    def _headers(self, headers):
        left, reset = headers.get("x-ratelimit-remaining", ""), headers.get("x-ratelimit-reset", "")
        if left.isdigit() and headers.get("x-ratelimit-resource", "core") == "core":
            self.remaining = int(left)
            self.reset = int(reset) if reset.isdigit() else 0

    def read(self, endpoint):
        """The JSON of one GET, conditional when the same address was read before."""
        self._within_cap()
        kept = self.etags.get(endpoint)
        conditional = kept is not None and kept[2] < FULL_EVERY
        args = ["api", "-i"] + (["-H", f"If-None-Match: {kept[0]}"] if conditional else []) + [endpoint]
        code, out, err = self.host.run_gh(args)
        status, headers, body = etagcache.split_response(out)
        self._headers(headers)
        if status == 304 and conditional:
            kept[2] += 1
            return kept[1]
        self._charge()
        if code != 0 or status not in (200, 0):
            raise _refusal(err or out or "", headers)
        try:
            data = json.loads(body)
        except ValueError:
            raise Refused("failed") from None
        if not isinstance(data, dict):
            raise Refused("failed")
        tag = headers.get("etag", "")
        if etagcache.ETAG_RE.match(tag):
            self.etags[endpoint] = [tag, data, 0]
        else:
            self.etags.pop(endpoint, None)
        return data

    def _forget(self, repo, run_id):
        marker = f"/{repo}/actions/runs/{run_id}"
        for endpoint in [e for e in self.etags if e.endswith(marker) or marker + "/" in e]:
            del self.etags[endpoint]
        for key in [k for k in self.logs if k[0] == repo and k[1] == run_id]:
            del self.logs[key]

    # --- which runs -------------------------------------------------------------------------------------------------------------------------------------------------------------

    def _candidates(self):
        """The runs in progress that the monitor already knows of: those of its last cycle and those a webhook event told since."""
        data = self.host.snapshot() or {}
        watched = set(data.get("repos") or [])
        found = {}
        for run in data.get("active") or []:
            if isinstance(run, dict) and NAME_RE.match(str(run.get("repo"))) and isinstance(run.get("id"), int) and run.get("status") in ACTIVE:
                found[(run["repo"], run["id"])] = {"name": _text(run.get("name")), "title": _text(run.get("title"), 90), "number": run.get("number"), "attempt": run.get("attempt") or 1,
                                                   "branch": _text(run.get("branch")), "event": _text(run.get("event"), 40), "status": run.get("status"),
                                                   "started_at": _stamp(run.get("started")), "url": _url(run.get("url"))}
        for record in self.host.live()[1]:
            if record.get("event") != "workflow_run" or record.get("repo") not in watched or not isinstance(record.get("run_id"), int):
                continue
            key = (record["repo"], record["run_id"])
            if record.get("status") == "completed":
                if found.get(key, {}).get("attempt", 1) <= (record.get("attempt") or 1):
                    found.pop(key, None)
            elif record.get("status") in ACTIVE and key not in found:
                found[key] = {"name": _text(record.get("workflow")), "title": "", "number": None, "attempt": record.get("attempt") or 1, "branch": _text(record.get("branch")), "event": "",
                              "status": record.get("status"), "started_at": "", "url": _url(record.get("url"))}
        return found

    def _choose(self, cap):
        found = self._candidates()
        now = self.clock()
        with self.lock:
            for key, entry in list(self.runs.items()):
                again = key in found and entry["done_at"] and found[key]["attempt"] > entry["info"]["attempt"]
                if entry["gone"]:
                    self.missing.add(key)
                if again or (entry["done_at"] and now - entry["done_at"] > KEEP_DONE_S) or entry["gone"]:
                    del self.runs[key]
                    self._forget(*key)
            busy = sum(1 for entry in self.runs.values() if not entry["done_at"])
            self.missing &= set(found)
            waiting = [key for key in found if key not in self.runs and key not in self.missing]
            waiting.sort(key=lambda key: (found[key]["status"] != "in_progress", -(_epoch(found[key]["started_at"]) or 0), key))
            for key in waiting[:max(0, cap - busy)]:
                self.runs[key] = {"info": found[key], "jobs": [], "detail": None, "done_at": 0.0, "gone": False, "error": "", "read_at": 0.0, "annotations": {}}
            self.more = max(0, len(waiting) - max(0, cap - busy))
            return [key for key, entry in self.runs.items() if not entry["done_at"]], set(found)

    # --- one turn ---------------------------------------------------------------------------------------------------------------------------------------------------------------

    def _blocked(self, config):
        """Why nothing may be read now: "" when it may."""
        cfg = settings(config)
        now = self.clock()
        if self.host.offline():
            return "offline"
        if now < self.pause_until:
            return self.problem or "failed"
        data = self.host.snapshot()
        if data is None:
            return "waiting_cycle"
        floor = max(_number(cfg, "quota_floor", 0, 5000, 1000), config.get("min_rate_remaining") if isinstance(config.get("min_rate_remaining"), int) else 0)
        left = self.remaining if self.remaining is not None and (not self.reset or now < self.reset) else (data.get("rate") or {}).get("remaining")
        if isinstance(left, int) and left <= floor:
            return "quota_floor"
        if self.charged() >= _number(cfg, "max_calls_per_hour", 60, 3000, 600):
            return "hour_cap"
        return ""

    def tick(self, config=None):
        """One turn: reads what each followed run needs. Returns the reason it did not read, or ""."""
        with self.turn:
            config = config if config is not None else self.host.config()
            cfg = settings(config)
            if cfg["enabled"] is not True:
                return "off"
            self.turned = self.clock()
            reason = self._blocked(config)
            if reason:
                return reason
            self.cap = _number(cfg, "max_calls_per_hour", 60, 3000, 600)
            keys, listed = self._choose(_number(cfg, "max_runs", 1, 15, 5))
            owner = self.host.owner()
            left = [ANNOTATIONS_PER_TURN]
            try:
                for key in keys:
                    reason = self._blocked(config)
                    if reason:
                        return reason
                    try:
                        self._follow(owner, key, self.runs[key], key in listed, cfg, left)
                    except Refused as error:
                        if error.reason in ("rate_limited", "auth", "hour_cap"):
                            raise
                        self.runs[key]["error"] = error.reason
                        self.runs[key]["gone"] = error.reason == "missing"
                self.strikes, self.problem = 0, ""
                self.read_at = self.clock()
            except Refused as error:
                if error.reason == "hour_cap":      # its own ceiling, not a refusal of GitHub: no strike and no pause
                    return error.reason
                self.strikes += 1
                wait = error.wait or min(900, (60 if error.reason == "rate_limited" else 300) * 2 ** (self.strikes - 1))
                self.pause_until, self.problem = self.clock() + wait, error.reason
                return error.reason
            return ""

    def _follow(self, owner, key, entry, listed, cfg, left):
        repo, run_id = key
        base = f"repos/{owner}/{repo}"
        running = any(job["status"] == "in_progress" for job in entry["jobs"])
        if entry["detail"] is None or not listed or not running:
            entry["detail"] = self._run_detail(self.read(f"{base}/actions/runs/{run_id}"))
            info = entry["info"]
            for name, value in entry["detail"]["info"].items():
                if value or not info.get(name):
                    info[name] = value
        payload = self.read(f"{base}/actions/runs/{run_id}/jobs?filter=latest&per_page={MAX_JOBS}")
        previous = {job["id"]: job for job in entry["jobs"]}
        entry["jobs"] = [self._job(job, previous) for job in (payload.get("jobs") or [])[:MAX_JOBS] if isinstance(job, dict) and isinstance(job.get("id"), int)]
        total = payload.get("total_count")
        entry["cut"] = total - len(entry["jobs"]) if isinstance(total, int) and total > len(entry["jobs"]) else 0
        entry["read_at"], entry["error"] = self.clock(), ""
        if entry["info"]["status"] != "completed" and any(job["status"] == "in_progress" for job in entry["jobs"]):
            entry["info"]["status"] = "in_progress"
        if entry["info"]["status"] == "completed":
            entry["done_at"] = self.clock()
        if cfg["dependencies"] is True:
            self._graph(base, repo, entry)
        if cfg["annotations"] is True:
            self._annotations(base, entry, left)

    def _run_detail(self, run):
        path = str(run.get("path") or "").split("@")[0]
        sha = str(run.get("head_sha") or "")
        status = run.get("status") if run.get("status") in ACTIVE + ("completed",) else "queued"
        return {"path": path if PATH_RE.match(path) else "", "sha": sha if SHA_RE.match(sha) else "",
                "info": {"name": _text(run.get("name")), "title": _text(run.get("display_title"), 90), "number": run.get("run_number"), "attempt": run.get("run_attempt") or 1,
                         "branch": _text(run.get("head_branch")), "event": _text(run.get("event"), 40), "status": status, "conclusion": _text(run.get("conclusion"), 20),
                         "created_at": _stamp(run.get("created_at")), "started_at": _stamp(run.get("run_started_at")), "updated_at": _stamp(run.get("updated_at")), "url": _url(run.get("html_url"))}}

    def _job(self, job, previous):
        steps = [{"number": step.get("number"), "name": _text(step.get("name")), "status": _text(step.get("status"), 20), "conclusion": _text(step.get("conclusion"), 20),
                  "started_at": _stamp(step.get("started_at")), "completed_at": _stamp(step.get("completed_at"))} for step in (job.get("steps") or [])[:MAX_STEPS] if isinstance(step, dict)]
        return {"id": job["id"], "name": _text(job.get("name")), "status": _text(job.get("status"), 20), "conclusion": _text(job.get("conclusion"), 20),
                "created_at": _stamp(job.get("created_at")), "started_at": _stamp(job.get("started_at")), "completed_at": _stamp(job.get("completed_at")),
                "runner": _text(job.get("runner_name"), 80), "group": _text(job.get("runner_group_name"), 80), "labels": [_text(label, 40) for label in (job.get("labels") or [])[:12]],
                "url": _url(job.get("html_url")), "steps": steps, "annotations": previous.get(job["id"], {}).get("annotations")}

    def _graph(self, base, repo, entry):
        detail = entry["detail"]
        if not detail["path"] or not detail["sha"]:
            return
        key = (repo, detail["path"], detail["sha"])
        if key not in self.graphs:
            try:
                answer = self.read(f"{base}/contents/{detail['path'].replace(' ', '%20')}?ref={detail['sha']}")
                graph = follow_graph.job_graph(base64.b64decode(answer.get("content") or "").decode("utf-8", "replace"))
            except Refused as error:
                if error.reason in ("rate_limited", "auth", "hour_cap"):
                    raise
                graph = {}
            except ValueError:
                graph = {}
            if len(self.graphs) >= MAX_GRAPHS:
                self.graphs.pop(next(iter(self.graphs)))
            self.graphs[key] = graph
        entry["graph"] = self.graphs[key]

    def _annotations(self, base, entry, left):
        for job in entry["jobs"]:
            if job["status"] != "completed" or job["annotations"] is not None or job["conclusion"] == "skipped":
                continue
            if left[0] <= 0:
                entry["done_at"] = 0.0      # a finished run whose annotations were not all read yet stays on the list of what is read
                return
            self._within_cap()
            left[0] -= 1
            try:
                code, out, err = self.host.run_gh(["api", "-i", f"{base}/check-runs/{job['id']}/annotations?per_page={MAX_ANNOTATIONS}"])
                status, headers, body = etagcache.split_response(out)
                self._headers(headers)
                self._charge()
                if code != 0 or status not in (200, 0):
                    raise _refusal(err or out or "", headers)
                rows = json.loads(body)
            except Refused as error:
                if error.reason in ("rate_limited", "auth"):
                    raise
                rows = []
            except ValueError:
                rows = []
            job["annotations"] = [{"level": _text(row.get("annotation_level"), 10), "title": redactor.redact(row.get("title"), 120), "message": redactor.redact(row.get("message"), 400),
                                   "path": redactor.redact(row.get("path"), 160), "line": row.get("start_line") if isinstance(row.get("start_line"), int) else None}
                                  for row in (rows if isinstance(rows, list) else [])[:MAX_ANNOTATIONS] if isinstance(row, dict)]

    # --- the thread -------------------------------------------------------------------------------------------------------------------------------------------------------------

    def _ensure(self):
        if not self.threads:
            return
        with self.lock:
            if self.thread is not None and self.thread.is_alive():
                return
            self.thread = threading.Thread(target=self._loop, name="follow-runs", daemon=True)
            self.thread.start()

    def _loop(self):
        try:
            while True:
                config = self.host.config()
                cfg = settings(config)
                if cfg["enabled"] is not True or self.clock() - self.asked > IDLE_STOP_S:
                    return
                self.wake.clear()
                self.live_seen = self.host.live()[0]
                self.tick(config)
                self._pause(cfg)
        except Exception as error:      # noqa: BLE001 - the next ask starts it again
            degraded.note("follow.loop", error)

    def _pause(self, cfg):
        """Until the next turn: the interval, a person asking to read now, or (follow.wake_on_webhook) a new webhook event."""
        end = self.clock() + _number(cfg, "interval_s", 5, 60, 8)
        while self.clock() < end:
            if self.wake.wait(0.5):
                return
            if cfg["wake_on_webhook"] is True and self.host.live()[0] != self.live_seen and self.clock() - self.turned >= WEBHOOK_GAP_S:
                return
            if self.clock() - self.asked > IDLE_STOP_S:
                return

    # --- what the page asks ------------------------------------------------------------------------------------------------------------------------------------------------------

    def view(self, config):
        cfg = settings(config)
        now = self.clock()
        out = {"ok": True, "enabled": cfg["enabled"] is True, "now": _iso(now), "interval_s": _number(cfg, "interval_s", 5, 60, 8), "step_logs": cfg["step_logs"] is True,
               "state": "off", "runs": [], "more": 0, "read_at": None, "charged": 0, "max_calls_per_hour": _number(cfg, "max_calls_per_hour", 60, 3000, 600), "remaining": None, "resume_at": None}
        if not out["enabled"]:
            return out
        if self.host.demo():
            out.update(demo_view(now), step_logs=False)
            return out
        self.asked = now
        self._ensure()
        reason = self._blocked(config)
        with self.lock:
            out.update(state=reason or ("following" if self.read_at else "starting"), read_at=_iso(self.read_at), charged=self.charged(), remaining=self.remaining, more=self.more,
                       resume_at=_iso(self.pause_until) if reason in ("rate_limited", "auth", "failed") else None, runs=[self._run_view(key, entry) for key, entry in list(self.runs.items())])
        out["runs"].sort(key=lambda run: (run["status"] == "completed", run["status"] != "in_progress", run["repo"], run["id"]))
        return out

    def _run_view(self, key, entry):
        graph = entry.get("graph") or {}
        jobs, listed, finished = [], set(), set()
        deep = follow_graph.depths(graph)
        ids = [follow_graph.match(job["name"], graph) for job in entry["jobs"]]
        open_ids = {job_id for job_id, job in zip(ids, entry["jobs"]) if job_id and job["status"] != "completed"}
        for job_id, job in zip(ids, entry["jobs"]):
            listed.add(job_id)
            if job_id and job_id not in open_ids:
                finished.add(job_id)
        for job_id, job in zip(ids, entry["jobs"]):
            needs = graph.get(job_id, {}).get("needs", [])
            row = copy.deepcopy(job)
            row.update(needs=[follow_graph.label(graph, need) for need in needs], waiting_for=[follow_graph.label(graph, need) for need in needs if need not in finished] if job["status"] != "completed" else [],
                       depth=deep.get(job_id, 0), listed=True)
            jobs.append(row)
        if entry["info"]["status"] != "completed":
            unknown = None in listed      # a job of the run that no job of the file matched: a name made only of expressions may be it, and then it is not "pending"
            for job_id, job in graph.items():      # a job that still waits for others is not in the answer of GitHub yet: the file says it will be
                if job_id not in listed and job["needs"] and not (unknown and follow_graph.label(graph, job_id) != job["name"]):
                    jobs.append({"id": None, "name": follow_graph.label(graph, job_id), "status": "pending", "conclusion": "", "created_at": "", "started_at": "", "completed_at": "", "runner": "", "group": "",
                                 "labels": [], "url": "", "steps": [], "annotations": None, "needs": [follow_graph.label(graph, need) for need in job["needs"]],
                                 "waiting_for": [follow_graph.label(graph, need) for need in job["needs"] if need not in finished], "depth": deep.get(job_id, 0), "listed": False})
        jobs.sort(key=lambda job: job["depth"])
        info = entry["info"]
        return {"repo": key[0], "id": key[1], "name": info.get("name") or "", "title": info.get("title") or "", "number": info.get("number"), "attempt": info.get("attempt"), "branch": info.get("branch") or "",
                "event": info.get("event") or "", "status": info.get("status"), "conclusion": info.get("conclusion") or "", "created_at": info.get("created_at") or "",
                "started_at": info.get("started_at") or "", "updated_at": info.get("updated_at") or "", "url": info.get("url") or "", "read_at": _iso(entry["read_at"]), "error": entry["error"],
                "jobs_cut": entry.get("cut", 0), "jobs": jobs}

    def check_now(self, config):
        if settings(config)["enabled"] is not True:
            return {"ok": False, "error": "off"}
        now = self.clock()
        if now - self.forced < MIN_GAP_S:
            return {"ok": False, "error": "too_soon"}
        self.forced = self.asked = now
        reason = self._blocked(config)
        if reason:
            return {"ok": False, "error": reason}
        self.wake.set()
        self._ensure()
        return {"ok": True}

    def step_log(self, config, repo, run_id, job_id, number):
        """{"ok", "lines"}: the last lines of one step of a followed job that has ended, cleaned. One request for the log of the job, kept for the other steps."""
        cfg = settings(config)
        if cfg["enabled"] is not True or cfg["step_logs"] is not True:
            return {"ok": False, "error": "off"}
        if not all(isinstance(value, int) and not isinstance(value, bool) for value in (run_id, job_id, number)):
            return {"ok": False, "error": "request"}
        key = (str(repo), run_id, job_id)
        with self.turn:
            entry = self.runs.get(key[:2])
            job = next((row for row in (entry or {}).get("jobs", []) if row["id"] == job_id), None)
            if job is None or number not in [step["number"] for step in job["steps"]]:
                return {"ok": False, "error": "request"}
            if job["status"] != "completed":
                return {"ok": False, "error": "running"}
            if key not in self.logs:
                reason = self._blocked(config)
                if reason:
                    return {"ok": False, "error": reason}
                args = ["api", f"repos/{self.host.owner()}/{key[0]}/actions/jobs/{job_id}/logs"]
                tail = getattr(self.host, "run_gh_tail", None)      # the job writes its log: only its end is ever held in memory
                code, out, _err = tail(args, LOG_BYTES) if tail else self.host.run_gh(args)
                self._charge()
                if code != 0 or not out:
                    return {"ok": False, "error": "unavailable"}
                if len(self.logs) >= MAX_LOGS:
                    self.logs.pop(next(iter(self.logs)))
                self.logs[key] = split_log(out[-LOG_BYTES:], job["steps"])
            return {"ok": True, "lines": self.logs[key].get(number, [])}


def split_log(text, steps):
    """{step number: its last lines, cleaned}. GitHub gives one log per job; every line begins with its time, and a line belongs to the last step that had started by then (to the second)."""
    starts = sorted((_epoch(step["started_at"]), step["number"]) for step in steps if _epoch(step["started_at"]) is not None and step["conclusion"] != "skipped")
    if not starts:
        return {}
    kept = {number: deque(maxlen=LOG_LINES) for _start, number in starts}
    index = 0
    for line in text.splitlines():
        found = STAMP_RE.match(line.lstrip("﻿"))
        if found:
            moment, line = _epoch(found.group(1)), found.group(2)
            while index + 1 < len(starts) and moment >= starts[index + 1][0]:
                index += 1
        kept[starts[index][1]].append(line)
    return {number: redactor.redact(ANSI_RE.sub("", "\n".join(line[:400] for line in lines))).split("\n") if lines else [] for number, lines in kept.items()}


def demo_view(now):
    """Invented runs for --demo: nothing is read."""
    def step(number, name, status, conclusion="", begun=None, ended=None):
        return {"number": number, "name": name, "status": status, "conclusion": conclusion, "started_at": _iso(begun) or "", "completed_at": _iso(ended) or ""}

    def job(name, status, steps, needs=(), depth=0, **extra):
        row = {"id": None, "name": name, "status": status, "conclusion": "", "created_at": "", "started_at": "", "completed_at": "", "runner": "", "group": "", "labels": ["ubuntu-latest"], "url": "",
               "steps": steps, "annotations": None, "needs": list(needs), "waiting_for": list(needs), "depth": depth, "listed": True}
        row.update(extra)
        return row

    begun = now - 200
    jobs = [job("lint", "completed", [step(1, "Check out", "completed", "success", begun, begun + 5), step(2, "Lint", "completed", "success", begun + 5, begun + 40)], conclusion="success",
                started_at=_iso(begun), completed_at=_iso(begun + 40), runner="demo-runner",
                annotations=[{"level": "warning", "title": "", "message": "Unused variable (invented)", "path": "src/main.c", "line": 12}]),
            job("build", "in_progress", [step(1, "Check out", "completed", "success", begun + 45, begun + 50), step(2, "Compile", "in_progress", begun=begun + 50), step(3, "Upload", "queued")],
                needs=["lint"], depth=1, waiting_for=[], started_at=_iso(begun + 45), runner="demo-runner"),
            job("test", "pending", [], needs=["build"], depth=2, listed=False)]
    run = {"repo": "demo-beta-fw", "id": 131, "name": "Firmware build", "title": "demo change 131", "number": 42, "attempt": 1, "branch": "main", "event": "push", "status": "in_progress", "conclusion": "",
           "created_at": _iso(begun - 5), "started_at": _iso(begun), "updated_at": _iso(now), "url": "", "read_at": _iso(now), "error": "", "jobs_cut": 0, "jobs": jobs}
    queued = dict(run, repo="demo-gamma-ui", id=132, name="CI", title="demo change 132", number=7, status="queued", started_at="", created_at=_iso(now - 20),
                  jobs=[job("build", "queued", [], created_at=_iso(now - 20), labels=["self-hosted", "linux"])])
    return {"state": "demo", "read_at": _iso(now), "runs": [run, queued], "more": 0}


FOLLOWER = Follower()
