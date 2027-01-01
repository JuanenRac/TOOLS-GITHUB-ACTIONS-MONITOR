# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The Collab sentinel (1.7.3): open issues and pull requests that need a person, on a clock of its own and read only.

It is the second sentinel behind the contract of `sentinel_base.BaseSentinel` (the first is the CI one). It never writes to GitHub: every call is a GET of the list of open issues and the list
of open pull requests of one repository (conditional reads through the same client and cache as the rest of the monitor, so a repository that did not change costs no allowance), plus, for
the pull requests that could conflict, the detail of the pull request. Nothing else is read and nothing is sent.

What it flags (all of it can be tuned or silenced under `sentinels.collab.rules`):
  collab.issue.stale       an open issue with no activity for `issue_stale_days`
  collab.issue.critical    an open issue with one of the `issue_critical_labels` (always, whatever its age)
  collab.issue.external    (only with `watch_external_comments`) an issue or a pull request opened by someone outside the team that nobody has answered after `external_days` days
                           (`team_members` names the people who are part of the team even when GitHub does not say so; only a flag is kept, never a name)
  collab.pr.review_pending a pull request with a requested review that has waited `pr_review_pending_days`
  collab.pr.draft_old      a draft pull request older than `pr_draft_max_days`
  collab.pr.conflict       a pull request that has had conflicts for `pr_conflict_days`
Bots are left out (the Dependabot pull requests are the A4 check of the CI sentinel), and so is anything that carries one of the `ignore_labels` (`monitor:ignore` by default; the label is put by a person on
GitHub, the monitor never writes one). A silence of the monitor itself (an alert, a rule or the whole sentinel for some hours) is made in the Alerts tab (`alert_center.py`).

Cost: a round reads at most `max_repos_per_tick` repositories, two calls each (and up to six pull request details per round), the ones scanned longest ago first and the ones with an open
alert a little sooner, and it pauses while the allowance is below `min_rate_remaining`. One page of 100 per list: a repository with more than 100 open issues is read by recency. The state
(`collab_state.json`, next to the monitor) keeps the open alerts so that a restart announces nothing again; the events of the first look at a repository are not written (only the changes after it).
"""
import json
import os      # noqa: F401
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path      # noqa: F401

from github_actions_monitor.data_pipeline import etagcache
from github_actions_monitor.data_pipeline import events
from github_actions_monitor.data_pipeline import paging
from github_actions_monitor import i18n
from github_actions_monitor.sentinels import sentinel_base
from github_actions_monitor.app import toolconfig
from github_actions_monitor.security import private_io      # noqa: F401
from github_actions_monitor.storage import state_io

from github_actions_monitor.util import paths
STATE_FILE = paths.place("collab_state.json")
PER_PAGE = 100
SEARCH_PAGES = 5                     # pages of 100 of the Search API for each kind (it never gives more than 1000 results)
DETAILS_PER_TICK = 6                 # pull request details read in one round (the only calls beyond the two lists of a repository)
DETAIL_EVERY = 6 * 3600              # a pull request is looked at again for conflicts at most this often
OUTSIDE = ("NONE", "FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR", "CONTRIBUTOR", "MANNEQUIN")      # author_association of someone who is not part of the team
DEFAULTS = {
    "enabled": False, "refresh_seconds": 600, "max_repos_per_tick": 10, "deadline_s": 30, "min_rate_remaining": 1000, "repos": "all", "search_api": False,
    "rules": {"issue_stale_days": 14, "issue_critical_labels": ["security", "critical"], "pr_review_pending_days": 3, "pr_draft_max_days": 30, "pr_conflict_days": 7, "watch_external_comments": False, "external_days": 1, "team_members": [], "ignore_labels": ["monitor:ignore"]},
}
BOUNDS = {"refresh_seconds": (60, 86400), "max_repos_per_tick": (1, 100), "deadline_s": (0, 600), "min_rate_remaining": (100, 5000), "issue_stale_days": (1, 365), "pr_review_pending_days": (1, 90),
          "pr_draft_max_days": (1, 365), "pr_conflict_days": (1, 90), "external_days": (1, 90)}
TITLE_KEYS = {"collab.issue.stale": "collab.t.issue_stale", "collab.issue.critical": "collab.t.issue_critical", "collab.issue.external": "collab.t.issue_external",
              "collab.pr.review_pending": "collab.t.pr_review", "collab.pr.draft_old": "collab.t.pr_draft", "collab.pr.conflict": "collab.t.pr_conflict"}
LEVELS = {"collab.issue.stale": "warning", "collab.issue.critical": "error", "collab.issue.external": "warning", "collab.pr.review_pending": "warning", "collab.pr.draft_old": "info",
          "collab.pr.conflict": "warning"}


def settings(config):
    """The merged settings of `sentinels.collab` over DEFAULTS: unknown keys are dropped, a value of the wrong type or out of range keeps the default."""
    merged = json.loads(json.dumps(DEFAULTS))
    block = ((config or {}).get("sentinels") or {}).get("collab") if isinstance((config or {}).get("sentinels"), dict) else None
    if not isinstance(block, dict):
        return merged

    def number(value, key):
        low, high = BOUNDS[key]
        return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else None

    if isinstance(block.get("enabled"), bool):
        merged["enabled"] = block["enabled"]
    if isinstance(block.get("search_api"), bool):
        merged["search_api"] = block["search_api"]
    for key in ("refresh_seconds", "max_repos_per_tick", "deadline_s", "min_rate_remaining"):
        if number(block.get(key), key) is not None:
            merged[key] = block[key]
    repos = block.get("repos")
    if repos == "all" or (isinstance(repos, list) and all(isinstance(r, str) for r in repos)) or (isinstance(repos, dict) and isinstance(repos.get("ecosystems"), list)):
        merged["repos"] = repos
    rules = block.get("rules")
    if isinstance(rules, dict):
        for key in ("issue_stale_days", "pr_review_pending_days", "pr_draft_max_days", "pr_conflict_days", "external_days"):
            if number(rules.get(key), key) is not None:
                merged["rules"][key] = rules[key]
        labels = rules.get("issue_critical_labels")
        if isinstance(labels, list) and all(isinstance(x, str) for x in labels):
            merged["rules"]["issue_critical_labels"] = labels[:50]
        team = rules.get("team_members")
        if isinstance(team, list) and all(isinstance(x, str) and 0 < len(x) <= 60 for x in team):
            merged["rules"]["team_members"] = [x.lower() for x in team[:100]]
        ignore = rules.get("ignore_labels")
        if isinstance(ignore, list) and all(isinstance(x, str) for x in ignore):
            merged["rules"]["ignore_labels"] = ignore[:50]
        if isinstance(rules.get("watch_external_comments"), bool):
            merged["rules"]["watch_external_comments"] = rules["watch_external_comments"]
    return merged


def parse_time(text):
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() if text else None
    except (TypeError, ValueError):
        return None


def stamp(now):
    return datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_state(path):
    try:
        data = state_io.load_json(path)
        if isinstance(data, dict) and isinstance(data.get("alerts"), dict) and isinstance(data.get("per_repo"), dict):
            # a hand-edited or half-written file keeps only the entries the rest of the code can read (an alert is a dict with a repo, a repository record is a dict)
            data["alerts"] = {str(k): v for k, v in data["alerts"].items() if isinstance(v, dict) and isinstance(v.get("repo"), str)}
            data["per_repo"] = {str(k): v for k, v in data["per_repo"].items() if isinstance(v, dict)}
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return {"alerts": {}, "per_repo": {}, "last_full_scan": None}


def _member(raw, team):
    """True when the author is in the list of the team (`team_members`); only this flag is kept, never the name."""
    return bool(team) and str((raw.get("user") or {}).get("login") or "").lower() in team


def slim_issue(raw, team=()):
    """What is kept of an issue: enough to apply every rule again later without asking GitHub (no body, no author name)."""
    return {"member": _member(raw, team), "number": raw.get("number"), "title": str(raw.get("title") or "")[:140], "url": str(raw.get("html_url") or ""), "created": raw.get("created_at"), "updated": raw.get("updated_at"),
            "labels": [str(l.get("name", ""))[:60] for l in raw.get("labels") or [] if isinstance(l, dict)][:30], "bot": (raw.get("user") or {}).get("type") == "Bot",
            "assoc": raw.get("author_association"), "comments": int(raw.get("comments") or 0)}


def slim_pull(raw, before=None, team=()):
    """The same for a pull request; the notes about conflicts (`dirty_since`, `checked`, `seen`) are carried over from the previous look."""
    before = before or {}
    return {"assoc": raw.get("author_association"), "member": _member(raw, team), "touched": bool(raw.get("updated_at") and raw.get("updated_at") != raw.get("created_at")), "number": raw.get("number"), "title": str(raw.get("title") or "")[:140], "url": str(raw.get("html_url") or ""), "created": raw.get("created_at"), "updated": raw.get("updated_at"),
            "draft": bool(raw.get("draft")), "labels": [str(l.get("name", ""))[:60] for l in raw.get("labels") or [] if isinstance(l, dict)][:30], "review_requested": bool(raw.get("requested_reviewers") or raw.get("requested_teams")) if "requested_reviewers" in raw or "requested_teams" in raw else bool(before.get("review_requested")), "bot": (raw.get("user") or {}).get("type") == "Bot",
            "dirty_since": before.get("dirty_since"), "checked": before.get("checked", 0), "seen": before.get("seen")}


def evaluate(repo, issues, prs, rules, now, known=None):
    """{alert id: alert} of one repository from its slim issues and pull requests, at time `now` (seconds). Pure: no reading, no writing. `known` are the alerts already open (they keep their `created_at`)."""
    known, found = known or {}, {}
    critical = {x.lower() for x in rules["issue_critical_labels"]}
    ignored = {x.lower() for x in rules.get("ignore_labels") or []}       # a label put on GitHub by a person: the item raises no alert (the monitor never writes labels)

    def days(ref):
        when = parse_time(ref)
        return None if when is None else (now - when) / 86400

    def add(code, item, ref, labels=None):
        key = f"{code}:{repo}:{item['number']}"
        found[key] = {"id": key, "code": code, "level": LEVELS[code], "repo": repo, "kind": "pr" if "draft" in item else "issue", "number": item["number"], "title": item["title"], "url": item["url"], "ref": ref, "labels": labels or [], "updated": item.get("updated"),
                      "created_at": (known.get(key) or {}).get("created_at") or stamp(now)}

    for issue in issues:
        if issue.get("bot") or ignored & {l.lower() for l in issue["labels"]}:
            continue
        hit = [l for l in issue["labels"] if l.lower() in critical]
        idle, age = days(issue["updated"]), days(issue["created"])
        if hit:
            add("collab.issue.critical", issue, issue["updated"], hit)
        elif idle is not None and idle >= rules["issue_stale_days"]:
            add("collab.issue.stale", issue, issue["updated"])
        if rules["watch_external_comments"] and issue.get("assoc") in OUTSIDE and not issue.get("member") and not issue.get("comments") and age is not None and age >= rules.get("external_days", 1):
            add("collab.issue.external", issue, issue["created"])
    for pull in prs:
        if pull.get("bot") or ignored & {l.lower() for l in pull.get("labels") or []}:
            continue
        age, idle = days(pull["created"]), days(pull["updated"])
        if rules["watch_external_comments"] and pull.get("assoc") in OUTSIDE and not pull.get("member") and not pull.get("touched") and not pull.get("review_requested") and age is not None and age >= rules.get("external_days", 1):
            add("collab.issue.external", pull, pull["created"])      # a pull request from outside that nobody has touched: the same code, the title says it is a pull request
        if pull["draft"]:
            if age is not None and age >= rules["pr_draft_max_days"]:
                add("collab.pr.draft_old", pull, pull["created"])
            continue
        if pull["review_requested"] and idle is not None and idle >= rules["pr_review_pending_days"]:
            add("collab.pr.review_pending", pull, pull["updated"])
        if pull.get("dirty_since") and (now - pull["dirty_since"]) / 86400 >= rules["pr_conflict_days"]:
            add("collab.pr.conflict", pull, stamp(pull["dirty_since"]))
    return found


class SentinelCollab(sentinel_base.BaseSentinel):
    round_cut = False      # the last round stopped for lack of time (deadline_s) and left repositories for the next one
    name = "collab"

    def __init__(self, ctx, config):
        super().__init__(ctx, config)
        self.cfg = settings(config)
        self.lock = threading.RLock()
        self.state = load_state(STATE_FILE)
        self.calls, self.errors, self.paused = [], {}, False
        self.pages = paging.settings(config)["collab_pages"]      # pages of 100 followed for the issues and the pull requests of a repository
        self.search_cut = []      # [{"kind", "seen", "total"}]: what the Search API said there is beyond what was read
        self.feed = events.Feed(events.EVENTS_FILE, events.STATE_FILE)      # the paths of now: an account redirects them before this is built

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

    def fetch_list(self, endpoint, etag):
        """(status, list or None, etag): a conditional read of one list. 304 = unchanged (no allowance used). Without the `run_gh` of the monitor (a test, a script) it is a plain read."""
        self._count()
        run = (self.ctx or {}).get("run_gh")
        if run is None:
            data = self.ctx["gh"]("api", endpoint, retries=1)
            return 200, (data if isinstance(data, list) else []), ""
        code, out, err = run(["api", "-i"] + (["-H", f"If-None-Match: {etag}"] if etag else []) + [endpoint])
        status, headers, body = etagcache.split_response(out)
        if status == 304 and etag:
            return 304, None, etag
        if code != 0 or status not in (200, 0):
            raise RuntimeError((err or out or "gh failed").strip()[:200])
        try:
            data = json.loads(body) if body.strip() else []
        except ValueError:
            raise RuntimeError("the answer of the API is not valid JSON") from None
        tag = headers.get("etag", "")
        return 200, (data if isinstance(data, list) else []), (tag if etagcache.ETAG_RE.match(tag) else "")

    def fetch_pages(self, base, etag):
        """(status, list, etag, cut): the first page is the conditional read (a 304 costs nothing); while a page is full the next ones are read, up to `pagination.collab_pages`.
        `cut` = the last page read was still full: there may be more than what was read."""
        status, data, tag = self.fetch_list(f"{base}&per_page={PER_PAGE}", etag)
        if status != 200 or len(data) < PER_PAGE:
            return status, data, tag, False
        cut, page = True, 2
        while page <= self.pages:
            more_status, more, _tag = self.fetch_list(f"{base}&per_page={PER_PAGE}&page={page}", "")
            if more_status != 200:
                break
            data = data + more
            if len(more) < PER_PAGE:
                cut = False
                break
            page += 1
        return 200, data, tag, cut

    def read_one(self, endpoint):
        self._count()
        data = self.ctx["gh"]("api", endpoint, retries=1)
        return data if isinstance(data, dict) else {}

    def search_lists(self, owner):
        """With `search_api` on: ALL the open issues and pull requests of the account in a few calls of the Search API (its own allowance, 30 a minute) instead of two lists for each repository.
        {repo: {"issues": [raw], "prs": [raw]}}, or None when the account name is not plain or any page fails (the round then reads each repository as before)."""
        if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", str(owner or "")):
            return None
        lists, cuts = {}, []
        try:
            for kind, key in (("issue", "issues"), ("pr", "prs")):
                seen, total = 0, None
                for page in range(1, SEARCH_PAGES + 1):
                    data = self.read_one(f"search/issues?q=user:{owner}+is:open+is:{kind}&sort=updated&order=desc&per_page={PER_PAGE}&page={page}")
                    if data.get("incomplete_results") is True:
                        raise RuntimeError("the search answered with incomplete results")
                    items = [i for i in (data.get("items") if isinstance(data.get("items"), list) else []) if isinstance(i, dict)]
                    total = data.get("total_count") if isinstance(data.get("total_count"), int) and not isinstance(data.get("total_count"), bool) else total
                    seen += len(items)
                    for item in items:
                        repo = str(item.get("repository_url") or "").rsplit("/", 1)[-1]
                        if repo:
                            lists.setdefault(repo, {"issues": [], "prs": []})[key].append(item)
                    if len(items) < PER_PAGE:
                        break
                if total is not None and seen < total:
                    cuts.append({"kind": key, "seen": seen, "total": total})      # the Search API never gives more than 1000 results: the rest is not seen
            self.search_cut = cuts
            if cuts:
                return None      # what does not fit in a search cannot be told from what was solved: each repository is read as usual
        except Exception as error:   # noqa: BLE001 - a way to read less never stops the round: the usual reading takes over
            self.errors["search"] = {"message": str(error)[:80], "at": stamp(time.time())}
            return None
        self.errors.pop("search", None)
        return lists

    def scope(self):
        repos = list(self.ctx["repos_fn"]())
        wanted = self.cfg["repos"]
        if isinstance(wanted, list):
            return [r for r in repos if r in wanted]
        if isinstance(wanted, dict):
            return [r for r in repos if self.ctx["eco_fn"](r) in wanted["ecosystems"]]
        return repos

    def _order(self, repos):
        open_in = {a["repo"] for a in self.state["alerts"].values()}
        def key(repo):
            seen = self.state["per_repo"].get(repo) or {}
            return max(seen.get("scanned", 0), seen.get("tried", 0)) - (self.refresh_seconds * 3 if r_open(repo) else 0), repo

        def r_open(repo):
            return repo in open_in and not (self.state["per_repo"].get(repo) or {}).get("fails")
        return sorted(repos, key=key)

    # -- one round
    def tick(self, now=None):
        if not self.enabled:
            return False
        now = time.time() if now is None else now
        rate = ((self.ctx.get("data_fn") or (lambda: None))() or {}).get("rate")
        self.paused = bool(rate and rate.get("remaining", 10 ** 9) < self.cfg["min_rate_remaining"])
        if self.paused:
            return False
        repos = self.scope()
        budget = [DETAILS_PER_TICK]
        found = self.search_lists(toolconfig.github_owner()) if self.cfg["search_api"] else None
        deadline, self.round_cut = sentinel_base.round_deadline(self.cfg["deadline_s"]), False
        turn = [r for r in self._order(repos) if found is not None or ((self.state["per_repo"].get(r) or {}).get("retry") or 0) <= now]
        for repo in turn[:(len(repos) if found is not None else self.cfg["max_repos_per_tick"])]:
            if sentinel_base.expired(deadline):      # the round ran out of time: the rest waits for the next one and is named as not checked
                self.round_cut = True
                break
            try:
                self.scan(repo, now, budget, found)
                self.errors.pop(repo, None)
            except Exception as error:     # one repository that fails never stops the round
                self.errors[repo] = {"message": str(error)[:80], "at": stamp(now)}
                with self.lock:
                    mine = self.state["per_repo"].setdefault(repo, {})
                    mine["fails"] = min(12, mine.get("fails", 0) + 1)
                    mine["tried"] = now
                    mine["retry"] = now + min(6 * 3600, 300 * 2 ** (mine["fails"] - 1))      # longer after each failure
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

    def scan(self, repo, now, budget, found=None):
        owner = toolconfig.github_owner()
        with self.lock:
            mine = dict(self.state["per_repo"].get(repo) or {})
        etag = dict(mine.get("etag") or {})
        issues, prs = mine.get("issues") or [], mine.get("prs") or []
        if found is not None:      # the lists came from the Search API: the same slim items, nothing more is asked for them
            raw = found.get(repo) or {"issues": [], "prs": []}
            before = {p["number"]: p for p in prs}
            team = set(self.cfg["rules"]["team_members"])
            issues = self._slim_each(repo, "issues", raw["issues"], lambda i: slim_issue(i, team))
            prs = self._slim_each(repo, "prs", raw["prs"], lambda p: slim_pull(p, before.get(p.get("number")), team))
            self.details(owner, repo, prs, budget, now)
            self._commit(repo, issues, prs, etag, now)
            return
        cut = dict(mine.get("cut") or {})
        status, data, tag, cut_now = self.fetch_pages(f"repos/{owner}/{repo}/issues?state=open&sort=updated&direction=desc", etag.get("issues", "") if mine.get("issues") is not None else "")
        if status == 200:
            team = set(self.cfg["rules"]["team_members"])
            issues, etag["issues"], cut["issues"] = self._slim_each(repo, "issues", [i for i in data if isinstance(i, dict) and "pull_request" not in i], lambda i: slim_issue(i, team)), tag, cut_now      # the issues list also holds the pull requests: they are the other list
        status, data, tag, cut_now = self.fetch_pages(f"repos/{owner}/{repo}/pulls?state=open&sort=updated&direction=desc", etag.get("pulls", "") if mine.get("prs") is not None else "")
        if status == 200:
            before = {p["number"]: p for p in prs}
            team = set(self.cfg["rules"]["team_members"])
            prs, etag["pulls"], cut["prs"] = self._slim_each(repo, "prs", [p for p in data if isinstance(p, dict)], lambda p: slim_pull(p, before.get(p.get("number")), team)), tag, cut_now
        self.details(owner, repo, prs, budget, now)
        self._commit(repo, issues, prs, etag, now, cut)

    def _slim_each(self, repo, kind, raw, make):
        """The slim form of each item of a list, one item at a time: an item that cannot be read (a malformed answer) is skipped and the repository says so (`errors`), it never takes the other items or the repository with it."""
        out, bad = [], 0
        for item in raw:
            try:
                out.append(make(item))
            except Exception:   # noqa: BLE001 - one bad item never aborts the repository
                bad += 1
        key = f"{repo}:{kind}"
        if bad:
            self.errors[key] = {"message": f"{bad} {kind} skipped: unreadable", "at": stamp(time.time())}
        else:
            self.errors.pop(key, None)
        return out

    def details(self, owner, repo, prs, budget, now):
        """The conflicts of the pull requests that changed (the only calls beyond the lists), at most `budget` in one round."""
        for pull in prs:
            if pull["draft"] or pull["bot"]:
                continue
            due = pull.get("seen") != pull["updated"] or now - pull.get("checked", 0) >= DETAIL_EVERY
            if due and budget[0] > 0:
                budget[0] -= 1
                try:
                    dirty = self.read_one(f"repos/{owner}/{repo}/pulls/{pull['number']}").get("mergeable_state") == "dirty"
                except Exception:   # noqa: BLE001 - one pull request that cannot be read is asked again next time, the others go on
                    budget[0] += 1
                    continue
                pull["dirty_since"] = (pull.get("dirty_since") or now) if dirty else None
                pull["checked"], pull["seen"] = now, pull["updated"]

    def _commit(self, repo, issues, prs, etag, now, cut=None):
        """Applies the rules to what is known of one repository, replaces its alerts, and writes the events of what changed (nothing the first time the repository is looked at)."""
        with self.lock:
            before = {k: a for k, a in self.state["alerts"].items() if a["repo"] == repo}
            first = not (self.state["per_repo"].get(repo) or {}).get("scanned")
            found = evaluate(repo, issues, prs, self.cfg["rules"], now, before)
            for key in before:
                self.state["alerts"].pop(key, None)
            self.state["alerts"].update(found)
            self.state["per_repo"][repo] = {"scanned": now, "etag": etag, "issues": issues, "prs": prs, "cut": {k: bool(v) for k, v in (cut or {}).items()}}
        if first:
            return
        out = [self._event("collab_new", found[k]) for k in found if k not in before] + [self._event("collab_fixed", before[k]) for k in before if k not in found]
        if out:
            self.feed.emit(out)

    def _title(self, alert):
        when = parse_time(alert.get("ref"))
        days = int((time.time() - when) // 86400) if when else 0
        key = "collab.t.pr_external" if alert["code"] == "collab.issue.external" and alert.get("kind") == "pr" else TITLE_KEYS[alert["code"]]
        return i18n.t(key, repo=alert["repo"], number=alert["number"], title=alert["title"], days=days, labels=", ".join(alert.get("labels") or []))

    def _event(self, kind, alert):
        title = self._title(alert)
        return {"kind": kind, "code": alert["code"], "level": ("ok" if kind == "collab_fixed" else ("bad" if alert["level"] == "error" else "warn")), "repo": alert["repo"], "owner": events.owner_of(alert["repo"]),
                "sentinel": self.name, "account_id": self.account_id, "text": i18n.t("evt." + kind, title=title), "url": alert["url"] or None, "args": {"number": alert["number"], "title": alert["title"]}}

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
        return [{"id": a["id"], "code": a["code"], "level": a["level"], "sentinel": self.name, "account_id": self.account_id, "repo": a["repo"], "title": self._title(a),
                 "details": {"number": a["number"], "title": a["title"], "url": a["url"], "labels": a.get("labels") or [], "updated": a.get("updated")}, "created_at": a["created_at"]} for a in sorted(items, key=lambda x: x["id"])]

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
            return {"enabled": False, "level": "off", "loading": "", "errors": [], "refresh_seconds": self.refresh_seconds, "repos_in_scope": 0, "repos_checked": 0, "last_full_scan": None, "paused": False}
        repos = self.scope()
        with self.lock:
            checked = sum(1 for r in repos if (self.state["per_repo"].get(r) or {}).get("scanned"))
            alerts = list(self.state["alerts"].values())
            last = self.state["last_full_scan"]
            cut = sorted(r for r in repos if any(((self.state["per_repo"].get(r) or {}).get("cut") or {}).values()))
        level = "unknown" if not checked else ("bad" if any(a["level"] == "error" for a in alerts) else ("warn" if alerts else "ok"))
        unseen = len(self.never_read())
        waiting = bool(unseen and level == "ok")      # nothing open in what was read says nothing of what was not
        if waiting:
            level = "unknown"
        return {"enabled": True, "level": level, "loading": "" if checked or not repos else "starting", "errors": [{"section": r, "at": e["at"]} for r, e in sorted(self.errors.items())],
                "refresh_seconds": self.refresh_seconds, "repos_in_scope": len(repos), "repos_checked": checked, "last_full_scan": last, "paused": self.paused,
                "truncated": cut[:20], "truncated_count": len(cut), "pages": self.pages, "search_cut": list(self.search_cut),
                "unchecked": sentinel_base.unchecked(repos, self.state["per_repo"]), "unchecked_count": unseen, "waiting_unread": waiting, "round_cut": self.round_cut}

    def get_metrics(self):
        if not self.enabled:
            return {}
        return {"collab_alerts": len(self.state["alerts"]), "collab_repos_checked": self.get_status()["repos_checked"], "collab_calls_last_hour": len([t for t in self.calls if t > time.time() - 3600])}

    def get_config_schema(self):
        flat = {k: v for k, v in DEFAULTS.items() if k != "rules"}
        flat.update({f"rules.{k}": v for k, v in DEFAULTS["rules"].items()})
        names = ((bool, "bool"), (int, "int"), (str, "str"), (list, "list"), (dict, "dict"))
        return {"name": self.name, "keys": {k: {"type": next(n for t, n in names if isinstance(v, t)), "default": v} for k, v in sorted(flat.items())}, "groups": []}

    def snapshot(self):
        """What the page shows: the state and the alerts, in the language of the request."""
        status = self.get_status()
        return {"enabled": status["enabled"], "level": status["level"], "status": status, "alerts": self.get_alerts()}
