#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""One normalised record for every `uses:` of a workflow or of a composite action. Pure text.

Known limitations: the file is read by its lines (no YAML parser), so a `uses:` built by an anchor, an alias or an expression, or written inside a flow mapping, is not seen; a ref is a tag or a
branch by its name only (`ref_kind` "name"), because the file does not say which; nothing is looked up on GitHub."""
import re

from github_actions_monitor.security import lint_attack

SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
NOTE_RE = re.compile(r"#\s*(?:tag\s*=\s*)?(v?\d{1,4}(?:\.\d{1,6}){0,3})(?![\w.-])")
KINDS = ("workflow", "action", "dependabot", "other")


def classify(text):
    """What a file is, by its keys at the top: "workflow", "action", "dependabot" or "other"."""
    keys = {m.group(1) for line in str(text)[:262144].split("\n") for m in [re.match(r"['\"]?([A-Za-z0-9_-]+)['\"]?\s*:", line)] if m}
    if "jobs" in keys:
        return "workflow"
    if "runs" in keys:
        return "action"
    return "dependabot" if {"version", "updates"} <= keys else "other"


def _form(spec):
    """(form, action, path, ref, ref_kind) of the text of one `uses:`."""
    if spec.startswith("docker://"):
        image, at, digest = spec[9:].partition("@")
        return "docker", image, "", digest if at else (image.rsplit(":", 1)[1] if ":" in image.rsplit("/", 1)[-1] else ""), "digest" if at else "name"
    if spec.startswith("./") or spec.startswith("../"):
        return ("local_workflow" if spec.endswith((".yml", ".yaml")) else "local_action"), "", spec, "", "local"
    if "${{" in spec:
        return "expression", "", "", "", "unknown"
    name, at, ref = spec.partition("@")
    parts = name.split("/")
    if len(parts) < 2:
        return "unknown", name, "", ref, "unknown"
    path = "/".join(parts[2:])
    form = "reusable_workflow" if path.endswith((".yml", ".yaml")) else "action"
    return form, "/".join(parts[:2]), path, ref, "sha" if SHA_RE.match(ref) else "name" if at and ref else "none"


def records(text, file="workflow.yml", own_owners=()):
    """[{"file", "line", "uses", "form", "action", "path", "ref", "ref_kind", "version_note", "own"}] in the order of the file."""
    out = []
    own = {str(o).lower() for o in own_owners}
    for number, line in enumerate(str(text)[:1048576].replace("\r\n", "\n").split("\n")[:20000], 1):
        match = lint_attack.USES_RE.match(line[:4000])
        if not match:
            continue
        spec = match.group(1)
        form, action, path, ref, ref_kind = _form(spec)
        note = NOTE_RE.search(line[:4000])
        out.append({"file": file, "line": number, "uses": spec[:300], "form": form, "action": action, "path": path, "ref": ref, "ref_kind": ref_kind,
                    "version_note": note.group(1) if note else "", "own": form.startswith("local") or action.split("/", 1)[0].lower() in own})
    return out
