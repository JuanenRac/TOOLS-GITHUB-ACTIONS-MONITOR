# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The Security sentinel (1.9.1): what GitHub itself says is open or missing about the security of each repository, on a clock of its own and read only.

It is the third sentinel behind the contract of `sentinel_base.BaseSentinel` (after the CI one and Collab). It never writes to GitHub: every call is a GET, conditional (a repository that did not
change costs no allowance), and nothing else is read or sent.

What it reads, per repository, and the alert each signal can raise (all of it can be tuned or switched off under `sentinels.security.signals`):
  security.dependabot          open Dependabot alerts, counted by severity (from `signals.dependabot.min_severity` up)
  security.code_scanning       open code scanning alerts, the same
  security.secret              open secret scanning alerts (always critical: a secret that GitHub found is a secret that is out)
  security.branch_unprotected  the default branch has no protection at all: neither the classic branch protection nor a ruleset (the `protected` flag of the branch and the active rules of the branch are read too, because a repository protected by a ruleset answers 404 to the classic endpoint); `signals.branch.require` can name rule types the rules must have (`pull_request`, `required_status_checks`, `non_fast_forward`, `deletion`, ...), and a protected branch that lacks one is flagged with the missing ones
  security.workflow_write      the workflows get write permission on the repository by default
  security.codeowners_missing  there is no CODEOWNERS file (off by default: many repositories do not want one)
  security.runs_deleted        a workflow run that matters (a push to the default branch, a manual run, a `pull_request_target`) was deleted after the monitor saw it (off by default; see `deleted_runs.py`)
One alert per repository and signal, with the counts in `details`. A signal that GitHub does not answer for a repository (the feature is off, or the login may not read it: 403, 404) is NOT an
alert and NOT a clean bill of health: it is listed under `unavailable` in the status, so "no alerts" is never mistaken for "could not be checked".

Frontier with the CI sentinel (one owner per finding): the panels A3 (alerts by repository), A10 (coverage, aged alerts) and A4 (Dependabot pull requests) of the CI sentinel stay panels; the alerts
of the Alerts tab about these signals come only from here.

Cost: a round reads at most `max_repos_per_tick` repositories (seven calls each at most, most of them answered 304), the ones scanned longest ago first and the ones with an open alert a little sooner,
and it pauses while the allowance is below `min_rate_remaining`. Besides that, an open Dependabot, code scanning or secret alert not read for
`open_alert_recheck_seconds` has only its own source read again (one conditional request, more only for several pages), at most `open_alert_calls_per_hour` of them in an hour (0 switches it off). The state (`security_state.json`) keeps the open alerts so that a restart announces nothing again; the events of the first look at a
repository are not written. The metrics carry `security_penalty`: points taken off the security part of the score for what is open.
"""
import contextlib
import json
import re
import threading
import time
from urllib.parse import quote
from datetime import datetime, timezone

from github_actions_monitor.data_pipeline import etagcache
from github_actions_monitor.data_pipeline import events, paging
from github_actions_monitor import i18n
from github_actions_monitor.sentinels import deleted_runs, sentinel_base
from github_actions_monitor.app import toolconfig
from github_actions_monitor.storage import state_io

from github_actions_monitor.util import paths
STATE_FILE = paths.place("security_state.json")
PER_PAGE = 100
WEIGHTY = ("dependabot", "code_scanning", "secret")      # the sources that carry the penalty: the ones whose silence must never pass for a clean bill of health
RETRY_AFTER = (300, 1800, 21600)                         # seconds a repository whose read fails waits before it is tried again: after the 1st, 2nd, 3rd and later failure in a row
BRANCH_LOGIC = 3                                         # how the protection of the branch is judged: 1 = classic endpoint only, 2 = also the `protected` flag and the rules of the branch, 3 = an ETag is only sent while its answer is held; a state written by an older logic is not trusted for it
BRANCH_ETAGS = ("branch", "branch_meta", "branch_rules")   # the ETags of the three reads of the protection of the branch
BRANCH_FACTS = ("branch_protected", "branch_rules", "branch_flag", "branch_types")
UNREAD_KEEP = 7 * 24 * 3600                              # an alert whose source cannot be read any more is kept (marked unread) this long before it is dropped without an event
CODEOWNERS_EVERY = 24 * 3600          # a repository without a CODEOWNERS file is looked at again this often (three reads)
CODEOWNERS_PATHS = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")
DISABLED_RE = re.compile(r"(?:are|is|was) (?:disabled|not enabled|turned off|switched off)|(?:disabled|not enabled|turned off) (?:for|on) this repository", re.I)      # what GitHub says (often with a 403) when the feature is off for the repository
PLAN_RE = re.compile(r"upgrade to github|github (pro|team|enterprise)|make this repository public|advanced security|not available (for|on) (your|this) plan|your plan", re.I)      # what GitHub says when the feature is not in the plan
SEVERITIES = ("low", "medium", "high", "critical")
SIGNALS = ("dependabot", "code_scanning", "secret", "branch", "workflow", "codeowners", "runs_deleted")
DEFAULTS = {
    "enabled": False, "refresh_seconds": 1800, "max_repos_per_tick": 5, "open_alert_recheck_seconds": 3600, "open_alert_calls_per_hour": 30, "deadline_s": 30, "min_rate_remaining": 1500, "repos": "all", "plan_na": True,
    "signals": {"dependabot": {"enabled": True, "min_severity": "high"}, "code_scanning": {"enabled": True, "min_severity": "high", "by_tool": False}, "secret": {"enabled": True},
                "branch": {"enabled": True, "require": []}, "workflow": {"enabled": True}, "codeowners": {"enabled": False},
                "runs_deleted": {"enabled": False, "check_window_days": deleted_runs.WINDOW_DAYS, "max_checks": deleted_runs.MAX_CHECKS}},
    "penalty": {"critical": 25, "high": 10, "medium": 3, "low": 1, "branch": 5, "workflow": 3, "codeowners": 1, "runs_deleted": 10},
}
BOUNDS = {"refresh_seconds": (300, 86400), "max_repos_per_tick": (1, 100), "deadline_s": (0, 600), "min_rate_remaining": (100, 5000),
          "open_alert_recheck_seconds": (0, 86400), "open_alert_calls_per_hour": (0, 600)}
TITLE_KEYS = {"security.dependabot": "security.t.dependabot", "security.code_scanning": "security.t.code_scanning", "security.secret": "security.t.secret",
              "security.branch_unprotected": "security.t.branch", "security.workflow_write": "security.t.workflow", "security.codeowners_missing": "security.t.codeowners", "security.runs_deleted": "security.t.runs_deleted"}
SIGNAL_OF = {"security.dependabot": "dependabot", "security.code_scanning": "code_scanning", "security.secret": "secret", "security.branch_unprotected": "branch",
             "security.workflow_write": "workflow", "security.codeowners_missing": "codeowners", "security.runs_deleted": "runs_deleted"}


def settings(config):
    """The merged settings of `sentinels.security` over DEFAULTS: unknown keys are dropped, a value of the wrong type or out of range keeps the default."""
    merged = json.loads(json.dumps(DEFAULTS))
    block = ((config or {}).get("sentinels") or {}).get("security") if isinstance((config or {}).get("sentinels"), dict) else None
    if not isinstance(block, dict):
        return merged
    if isinstance(block.get("enabled"), bool):
        merged["enabled"] = block["enabled"]
    if isinstance(block.get("plan_na"), bool):
        merged["plan_na"] = block["plan_na"]
    for key, (low, high) in BOUNDS.items():
        value = block.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
            merged[key] = value
    repos = block.get("repos")
    if repos == "all" or (isinstance(repos, list) and all(isinstance(r, str) for r in repos)) or (isinstance(repos, dict) and isinstance(repos.get("ecosystems"), list)):
        merged["repos"] = repos
    signals = block.get("signals")
    if isinstance(signals, dict):
        for name in SIGNALS:
            entry = signals.get(name)
            if not isinstance(entry, dict):
                continue
            if isinstance(entry.get("enabled"), bool):
                merged["signals"][name]["enabled"] = entry["enabled"]
            if name == "branch" and isinstance(entry.get("require"), list) and all(isinstance(x, str) and re.fullmatch(r"[a-z_]{1,40}", x) for x in entry["require"]):
                merged["signals"]["branch"]["require"] = sorted(set(entry["require"]))
            if name == "code_scanning" and isinstance(entry.get("by_tool"), bool):
                merged["signals"][name]["by_tool"] = entry["by_tool"]
            if "min_severity" in merged["signals"][name] and entry.get("min_severity") in SEVERITIES:
                merged["signals"][name]["min_severity"] = entry["min_severity"]
            for key, (low, high) in (("check_window_days", (1, 90)), ("max_checks", (1, 500))):
                value = entry.get(key)
                if key in merged["signals"][name] and isinstance(value, int) and not isinstance(value, bool) and low <= value <= high:
                    merged["signals"][name][key] = value
    penalty = block.get("penalty")
    if isinstance(penalty, dict):
        for key in DEFAULTS["penalty"]:
            value = penalty.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 100:
                merged["penalty"][key] = value
    return merged


def stamp(now):
    return datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


SECRET_KEPT = ("number", "secret_type", "secret_type_display_name", "state", "created_at", "html_url")


def without_secrets(record):
    """Keeps only what names a secret-scanning alert in the facts of one repository; the API also sends the credential itself, which is never kept. True when something was taken out."""
    facts = record.get("facts") if isinstance(record, dict) else None
    fact = facts.get("secret") if isinstance(facts, dict) else None
    if not isinstance(fact, dict) or not isinstance(fact.get("items"), list):
        return False
    clean = [{k: i[k] for k in SECRET_KEPT if k in i} for i in fact["items"] if isinstance(i, dict)]
    changed, fact["items"] = clean != fact["items"], clean
    return changed


def load_state(path):
    try:
        data = state_io.load_json(path)
        if isinstance(data, dict) and isinstance(data.get("alerts"), dict) and isinstance(data.get("per_repo"), dict):
            data["alerts"] = {str(k): v for k, v in data["alerts"].items() if isinstance(v, dict) and isinstance(v.get("repo"), str) and v.get("code") in TITLE_KEYS}
            data["per_repo"] = {str(k): v for k, v in data["per_repo"].items() if isinstance(v, dict)}
            if sum(without_secrets(record) for record in data["per_repo"].values()):      # written by an earlier version with the credentials in it: rewritten now, not at the next round
                with contextlib.suppress(OSError):
                    state_io.save_text(path, json.dumps(data))
            for name, record in data["per_repo"].items():
                if record.get("logic") != BRANCH_LOGIC and isinstance(record.get("facts"), dict):      # judged before the rulesets were read: its "unprotected" is not a finding, and the repository is looked at again first
                    for fact in BRANCH_FACTS:
                        record["facts"].pop(fact, None)
                    if isinstance(record.get("etag"), dict):      # the ETags go with the answers: a 304 for an answer that was dropped would read as "no protection" for ever
                        for key in BRANCH_ETAGS:
                            record["etag"].pop(key, None)
                    data["alerts"] = {k: a for k, a in data["alerts"].items() if not (a["repo"] == name and a["code"] == "security.branch_unprotected")}
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return {"alerts": {}, "per_repo": {}, "last_full_scan": None}


def why_of(status, message=""):
    """Why GitHub did not answer a source: `plan` (the feature is not in the plan of the account: branch protection or code scanning of a private repository on the free plan), `permission` (403: the login may not read it)
    or `off` (404 or 451: the feature is off or does not exist for the repository). Neither of the three is a finding and none of them is a clean bill of health."""
    if PLAN_RE.search(str(message or "")):
        return "plan"
    if DISABLED_RE.search(str(message or "")):      # a 403 that says the feature is switched off for the repository ("Dependabot alerts are disabled for this repository") is the feature being off, not the token
        return "off"
    return "permission" if status == 403 else "off"


def error_kind(error):
    """Why a repository could not be read, from the error of the call: `timeout` (gh did not answer in time), `rate` (the allowance or a secondary limit), `network`, or `error` (anything else). It is a cause, never a finding."""
    text = str(error or "").lower()
    if "timed out" in text or "timeout" in text:
        return "timeout"
    if "rate limit" in text or "secondary" in text or "abuse" in text:
        return "rate"
    if any(w in text for w in ("connect", "network", "dns", "tls", "eof", "reset", "no answer", "no route")):
        return "network"
    return "error"


def error_counts(errors):
    """{kind: repositories} of the reads that failed, so the status says why and not only how many."""
    out = {}
    for e in errors.values():
        kind = e.get("kind") or error_kind(e.get("message"))
        out[kind] = out.get(kind, 0) + 1
    return out


def severity_of(kind, raw):
    """low | medium | high | critical of one raw alert of the API (Dependabot or code scanning); medium when GitHub does not say."""
    if kind == "dependabot":
        value = ((raw.get("security_advisory") or {}).get("severity") or (raw.get("security_vulnerability") or {}).get("severity") or "").lower()
    else:
        rule = raw.get("rule") or {}
        value = (rule.get("security_severity_level") or {"error": "high", "warning": "medium", "note": "low"}.get(str(rule.get("severity") or "").lower(), "")).lower()
    return value if value in SEVERITIES else "medium"


def counts(kind, items, min_severity):
    """{"n", "critical", "high", "medium", "low"} of the alerts at or above the least severity wanted."""
    floor = SEVERITIES.index(min_severity)
    out = {"n": 0, "critical": 0, "high": 0, "medium": 0, "low": 0}
    for raw in items:
        if not isinstance(raw, dict):
            continue
        level = severity_of(kind, raw)
        if SEVERITIES.index(level) >= floor:
            out["n"] += 1
            out[level] += 1
    return out


def by_tool(items, min_severity):
    """"CodeQL 3, zizmor 1": the code scanning alerts already read, at or above the least severity wanted, counted by the tool that raised them (no further call)."""
    floor = SEVERITIES.index(min_severity)
    found = {}
    for raw in items:
        if isinstance(raw, dict) and SEVERITIES.index(severity_of("code_scanning", raw)) >= floor:
            tool = raw.get("tool")
            name = re.sub(r"[^A-Za-z0-9 ._+-]", "", str(tool.get("name") if isinstance(tool, dict) else ""))[:40] or "?"
            found[name] = found.get(name, 0) + 1
    return ", ".join("%s %d" % pair for pair in sorted(found.items(), key=lambda p: (-p[1], p[0]))[:8])


def evaluate(repo, facts, cfg, now, known=None):
    """{alert id: alert} of one repository from the facts read about it (see `SentinelSecurity.scan`), at time `now`. Pure. `known` are the alerts already open (they keep their `created_at`)."""
    known, found = known or {}, {}
    rules = cfg["signals"]

    def add(code, level, **detail):
        key = f"{code}:{repo}"
        found[key] = {"id": key, "code": code, "level": level, "repo": repo, "detail": detail, "created_at": (known.get(key) or {}).get("created_at") or stamp(now)}

    for kind, code in (("dependabot", "security.dependabot"), ("code_scanning", "security.code_scanning")):
        fact = facts.get(kind)
        if rules[kind]["enabled"] and isinstance(fact, dict) and fact.get("items") is not None:
            c = counts(kind, fact["items"], rules[kind]["min_severity"])
            if c["n"]:
                if kind == "code_scanning" and rules[kind].get("by_tool"):
                    c["tools"] = by_tool(fact["items"], rules[kind]["min_severity"])
                add(code, "critical" if c["critical"] else ("error" if c["high"] else "warning"), **c)
    secret = facts.get("secret")
    if rules["secret"]["enabled"] and isinstance(secret, dict) and secret.get("items"):
        add("security.secret", "critical", n=len(secret["items"]))
    if rules["branch"]["enabled"] and facts.get("branch_protected") is False:
        add("security.branch_unprotected", "warning", branch=facts.get("default_branch") or "")
    elif rules["branch"]["enabled"] and facts.get("branch_protected") is True and rules["branch"].get("require") and isinstance(facts.get("branch_rules"), list):
        missing = [t for t in rules["branch"]["require"] if t not in facts["branch_rules"]]
        if missing:
            add("security.branch_unprotected", "warning", branch=facts.get("default_branch") or "", missing=",".join(missing))
    if rules["workflow"]["enabled"] and facts.get("workflow_permissions") == "write":
        add("security.workflow_write", "warning")
    if rules["codeowners"]["enabled"] and facts.get("codeowners") is False:
        add("security.codeowners_missing", "info")
    gone = facts.get("runs_deleted")
    if rules["runs_deleted"]["enabled"] and isinstance(gone, list) and gone:
        add("security.runs_deleted", "error", **deleted_runs.detail(gone))
    return found


def penalty(alerts, cfg):
    """Points taken off the security part of the score for the open alerts: severity weights for Dependabot and code scanning, the critical weight per secret, a flat one for the rest."""
    weights, total = cfg["penalty"], 0.0
    for a in alerts:
        d = a.get("detail") or {}
        if a["code"] in ("security.dependabot", "security.code_scanning"):
            total += sum(d.get(level, 0) * weights[level] for level in SEVERITIES)
        elif a["code"] == "security.secret":
            total += d.get("n", 1) * weights["critical"]
        elif a["code"] == "security.branch_unprotected":
            total += weights["branch"]
        elif a["code"] == "security.workflow_write":
            total += weights["workflow"]
        elif a["code"] == "security.codeowners_missing":
            total += weights["codeowners"]
        elif a["code"] == "security.runs_deleted":
            total += weights["runs_deleted"]
    return total


class SentinelSecurity(sentinel_base.BaseSentinel):
    round_cut = False      # the last round stopped for lack of time (deadline_s) and left repositories for the next one
    name = "security"

    def __init__(self, ctx, config):
        super().__init__(ctx, config)
        self.cfg = settings(config)
        self.lock = threading.RLock()
        self.round_lock = threading.Lock()      # one reading of repositories at a time: the round of the sentinel and the "check now" of the panel
        self.checked_now = 0.0
        self.state = load_state(STATE_FILE)
        self.calls, self.errors, self.paused = [], {}, False
        self.last_link, self.last_message = "", ""
        self.feed = events.Feed(events.EVENTS_FILE, events.STATE_FILE)

    @property
    def enabled(self):
        return bool(self.cfg["enabled"])

    @property
    def refresh_seconds(self):
        return int(self.cfg["refresh_seconds"])

    @property
    def account_id(self):
        return str((self.ctx or {}).get("account_id") or "")

    # -- reading (GET only)
    def _count(self):
        with self.lock:
            self.calls.append(time.time())
            self.calls = [t for t in self.calls if t > time.time() - 3600]

    def fetch(self, endpoint, etag=""):
        """(status, parsed body or None, etag): a conditional read. 304 = unchanged; 403/404/451 are answers, not failures (the feature is off or may not be read). Anything else raises."""
        self._count()
        self.last_link, self.last_message = "", ""
        run = (self.ctx or {}).get("run_gh")
        if run is None:
            data = self.ctx["gh"]("api", endpoint, retries=1)
            return 200, data, ""
        code, out, err = run(["api", "-i"] + (["-H", f"If-None-Match: {etag}"] if etag else []) + [endpoint])
        status, headers, body = etagcache.split_response(out)
        if status == 304 and etag:
            return 304, None, etag
        if status == 403 and "rate limit" in (body or "").lower():      # a (secondary) limit is not a permission nor a feature that is off
            raise RuntimeError("HTTP 403: API rate limit")
        if status in (403, 404, 451):
            try:
                said = json.loads(body) if body.strip() else None
                self.last_message = str(said.get("message") or "")[:300] if isinstance(said, dict) else ""
            except ValueError:
                self.last_message = ""
            return status, None, ""
        if code != 0 or status not in (200, 0):
            raise RuntimeError((err or out or "gh failed").strip()[:200])
        if status == 0 and not body.strip():
            raise RuntimeError("gh gave no answer")      # an exit 0 with nothing printed is not a clean answer
        try:
            data = json.loads(body) if body.strip() else None
        except ValueError:
            raise RuntimeError("the answer of the API is not valid JSON") from None
        tag = headers.get("etag", "")
        self.last_link = headers.get("link", "")      # the cursor of the next page, for the lists that reject ?page=
        return 200, data, (tag if etagcache.ETAG_RE.match(tag) else "")

    def _side(self, etag, key, endpoint):
        """(status, body) of a secondary read of the branch check; 304 keeps what was known, anything that is not an answer of the API counts as no answer (0)."""
        status, body, tag = self.fetch(endpoint, etag.get(key, ""))
        if status == 200:
            etag[key] = tag
        elif status != 304:
            etag.pop(key, None)
            status = 0
        return status, body

    def more_pages(self, endpoint_first):
        """The items of the next pages of a list that hands out a cursor in the Link header (paging.follow_cursor), up to `pagination.cursor_pages` more pages; {"items", "pages", "cut"}."""
        pages = paging.settings(self.config)["cursor_pages"]
        link = self.last_link

        def read(endpoint):
            status, body, _tag = self.fetch(endpoint, "")
            return (body if status == 200 else None), self.last_link
        return paging.follow_cursor(read, link, pages)

    def scope(self):
        repos = list(self.ctx["repos_fn"]())
        wanted = self.cfg["repos"]
        if isinstance(wanted, list):
            return [r for r in repos if r in wanted]
        if isinstance(wanted, dict):
            return [r for r in repos if self.ctx["eco_fn"](r) in wanted["ecosystems"]]
        return repos

    def _order(self, repos, now=None):
        """The repositories scanned longest ago first (the ones with an open alert a little sooner); the ones whose last reads failed wait for their retry time at the end, so a few that always fail never use the whole round."""
        now = time.time() if now is None else now
        open_in = {a["repo"] for a in self.state["alerts"].values()}

        def key(r):
            record = self.state["per_repo"].get(r) or {}
            return (record.get("retry", 0) > now, record.get("logic") == BRANCH_LOGIC, max(record.get("scanned", 0), record.get("tried", 0)) - (self.refresh_seconds * 3 if r in open_in else 0), r)
        ordered = sorted(repos, key=key)
        records = self.state["per_repo"]
        due = [r for r in ordered if r in open_in and (records.get(r) or {}).get("retry", 0) <= now and now - (records.get(r) or {}).get("scanned", 0) >= self.refresh_seconds]
        first = sorted(due, key=lambda r: ((records.get(r) or {}).get("scanned", 0), r))[:self.cfg["max_repos_per_tick"] // 2]      # up to half of a round: an alert that was closed leaves soon
        return first + [r for r in ordered if r not in first]

    def _paused_now(self):
        rate = ((self.ctx.get("data_fn") or (lambda: None))() or {}).get("rate")
        return bool(rate and rate.get("remaining", 10 ** 9) < self.cfg["min_rate_remaining"])

    def _scan_or_note(self, repo, now, only=None):
        """Reads one repository; a failure is noted with its retry time and answers False."""
        try:
            self.scan(repo, now) if only is None else self.scan(repo, now, only)
            self.errors.pop(repo, None)
            return True
        except Exception as error:      # one repository that fails never stops the round
            self.errors[repo] = {"message": str(error)[:80], "at": stamp(now), "kind": error_kind(error)}
            with self.lock:
                record = self.state["per_repo"].setdefault(repo, {})
                record["fails"] = int(record.get("fails", 0)) + 1
                record["tried"] = now
                record["retry"] = now + RETRY_AFTER[min(record["fails"], len(RETRY_AFTER)) - 1]
            return False

    def _read_time(self, alert):
        """When what this alert says was last read: the time of its own source, else of the whole repository (0 when never)."""
        record = self.state["per_repo"].get(alert["repo"]) or {}
        return (record.get("source_read") or {}).get(SIGNAL_OF.get(alert.get("code"))) or record.get("scanned") or 0

    def _recheck_open(self, now, done, deadline):
        """Reads again only the sources of the open alerts that were not read for `open_alert_recheck_seconds`, the oldest first, within the calls allowed in an hour. `done` = repositories this
        round already read. A dismissed alert leaves without waiting for the turn of its repository."""
        every, limit = self.cfg["open_alert_recheck_seconds"], self.cfg["open_alert_calls_per_hour"]
        if not every or not limit:
            return
        self.rechecks = [t for t in getattr(self, "rechecks", []) if 0 <= now - t < 3600]
        with self.lock:
            due = {}
            for alert in self.state["alerts"].values():
                kind, repo, at = SIGNAL_OF.get(alert.get("code")), alert["repo"], self._read_time(alert)
                record = self.state["per_repo"].get(repo) or {}
                if kind in WEIGHTY and repo not in done and self.cfg["signals"][kind]["enabled"] and at and now - at >= every and record.get("retry", 0) <= now:
                    oldest, kinds = due.get(repo) or (at, set())
                    due[repo] = (min(oldest, at), kinds | {kind})
        for repo, (_at, kinds) in sorted(due.items(), key=lambda kv: (kv[1][0], kv[0])):
            if len(self.rechecks) + len(kinds) > limit or sentinel_base.expired(deadline):
                break
            self.rechecks += [now] * len(kinds)
            self._scan_or_note(repo, now, kinds)

    def alerts_read_at(self):
        """The time of the oldest reading among the open alerts (None when there is none): how old what the panel shows is."""
        with self.lock:
            times = [self._read_time(a) for a in self.state["alerts"].values()]
        times = [t for t in times if t]
        return stamp(min(times)) if times else None

    def check_open(self, now=None):
        """Reads again, now, the repositories that have an open alert (the longest unread first, at most `max_repos_per_tick` and within `deadline_s`). GET only. Returns {"ok", "status",
        "repos", "failed", "left", "at"}; status is ok, off, quota (under `min_rate_remaining`), busy (a reading is going on) or wait (asked less than 30 seconds ago)."""
        now = time.time() if now is None else now
        answer = {"ok": False, "repos": 0, "failed": 0, "left": 0, "at": self.alerts_read_at() if self.enabled else None}
        if not self.enabled:
            return {**answer, "status": "off"}
        if self._paused_now():
            return {**answer, "status": "quota"}
        if not self.round_lock.acquire(blocking=False):
            return {**answer, "status": "busy"}
        try:
            if 0 <= now - self.checked_now < 30:
                return {**answer, "status": "wait"}
            self.checked_now = now
            with self.lock:
                open_in = {a["repo"] for a in self.state["alerts"].values()}
                wanted = sorted((r for r in self.scope() if r in open_in), key=lambda r: ((self.state["per_repo"].get(r) or {}).get("scanned", 0), r))
            deadline, done, failed = sentinel_base.round_deadline(self.cfg["deadline_s"]), 0, 0
            for repo in wanted[:self.cfg["max_repos_per_tick"]]:
                if sentinel_base.expired(deadline):
                    break
                done += 1
                failed += 0 if self._scan_or_note(repo, now) else 1
            self.persist()
            return {"ok": True, "status": "ok", "repos": done, "failed": failed, "left": len(wanted) - done, "at": self.alerts_read_at()}
        finally:
            self.round_lock.release()

    # -- one round
    def tick(self, now=None):
        with self.round_lock:
            return self._round(now)

    def _round(self, now=None):
        if not self.enabled:
            return False
        now = time.time() if now is None else now
        self.paused = self._paused_now()
        if self.paused:
            return False
        repos = self.scope()
        deadline, self.round_cut = sentinel_base.round_deadline(self.cfg["deadline_s"]), False
        done = set()
        for repo in self._order(repos, now)[:self.cfg["max_repos_per_tick"]]:
            if sentinel_base.expired(deadline):      # the round ran out of time: the rest waits for the next one and is named as not checked
                self.round_cut = True
                break
            done.add(repo)
            self._scan_or_note(repo, now)
        self._recheck_open(now, done, deadline)
        with self.lock:
            for gone in [r for r in self.state["per_repo"] if r not in repos]:
                self.state["per_repo"].pop(gone, None)
            for key in [k for k, a in self.state["alerts"].items() if a["repo"] not in repos]:
                self.state["alerts"].pop(key, None)
            sentinel_base.forget_errors(self.errors, repos)
            if repos and all((self.state["per_repo"].get(r) or {}).get("scanned") for r in repos):
                self.state["last_full_scan"] = stamp(now)
        self.persist()
        return True

    def scan(self, repo, now, only=None):
        """Reads one repository; with `only` (a set of alert sources) just those, and the repository does not count as read again."""
        owner = toolconfig.github_owner()
        with self.lock:
            mine = dict(self.state["per_repo"].get(repo) or {})
        etag, facts, unavailable = dict(mine.get("etag") or {}), dict(mine.get("facts") or {}), dict(mine.get("unavailable") or {})
        why = dict(mine.get("unavailable_why") or {})
        unread, silent = dict(mine.get("unread_since") or {}), set()
        source_read = dict(mine.get("source_read") or {})
        rules = self.cfg["signals"]

        def read(key, endpoint):
            """Reads one source; returns (status, body). A 304 keeps what was known; 403/404 mark the source unavailable for this repository."""
            status, body, tag = self.fetch(endpoint, etag.get(key, ""))
            if status == 200:
                etag[key] = tag
                unavailable.pop(key, None)
                why.pop(key, None)
            elif status in (403, 404, 451):
                etag.pop(key, None)
                unavailable[key] = status
                why[key] = why_of(status, self.last_message)
            return status, body

        def keep_unread(kind, fields):
            """What could not be read keeps the last answer (never a "fixed"); after UNREAD_KEEP it is dropped without an event."""
            if not any(f in facts for f in fields):
                return
            if now - unread.setdefault(kind, now) >= UNREAD_KEEP:
                for field in fields:
                    facts.pop(field, None)
                silent.add(kind)

        status, body = read("repo", f"repos/{owner}/{repo}") if only is None else (0, None)
        if status == 200 and isinstance(body, dict):
            facts["default_branch"] = body.get("default_branch") or "main"
            facts["archived"] = bool(body.get("archived"))
        if facts.get("archived"):
            facts = {"default_branch": facts.get("default_branch"), "archived": True}      # an archived repository is read-only: nothing to ask of it
            etag = {k: v for k, v in etag.items() if k == "repo"}      # what was dropped is read in full again if it is ever unarchived
        else:
            for kind, key, endpoint in (("dependabot", "dependabot", "dependabot/alerts"), ("code_scanning", "code_scanning", "code-scanning/alerts"), ("secret", "secret", "secret-scanning/alerts")):
                if not rules[kind]["enabled"] or (only is not None and kind not in only):
                    continue
                hide = "&hide_secret=true" if kind == "secret" else ""
                status, body = read(key, f"repos/{owner}/{repo}/{endpoint}?state=open&per_page={PER_PAGE}{hide}")
                if status == 200 and isinstance(body, list):
                    items = [i for i in body if isinstance(i, dict)][:PER_PAGE]
                    cut = False
                    if paging.next_link(self.last_link):
                        more = self.more_pages(endpoint)
                        items += [i for i in more["items"] if isinstance(i, dict)]
                        cut = more["cut"]
                    facts[kind] = {"items": items, "cut": cut}
                    if kind == "secret":
                        without_secrets({"facts": facts})
                    unread.pop(kind, None)
                elif status == 200:      # a 200 that is not a list is not a reading
                    unavailable[key] = 0
                    status = 0
                if status in (200, 304):
                    source_read[kind] = now
                if status == 304:
                    unread.pop(kind, None)
                elif status != 200:
                    # not readable now: the last thing known is kept (marked unread) instead of being closed as fixed; after UNREAD_KEEP it is dropped without an event
                    since = unread.setdefault(kind, now)
                    if now - since >= UNREAD_KEEP:
                        facts.pop(kind, None)
                        silent.add(kind)
            if rules["branch"]["enabled"] and only is None:
                branch = quote(facts.get("default_branch") or "main", safe="")
                # an ETag is only sent while the answer it stands for is still held: "304, unchanged" says nothing about an answer that was forgotten
                for key, fact in zip(BRANCH_ETAGS, ("branch_protected", "branch_flag", "branch_types")):
                    if fact not in facts:
                        etag.pop(key, None)
                status, _body = read("branch", f"repos/{owner}/{repo}/branches/{branch}/protection")
                if status == 200:
                    facts["branch_protected"] = True
                    facts.pop("branch_rules", None)
                elif status == 404:
                    # no classic protection: the branch may still be protected by a ruleset (`protected` of the branch and the active rules of the branch say so) before it is called unprotected
                    unavailable.pop("branch", None)
                    why.pop("branch", None)
                    protected, types = False, None
                    meta_status, meta = self._side(etag, "branch_meta", f"repos/{owner}/{repo}/branches/{branch}")
                    if meta_status == 200 and isinstance(meta, dict):
                        facts["branch_flag"] = bool(meta.get("protected"))
                    if meta_status in (200, 304):
                        protected = bool(facts.get("branch_flag"))
                    rules_status, rules_body = self._side(etag, "branch_rules", f"repos/{owner}/{repo}/rules/branches/{branch}")
                    if rules_status == 200 and isinstance(rules_body, list):
                        facts["branch_types"] = sorted({str(r.get("type")) for r in rules_body if isinstance(r, dict) and r.get("type")})
                    if rules_status in (200, 304):
                        types = facts.get("branch_types")
                        protected = protected or bool(types)
                    if meta_status == 0 and rules_status == 0:
                        pass      # neither side read answered (a refusal, a timeout): that is not "no rule", so what was known stays and nothing is called unprotected
                    else:
                        facts["branch_protected"] = protected
                        if types is not None and protected:
                            facts["branch_rules"] = types
                        else:
                            facts.pop("branch_rules", None)
                elif status == 200:
                    unread.pop("branch", None)
                elif status != 304:
                    keep_unread("branch", ("branch_protected", "branch_rules"))
            if rules["workflow"]["enabled"] and only is None:
                status, body = read("workflow", f"repos/{owner}/{repo}/actions/permissions/workflow")
                if status == 200 and isinstance(body, dict):
                    facts["workflow_permissions"] = body.get("default_workflow_permissions")
                    unread.pop("workflow", None)
                elif status != 304:
                    keep_unread("workflow", ("workflow_permissions",))
            if only is not None:
                pass
            elif rules["runs_deleted"]["enabled"]:
                status, body = read("runs", f"repos/{owner}/{repo}/actions/runs?per_page=100")      # a 304 means the list did not change, so nothing left it

                def ask(run_id):
                    return self.fetch(f"repos/{owner}/{repo}/actions/runs/{run_id}")[0]
                if status == 200 and isinstance(body, dict) and isinstance(body.get("workflow_runs"), list):
                    watch = rules["runs_deleted"]
                    facts["runs_seen"], facts["runs_deleted"], _checks = deleted_runs.update(facts.get("runs_seen") or [], facts.get("runs_deleted"), body["workflow_runs"], facts.get("default_branch") or "main",
                                                                                           now, watch["check_window_days"], watch["max_checks"], ask)
            else:
                facts.pop("runs_seen", None)
                facts.pop("runs_deleted", None)
            if only is None and rules["codeowners"]["enabled"] and (facts.get("codeowners") is not True) and now - mine.get("codeowners_at", 0) >= CODEOWNERS_EVERY:
                found_file, refused = False, False
                for path in CODEOWNERS_PATHS:
                    status, _body, _tag = self.fetch(f"repos/{owner}/{repo}/contents/{path}")
                    if status == 200:
                        found_file = True
                        break
                    refused = refused or status != 404
                if found_file or not refused:      # a refusal on the way says nothing about whether the file exists
                    facts["codeowners"] = found_file
                    mine["codeowners_at"] = now
        self._commit(repo, facts, etag, unavailable, mine.get("codeowners_at", 0), now, unread, silent, {k: v for k, v in why.items() if k in unavailable}, source_read, None if only is None else mine.get("scanned"))

    def _commit(self, repo, facts, etag, unavailable, codeowners_at, now, unread=None, silent=(), why=None, source_read=None, scanned=None):
        """Applies the rules to what is known of one repository, replaces its alerts, and writes the events of what changed (nothing the first time the repository is looked at)."""
        with self.lock:
            before = {k: a for k, a in self.state["alerts"].items() if a["repo"] == repo}
            first = not (self.state["per_repo"].get(repo) or {}).get("scanned")
            found = evaluate(repo, facts, self.cfg, now, before)
            for key in before:
                self.state["alerts"].pop(key, None)
            for key, alert in found.items():      # `updated` = when what the alert says last changed (a silence "until it changes" ends then); `read_at` = when it was last read
                old = before.get(key)
                if old:
                    same = old.get("detail") == alert.get("detail") and old.get("level") == alert.get("level")
                    alert["changed_at"] = (old.get("changed_at") or old["created_at"]) if same else stamp(now)
            self.state["alerts"].update(found)
            self.state["per_repo"][repo] = {"scanned": scanned or now, "source_read": dict(source_read or {}), "etag": etag, "facts": facts, "unavailable": unavailable, "unavailable_why": dict(why or {}), "codeowners_at": codeowners_at, "unread_since": dict(unread or {}), "logic": BRANCH_LOGIC}
        if first:
            return
        # an alert that disappears because its source stopped answering (silent) was not fixed: no "fixed" event
        out = [self._event("security_new", found[k]) for k in found if k not in before] + [self._event("security_fixed", before[k]) for k in before if k not in found and SIGNAL_OF[before[k]["code"]] not in silent]
        if out:
            self.feed.emit(out)

    def _title(self, alert):
        d = alert.get("detail") or {}
        if alert["code"] == "security.branch_unprotected" and d.get("missing"):
            return i18n.t("security.t.branch_weak", repo=alert["repo"], branch=d.get("branch", ""), missing=d["missing"])
        tools = " (%s)" % d["tools"] if d.get("tools") else ""
        return i18n.t(TITLE_KEYS[alert["code"]], repo=alert["repo"], n=d.get("n", 0), critical=d.get("critical", 0), workflow=d.get("workflow", ""), actor=d.get("actor", ""), high=d.get("high", 0), branch=d.get("branch", "")) + tools

    def _event(self, kind, alert):
        title = self._title(alert)
        return {"kind": kind, "code": alert["code"], "level": ("ok" if kind == "security_fixed" else ("bad" if alert["level"] in ("critical", "error") else "warn")), "repo": alert["repo"],
                "owner": events.owner_of(alert["repo"]), "sentinel": self.name, "account_id": self.account_id, "text": i18n.t("evt." + kind, title=title), "url": None,
                "args": {"signal": SIGNAL_OF[alert["code"]], **{k: v for k, v in (alert.get("detail") or {}).items() if isinstance(v, (int, str))}}}

    def persist(self):
        with self.lock:
            payload = json.dumps(self.state, ensure_ascii=False)
        try:
            state_io.save_text(STATE_FILE, payload)
        except OSError:
            pass

    # -- the contract
    def get_alerts(self):
        if not self.enabled:
            return []
        with self.lock:
            items = list(self.state["alerts"].values())
            unread = {r: dict(v.get("unread_since") or {}) for r, v in self.state["per_repo"].items()}
            read = {a["id"]: self._read_time(a) for a in items}
        return [{"id": a["id"], "code": a["code"], "level": a["level"], "sentinel": self.name, "account_id": self.account_id, "repo": a["repo"], "title": self._title(a),
                 "details": {"signal": SIGNAL_OF[a["code"]], **(a.get("detail") or {}), "updated": a.get("changed_at") or a["created_at"], "opened_at": a["created_at"], **({"read_at": stamp(read[a["id"]])} if read.get(a["id"]) else {}), **({"unread_since": stamp(unread[a["repo"]][SIGNAL_OF[a["code"]]])} if SIGNAL_OF[a["code"]] in unread.get(a["repo"], {}) else {})},
                 "created_at": a["created_at"]} for a in sorted(items, key=lambda x: x["id"])]

    def unavailable(self):
        """{signal: number of repositories where GitHub does not answer it} (the feature is off or the login may not read it)."""
        names = {"dependabot": "dependabot", "code_scanning": "code_scanning", "secret": "secret", "branch": "branch", "workflow": "workflow"}
        out = {}
        with self.lock:
            for record in self.state["per_repo"].values():
                for key in (record.get("unavailable") or {}):
                    if key in names:
                        out[names[key]] = out.get(names[key], 0) + 1
        return out

    def unavailable_why(self):
        """{reason: {signal: repositories}} for the sources GitHub did not answer, with the reason (`plan`, `permission`, `off`; a source with no recorded reason counts as `off`), so "N/A (plan)" is told from "no access"."""
        out = {}
        with self.lock:
            for record in self.state["per_repo"].values():
                why = record.get("unavailable_why") or {}
                for key in (record.get("unavailable") or {}):
                    if key in SIGNALS:
                        reason = why.get(key) if why.get(key) in ("plan", "permission", "off") else "off"
                        row = out.setdefault(reason, {})
                        row[key] = row.get(key, 0) + 1
        return out

    def unavailable_repos(self, limit=20):
        """{reason: {signal: [repositories]}} like `unavailable_why`, with the names (at most `limit` for each signal): the coverage warning says WHICH repositories GitHub did not let us read."""
        out = {}
        with self.lock:
            for name, record in sorted(self.state["per_repo"].items()):
                why = record.get("unavailable_why") or {}
                for key in (record.get("unavailable") or {}):
                    if key in SIGNALS:
                        reason = why.get(key) if why.get(key) in ("plan", "permission", "off") else "off"
                        names = out.setdefault(reason, {}).setdefault(key, [])
                        if len(names) < limit:
                            names.append(name)
        return out

    def source_coverage(self):
        """(readable, total): over the repositories already looked at, how many of their (repository, source) pairs for the sources that weigh in the penalty (Dependabot, code scanning, secrets; the
        ones switched on) answered. A repository that GitHub did not let us read counts as seen only for what it said, never as a clean one. Archived repositories have nothing to ask and are left out."""
        return self.source_counts()[:2]

    def source_counts(self):
        """(readable, total, na_plan): like `source_coverage`; with `plan_na` on (the default) the pairs the plan of the account does not have are left out of both figures and counted apart as `na_plan`:
        they are neither a failure nor a clean source."""
        repos, rules = self.scope(), self.cfg["signals"]
        wanted = [k for k in WEIGHTY if rules[k]["enabled"]]
        readable = total = na_plan = 0
        with self.lock:
            for r in repos:
                record = self.state["per_repo"].get(r) or {}
                if not record.get("scanned") or (record.get("facts") or {}).get("archived"):
                    continue
                for k in wanted:
                    if self.cfg["plan_na"] and k in (record.get("unavailable") or {}) and (record.get("unavailable_why") or {}).get(k) == "plan":
                        na_plan += 1
                        continue
                    total += 1
                    readable += 0 if k in (record.get("unavailable") or {}) else 1
        return readable, total, na_plan

    def min_source_coverage(self):
        from github_actions_monitor.scoring import engine as score_engine
        return score_engine.settings(self.config)["min_coverage"]

    def never_read(self):
        if not self.enabled:
            return set()
        repos = self.scope()
        with self.lock:
            return set(sentinel_base.never_looked(repos, self.state["per_repo"]))

    def get_status(self):
        """The state, with its `lifecycle` (healthy | degraded | paused | error | off): no alerts only means something when it is healthy."""
        status = self._status()
        status["lifecycle"] = sentinel_base.lifecycle(status)
        return status

    def _status(self):
        if not self.enabled:
            return {"enabled": False, "level": "off", "loading": "", "errors": [], "refresh_seconds": self.refresh_seconds, "repos_in_scope": 0, "repos_checked": 0, "last_full_scan": None, "paused": False,
                    "unavailable": {}, "unavailable_why": {}, "sources_na_plan": 0}
        repos = self.scope()
        with self.lock:
            checked = sum(1 for r in repos if (self.state["per_repo"].get(r) or {}).get("scanned"))
            alerts = list(self.state["alerts"].values())
            last = self.state["last_full_scan"]
        level = "unknown" if not checked else ("bad" if any(a["level"] in ("critical", "error") for a in alerts) else ("warn" if alerts else "ok"))
        readable, total, na_plan = self.source_counts()
        if level == "ok" and ((total and readable / total < self.min_source_coverage()) or (na_plan and not total)):
            level = "unknown"      # nothing open because most of what weighs could not be read (or the plan has none of it): not a clean bill of health
        unseen = len(self.never_read())
        waiting = bool(unseen and level == "ok")      # nothing open in what was read says nothing of what was not
        if waiting:
            level = "unknown"
        return {"sources_readable": readable, "sources_total": total, "sources_na_plan": na_plan, "unavailable_why": self.unavailable_why(), "enabled": True, "level": level, "loading": "" if checked or not repos else "starting", "errors": [{"section": r, "at": e["at"], "message": e.get("message", ""), "kind": e.get("kind") or error_kind(e.get("message"))} for r, e in sorted(self.errors.items())], "error_kinds": error_counts(self.errors),
                "refresh_seconds": self.refresh_seconds, "alerts_read_at": self.alerts_read_at(), "repos_in_scope": len(repos), "repos_checked": checked, "last_full_scan": last, "paused": self.paused, "unavailable": self.unavailable(), "unavailable_repos": self.unavailable_repos(), "unchecked": sentinel_base.unchecked(repos, self.state["per_repo"]), "unchecked_count": unseen, "waiting_unread": waiting, "round_cut": self.round_cut}

    def get_metrics(self):
        if not self.enabled:
            return {}
        with self.lock:
            alerts = list(self.state["alerts"].values())
        return {"security_alerts": len(alerts), "security_critical": sum(1 for a in alerts if a["level"] == "critical"), "security_penalty": penalty(alerts, self.cfg),
                "security_repos_checked": self.get_status()["repos_checked"], "security_sources_readable": self.source_coverage()[0], "security_sources_total": self.source_coverage()[1], "security_sources_na_plan": self.source_counts()[2], "security_calls_last_hour": len([t for t in self.calls if t > time.time() - 3600])}

    def get_config_schema(self):
        flat = {k: v for k, v in DEFAULTS.items() if k not in ("signals", "penalty")}
        for name, entry in DEFAULTS["signals"].items():
            for key, value in entry.items():
                flat[f"signals.{name}.{key}"] = value
        names = ((bool, "bool"), (int, "int"), (str, "str"), (list, "list"), (dict, "dict"))
        return {"name": self.name, "keys": {k: {"type": next(n for t, n in names if isinstance(v, t)), "default": v} for k, v in sorted(flat.items())}, "groups": []}

    def snapshot(self):
        status = self.get_status()
        return {"enabled": status["enabled"], "level": status["level"], "status": status, "alerts": self.get_alerts()}
