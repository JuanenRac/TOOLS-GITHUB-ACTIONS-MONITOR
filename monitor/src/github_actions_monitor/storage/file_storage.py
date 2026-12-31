# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The file backend: the layout of accounts/<id>/ exactly as the monitor has always written it.

    <root>/<id>/actions_monitor.json                  the configuration
    <root>/<id>/sentinel_state/<name>.json            the state of the sentinels (sentinel_cache, sentinel_history, sentinel_ai_cache, collab_state ...)
    <root>/<id>/events/events_monitor.jsonl           the feed, one JSON object per line
    <root>/<id>/events/events_state.json              what the feed already announced
    <root>/<id>/analytics/analytics_history.json      the samples of the analytics
    <root>/<id>/alert_mutes.json, update_check.json ...   the small documents
    <root>/_global/<kind>.json                        the global records (users, user_accounts, sessions)

`layout="flat"` is the installation without an accounts/ folder (one account, "default", with its files next to the launchers): the same items under the old names
(`events_monitor.jsonl`, `sentinel_cache.json`, ...), so a person who never moved to accounts/ keeps every file where it is. Lite and the individual mode of Complete use this backend.

Every write goes to a temporary file with a name of its own, is flushed to the disk and replaces the target with os.replace; the feed is appended with one write per line.
"""
import json
import os
import shutil
import time
from pathlib import Path

from github_actions_monitor.accounts import accounts as accounts_module
from github_actions_monitor.security import private_io
from github_actions_monitor.util import paths
from github_actions_monitor.storage import archive, base, locks

EVENTS_REL = "events/events_monitor.jsonl"
ANALYTICS_REL = "analytics/analytics_history.json"
SCORES_REL = "analytics/score_snapshots.json"      # {hour: snapshot}
SCORES_NOW_REL = "analytics/score_current.json"      # the hour being written: it is saved many times, so it stays out of the large file until the next hour begins
CONFIG_REL = "actions_monitor.json"
SENTINEL_DIR = "sentinel_state"
#: documents with a home of their own in the layout of 1.7; any other name goes to state/<name>.json
DOC_PATHS = {"events_state": "events/events_state.json", "alert_mutes": "alert_mutes.json", "update_check": "update_check.json", "welcome_state": "welcome_state.json",
             "orgs_state": "orgs_state.json", "degraded": "degraded.json"}
#: the sentinel states that exist in the flat installation
FLAT_SENTINELS = ("sentinel_cache", "sentinel_history", "sentinel_ai_cache", "collab_state", "security_state", "supply_state", "delivery_state")
FLAT_ACCOUNT = "default"
GLOBAL_DIR = "_global"      # not a valid account id (it starts with an underscore), so it can never be the folder of an account
_FLAT_NAMES = {new: old for old, new in accounts_module.LEGACY}
_RETRIES = 6


def _unique_tmp(path):
    return archive.unique_tmp(path)


def atomic_write(path, text):
    """Replaces `path` with `text`: temporary file next to it (own name per process and thread), flushed to the disk, then os.replace; mode 0600. Retries a few times where the
    system holds the target for a moment (Windows)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = _unique_tmp(path)
    data = text.encode("utf-8") if isinstance(text, str) else bytes(text)
    try:
        fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), private_io.FILE_MODE)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        for attempt in range(_RETRIES):
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if attempt == _RETRIES - 1:
                    raise
                time.sleep(0.05 * (attempt + 1))
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    private_io._fix_mode(path, private_io.FILE_MODE)


DAMAGED_NOTES = []      # the names of the files that were set aside as damaged since this process started


def _set_aside(path):
    """Moves a file that exists, is not empty and cannot be understood to `<name>.damaged` (the newest one wins) so that the next save does not erase it; the move is noted in the degraded list."""
    path = Path(path)
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return
        os.replace(path, path.with_name(path.name + ".damaged"))
    except OSError:
        return
    DAMAGED_NOTES.append(path.name)
    del DAMAGED_NOTES[:-50]
    try:
        from github_actions_monitor.app import degraded
        degraded.note("storage.damaged", OSError(f"{path.name} could not be read and was kept as {path.name}.damaged"))
    except Exception:   # noqa: BLE001 - noting it must not fail either
        pass


def read_json(path, kind=dict, default=None, strict=False):
    """The JSON of a file when it is a `kind` (dict / list), else `default` (a missing, empty, damaged or wrong-shaped file reads as nothing).
    A file that exists and cannot be read for a moment (Windows keeps files that a backup, an antivirus or an editor has open) is read again a few times; if it still cannot be read it is `default`,
    or an OSError with `strict=True`: whoever reads to change and save must never write on top of a file that it could not read."""
    last = None
    for attempt in range(_RETRIES):
        try:
            value = json.loads(Path(path).read_text(encoding="utf-8"))
            return value if isinstance(value, kind) else default
        except FileNotFoundError:
            return default
        except ValueError:
            if strict:
                _set_aside(path)      # whoever reads to change and save must not write a new document over one it could not understand: the damaged one is kept apart
            return default
        except OSError as error:
            last = error
            time.sleep(0.05 * (attempt + 1))
    if strict:
        raise last
    return default


def parse_lines(text):
    """(events, bad): the lines of a feed that are JSON objects, and how many were not."""
    out, bad = [], 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if isinstance(value, dict):
            out.append(value)
        else:
            bad += 1
    return out, bad


class FileStorage(base.Storage):
    backend = "file"

    def __init__(self, root, layout="accounts"):
        if layout not in ("accounts", "flat"):
            raise base.StorageError("layout")
        self.root, self.layout = Path(root), layout

    def describe(self):
        return {"backend": self.backend, "layout": self.layout, "path": str(self.root)}

    # -- where things are
    def _account_dir(self, account_id):
        base.check_account(account_id)
        return self.root if self.layout == "flat" else self.root / account_id

    def _path(self, account_id, rel):
        """The file for `rel` (a name of the layout of accounts/<id>/); in the flat installation the old name of that file next to the launchers."""
        folder = self._account_dir(account_id)
        if self.layout == "flat":
            return paths.place(_FLAT_NAMES.get(rel, rel), folder)       # config/, data/, logs/ ... of the product folder
        return folder / rel

    def _doc_rel(self, name):
        base.check_name(name)
        return DOC_PATHS.get(name, f"state/{name}.json")

    def _sentinel_rel(self, sentinel):
        return f"{SENTINEL_DIR}/{base.check_name(sentinel)}.json"

    def events_path(self, account_id):
        return self._path(account_id, EVENTS_REL)

    def archive_dir(self, account_id):
        """Where the purge in mode "archive" puts the old events: events/archive/ of the account, outside the hot file."""
        return self.events_path(account_id).parent / "archive"

    def lock(self, account_id):
        """The lock the feed of this account is written under (the monitor's own feed takes the same one)."""
        return locks.path_lock(self.events_path(account_id))

    # -- configuration, sentinels, documents, analytics
    def load_config(self, account_id):
        return read_json(self._path(account_id, CONFIG_REL), dict, {})

    def save_config(self, account_id, data):
        atomic_write(self._path(account_id, CONFIG_REL), json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    def load_sentinel_state(self, account_id, sentinel):
        return read_json(self._path(account_id, self._sentinel_rel(sentinel)), dict, {})

    def save_sentinel_state(self, account_id, sentinel, data):
        atomic_write(self._path(account_id, self._sentinel_rel(sentinel)), json.dumps(data, ensure_ascii=False))

    def load_doc(self, account_id, name, default=None, strict=False):
        """`strict=True`: a document that exists but cannot be read raises OSError instead of reading as `default` (for whoever reads to change and save)."""
        return read_json(self._path(account_id, self._doc_rel(name)), dict, default, strict=strict)

    def save_doc(self, account_id, name, data):
        atomic_write(self._path(account_id, self._doc_rel(name)), json.dumps(data, ensure_ascii=False))

    def load_analytics(self, account_id):
        return read_json(self._path(account_id, ANALYTICS_REL), dict, {})

    def save_analytics(self, account_id, data):
        atomic_write(self._path(account_id, ANALYTICS_REL), json.dumps(data))

    # -- score snapshots
    def save_score_snapshot(self, account_id, hour, data):
        base.check_hour(hour)
        path, now_path = self._path(account_id, SCORES_REL), self._path(account_id, SCORES_NOW_REL)
        with locks.path_lock(path):
            held = read_json(now_path, dict, {}, strict=True)
            done = {h: v for h, v in held.items() if h != hour}
            if done:      # first the large file, then the small one: a stop between the two loses nothing
                current = read_json(path, dict, {}, strict=True)
                current.update(done)
                atomic_write(path, json.dumps(current, ensure_ascii=False, sort_keys=True))
            atomic_write(now_path, json.dumps({hour: data}, ensure_ascii=False, sort_keys=True))

    def load_score_snapshots(self, account_id, since=None, limit=None):
        if limit is not None and limit <= 0:
            return []
        current = self._all_scores(account_id)
        hours = sorted(h for h, v in current.items() if isinstance(h, str) and base.HOUR_RE.match(h) and isinstance(v, dict) and (not since or h >= since))
        if limit is not None:
            hours = hours[-int(limit):]
        return [{**current[h], "hour": h} for h in hours]

    def _all_scores(self, account_id):
        """{hour: snapshot} of the large file and of the hour being written."""
        with locks.path_lock(self._path(account_id, SCORES_REL)):
            current = read_json(self._path(account_id, SCORES_REL), dict, {})
            current.update(read_json(self._path(account_id, SCORES_NOW_REL), dict, {}))
        return current

    def purge_score_snapshots(self, account_id, before_hour):
        path = self._path(account_id, SCORES_REL)
        removed = set()
        with locks.path_lock(path):
            for part in (path, self._path(account_id, SCORES_NOW_REL)):
                current = read_json(part, dict, None, strict=True)
                if not current:
                    continue
                old = [h for h in current if isinstance(h, str) and h < before_hour]
                for hour in old:
                    del current[hour]
                if old:
                    atomic_write(part, json.dumps(current, ensure_ascii=False, sort_keys=True))
                    removed.update(old)
        return {"removed": len(removed)}

    # -- events
    def append_events(self, account_id, events):
        events = base.stamp_events(events)
        if not events:
            return
        path = self.events_path(account_id)
        lines = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events)
        path.parent.mkdir(parents=True, exist_ok=True)
        with locks.os_lock(path):      # other processes append to the same file: on Windows "append" is not one step, so two writers would lose or cut lines
            fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0), private_io.FILE_MODE)
            try:
                os.write(fd, lines.encode("utf-8"))      # one write for the whole batch: a line is never cut in two by another writer
                os.fsync(fd)
            finally:
                os.close(fd)

    def _read_events(self, account_id):
        try:
            text = self.events_path(account_id).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return [], 0
        return parse_lines(text)

    def load_events(self, account_id, since=None, limit=100):
        events, _bad = self._read_events(account_id)
        if since:
            events = [e for e in events if base.event_ts(e) >= since]
        events.sort(key=base.event_ts)      # stable: the order of writing is kept inside one second
        if limit is not None:
            events = events[-limit:] if limit > 0 else []
        return events

    def event_stats(self, account_id):
        path = self.events_path(account_id)
        events, bad = self._read_events(account_id)
        stamps = [base.event_ts(e) for e in events if base.event_ts(e)]
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        return {"count": len(events), "bytes": size, "oldest": min(stamps) if stamps else "", "newest": max(stamps) if stamps else "", "damaged": bad}

    def purge_events(self, account_id, before, archive_dir=None):
        path = self.events_path(account_id)
        with locks.path_lock(path):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                return {"removed": 0, "kept": 0, "archived": ""}
            keep, gone = [], []
            for line in text.splitlines():
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                except ValueError:
                    keep.append(line)      # a damaged line is not ours to delete
                    continue
                stamp = base.event_ts(value)
                (gone if stamp and stamp < before else keep).append(line)
            if not gone:
                return {"removed": 0, "kept": len(keep), "archived": ""}
            archived = ""
            if archive_dir:      # the archive is complete on the disk BEFORE the hot file loses a line
                archived = str(archive.write_archive(archive_dir, "events", gone))
            atomic_write(path, "".join(line + "\n" for line in keep))
            return {"removed": len(gone), "kept": len(keep), "archived": archived}

    def purge_analytics(self, account_id, before_day):
        path = self._path(account_id, ANALYTICS_REL)
        with locks.path_lock(path):
            data = read_json(path, dict, None, strict=True)
            if not data or not isinstance(data.get("daily"), dict):
                return {"removed": 0}
            old = [d for d in data["daily"] if isinstance(d, str) and d < before_day]
            for day in old:
                del data["daily"][day]
            for day in [d for d in data.get("daily_exec") or {} if d < before_day]:
                del data["daily_exec"][day]
            if old:
                atomic_write(path, json.dumps(data))
            return {"removed": len(old)}

    # -- global records
    def _records_path(self, kind):
        return (paths.place(GLOBAL_DIR, self.root) if self.layout == "flat" else self.root / GLOBAL_DIR) / f"{base.check_kind(kind)}.json"

    def _read_records(self, kind, strict=False):
        data = read_json(self._records_path(kind), dict, {}, strict=strict)
        rows = data.get("records")
        return rows if isinstance(rows, dict) else {}

    def _write_records(self, kind, rows):
        atomic_write(self._records_path(kind), json.dumps({"records": rows}, ensure_ascii=False))

    def put_record(self, kind, key, data, expires=None):
        base.check_key(key)
        if not isinstance(data, dict):
            raise base.StorageError("record data")
        with locks.os_lock(self._records_path(kind)):
            rows = self._read_records(kind, strict=True)
            rows[key] = {"data": data, "expires": expires}
            self._write_records(kind, rows)

    def get_record(self, kind, key):
        row = self._read_records(kind).get(base.check_key(key))
        return row.get("data") if isinstance(row, dict) else None

    def delete_record(self, kind, key):
        with locks.os_lock(self._records_path(kind)):
            rows = self._read_records(kind, strict=True)
            if base.check_key(key) not in rows:
                return False
            del rows[key]
            self._write_records(kind, rows)
            return True

    def list_records(self, kind):
        return {k: v.get("data") for k, v in self._read_records(kind).items() if isinstance(v, dict) and isinstance(v.get("data"), dict)}

    def purge_records(self, kind, expired_before):
        with locks.os_lock(self._records_path(kind)):
            rows = self._read_records(kind, strict=True)
            old = [k for k, v in rows.items() if isinstance(v, dict) and isinstance(v.get("expires"), (int, float)) and v["expires"] < expired_before]
            for key in old:
                del rows[key]
            if old:
                self._write_records(kind, rows)
            return len(old)

    def export_records(self):
        return {kind: {k: {"data": v.get("data"), "expires": v.get("expires")} for k, v in self._read_records(kind).items() if isinstance(v, dict) and isinstance(v.get("data"), dict)}
                for kind in base.RECORD_KINDS}

    def import_records(self, records):
        for kind in base.RECORD_KINDS:
            incoming = (records or {}).get(kind) or {}
            if not incoming:
                continue
            with locks.os_lock(self._records_path(kind)):
                rows = self._read_records(kind, strict=True)
                for key, row in incoming.items():
                    rows[base.check_key(key)] = {"data": row["data"], "expires": row.get("expires")}
                self._write_records(kind, rows)

    # -- accounts, export, import, verification
    def list_accounts(self):
        if self.layout == "flat":
            return [FLAT_ACCOUNT] if paths.place(CONFIG_REL, self.root).is_file() else []
        try:
            return sorted(p.name for p in self.root.iterdir() if p.is_dir() and base.ACCOUNT_RE.match(p.name) and (p / CONFIG_REL).is_file())
        except OSError:
            return []

    def _sentinel_names(self, account_id):
        if self.layout == "flat":
            return [n for n in FLAT_SENTINELS if self._path(account_id, self._sentinel_rel(n)).is_file()]
        folder = self._account_dir(account_id) / SENTINEL_DIR
        try:
            return sorted(p.stem for p in folder.glob("*.json") if base.NAME_RE.match(p.stem))
        except OSError:
            return []

    def _doc_names(self, account_id):
        names = [n for n in DOC_PATHS if self._path(account_id, DOC_PATHS[n]).is_file()]
        if self.layout != "flat":
            try:
                names += sorted(p.stem for p in (self._account_dir(account_id) / "state").glob("*.json") if base.NAME_RE.match(p.stem))
            except OSError:
                pass
        return names

    def export_account(self, account_id):
        events, bad = self._read_events(account_id)
        events.sort(key=base.event_ts)      # in time order, like the other backend; stable, so the order of writing is kept inside one second
        payload = {"config": self.load_config(account_id),
                   "sentinels": {n: self.load_sentinel_state(account_id, n) for n in self._sentinel_names(account_id)},
                   "docs": {n: self.load_doc(account_id, n, {}) for n in self._doc_names(account_id)},
                   "events": events, "analytics": self.load_analytics(account_id), "scores": self.load_score_snapshots(account_id)}
        if bad:
            payload["damaged_events"] = bad      # only when there are some: the migration tells the person how many lines it cannot copy
        return payload

    def import_account(self, account_id, payload):
        if payload.get("config"):
            self.save_config(account_id, payload["config"])
        for name, data in (payload.get("sentinels") or {}).items():
            self.save_sentinel_state(account_id, name, data)
        for name, data in (payload.get("docs") or {}).items():
            self.save_doc(account_id, name, data)
        if payload.get("analytics"):
            self.save_analytics(account_id, payload["analytics"])
        scores = {s["hour"]: {k: v for k, v in s.items() if k != "hour"} for s in payload.get("scores") or []
                  if isinstance(s, dict) and isinstance(s.get("hour"), str) and base.HOUR_RE.match(s["hour"])}
        score_path = self._path(account_id, SCORES_REL)
        with locks.path_lock(score_path):
            if scores or score_path.exists():
                atomic_write(score_path, json.dumps(scores, ensure_ascii=False, sort_keys=True))
            now_path = self._path(account_id, SCORES_NOW_REL)
            if now_path.exists():      # the imported hours replace everything
                atomic_write(now_path, "{}")
        events = [e for e in payload.get("events") or [] if isinstance(e, dict)]
        path = self.events_path(account_id)
        with locks.path_lock(path):
            if events or path.exists():
                atomic_write(path, "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events))

    def verify(self):
        problems = []
        for account_id in self.list_accounts():
            _events, bad = self._read_events(account_id)
            if bad:
                problems.append(f"{account_id}: {bad} damaged line(s) in the feed")
            folder = self._account_dir(account_id)
            for rel in [CONFIG_REL, ANALYTICS_REL, SCORES_REL, SCORES_NOW_REL, *DOC_PATHS.values(), *(f"{SENTINEL_DIR}/{n}.json" for n in self._sentinel_names(account_id))]:
                path = self._path(account_id, rel)
                if path.is_file() and read_json(path, dict, None) is None:
                    problems.append(f"{account_id}: {path.relative_to(folder).as_posix()} is not a JSON object")
        return problems


def move_aside(path, suffix):
    """Renames a file or folder to <name>.<suffix> (numbered if taken) and returns the new path; used by the restore to keep what it replaces."""
    path = Path(path)
    target, n = path.with_name(path.name + "." + suffix), 1
    while target.exists():
        n += 1
        target = path.with_name(f"{path.name}.{suffix}{n}")
    shutil.move(str(path), str(target))
    return target
