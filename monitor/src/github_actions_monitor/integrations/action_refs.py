# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Does the reference of a `uses:` line say what it seems to say? Three optional rules of the workflow linter (all off) that have to ask GitHub:

  repo_jacking          the owner of the action no longer exists (anybody can register the name) or the repository answers under another name
  ref_version_mismatch  the action is pinned to a commit and its comment names a version whose tag is another commit (`# v4` = any tag of the v4 family)
  impostor_commit       the commit is not the tip of a branch or tag and is not part of the default branch: it may live only in the network of forks

The reads share the cap of `action_health.Health` (`lint.maintenance.max_calls_per_tick`, the hourly budget and the gate of the allowance): without calls left nothing is judged. Answers are kept for
`lint.maintenance.refresh_seconds`. A read that fails never gives a finding. Read only; standard library only."""
import re

from github_actions_monitor.integrations import action_health

RULES = ("repo_jacking", "ref_version_mismatch", "impostor_commit")
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
NOTE_RE = re.compile(r"#\s*(?:tag\s*=\s*)?(v?\d{1,6}(?:\.\d{1,6}){0,3})(?![\w.-])")
MISSING = object()      # GitHub says it is not there


class Refs:
    def __init__(self, health):
        self.health = health
        self.cache = {}      # endpoint -> (time, answer)

    def _get(self, endpoint):
        """The answer of one read, MISSING when it is not there, None when it was not (or could not be) read."""
        health = self.health
        with health.lock:
            kept = self.cache.get(endpoint)
            if kept and health.clock() - kept[0] <= (action_health.FAILURE_PAUSE if kept[1] is None else health.refresh_seconds):
                return kept[1]
            if health.left < 1:
                return None
            health.left -= 1
            try:
                answer = health.read(endpoint)
            except Exception as error:      # noqa: BLE001 - no network, no access, allowance spent: nothing is judged
                from github_actions_monitor.integrations import remote_workflows
                answer = MISSING if remote_workflows.reason_of(error) == "not_found" else None
            self.cache[endpoint] = (health.clock(), answer)
            return answer

    def _tips(self, base, what):
        answer = self._get(f"{base}/{what}?per_page=100")
        if not isinstance(answer, list):
            return None
        return {str(item.get("name")): str((item.get("commit") or {}).get("sha")) for item in answer if isinstance(item, dict)}

    def jacked(self, owner, repo):
        answer = self._get(f"repos/{owner}/{repo}")
        if answer is MISSING:
            return "owner_gone" if self._get(f"users/{owner}") is MISSING else None
        if isinstance(answer, dict):
            full = str(answer.get("full_name") or "")
            if full and full.lower() != f"{owner}/{repo}".lower():
                return "renamed"
        return None

    def mismatch(self, owner, repo, sha, note):
        tags = self._tips(f"repos/{owner}/{repo}", "tags")
        if not tags:
            return None
        wanted = note.lstrip("vV")
        family = {name: tip for name, tip in tags.items() if name.lstrip("vV") == wanted or name.lstrip("vV").startswith(wanted + ".")}
        if family:
            return None if sha in family.values() else "other_commit"
        return "no_such_tag" if len(tags) < 100 else None      # a longer list was not read whole: say nothing

    def immutable(self, owner, repo, tag):
        """True when the tag has a release that GitHub keeps immutable (the tag cannot be moved to another commit any more); False when it has none or it is not immutable; None when it was not read."""
        if not re.match(r"^[A-Za-z0-9._+-]{1,128}\Z", tag or ""):
            return None
        answer = self._get(f"repos/{owner}/{repo}/releases/tags/{tag}")
        if answer is MISSING:
            return False
        return answer.get("immutable") is True if isinstance(answer, dict) else None

    def impostor(self, owner, repo, sha):
        base = f"repos/{owner}/{repo}"
        for what in ("tags", "branches"):
            tips = self._tips(base, what)
            if tips is None:
                return None
            if sha in tips.values():
                return None
        about = self._get(base)
        branch = about.get("default_branch") if isinstance(about, dict) else None
        if not branch:
            return None
        compared = self._get(f"{base}/compare/{branch}...{sha}?per_page=1")
        if compared is MISSING:
            return "unknown_commit"
        if isinstance(compared, dict) and compared.get("status") in ("ahead", "diverged"):
            return "off_default_branch"
        return None

    def findings(self, spec, line, on):
        """[(rule, detail, kind)] of one `uses:` value for the rules in `on`."""
        name = action_health.owner_repo(spec)
        if not name or not on:
            return []
        owner, repo = name
        ref = spec.split("@", 1)[1]
        out, short = [], f"{owner}/{repo}"
        if "repo_jacking" in on:
            kind = self.jacked(owner, repo)
            if kind:
                out.append(("repo_jacking", short, kind))
        if SHA_RE.match(ref):
            note = NOTE_RE.search(line)
            if "ref_version_mismatch" in on and note:
                kind = self.mismatch(owner, repo, ref, note.group(1))
                if kind:
                    out.append(("ref_version_mismatch", f"{short} # {note.group(1)}", kind))
            if "impostor_commit" in on:
                kind = self.impostor(owner, repo, ref)
                if kind:
                    out.append(("impostor_commit", spec[:200], kind))
        return out
