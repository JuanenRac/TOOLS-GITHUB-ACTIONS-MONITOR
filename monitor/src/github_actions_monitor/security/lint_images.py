# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Where a workflow names an image pinned by digest: `container:`, `services.<name>.image` and `docker://` in `uses:`. Pure text, no I/O; the judging of those references is
`integrations/image_digests.py` (rules `image_index_digest` and `image_stale_digest`, both optional and off). The scan is one linear pass."""
import re

from github_actions_monitor.security.lint_attack import USES_RE, code

RULES = ("image_index_digest", "image_stale_digest")
KEY_RE = re.compile(r"^(\s*)(?:-\s+)?([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*\Z")
MAX_REFS = 200


def refs(lines):
    """[(line number from 1, reference, (start, end) of the reference in the line)] of the images with a digest named by the file."""
    out, parents = [], []      # parents: [(indent, key)] of the lines above that open a block
    for number, raw in enumerate(lines, 1):
        if len(out) >= MAX_REFS:
            break
        if "@sha256:" not in raw:
            line = code(raw)
            match = KEY_RE.match(line)
            if match and match.group(3) == "":
                indent = len(match.group(1)) + (2 if re.match(r"\s*-\s", line) else 0)
                parents = [p for p in parents if p[0] < indent] + [(indent, match.group(2))]
            continue
        uses = USES_RE.match(raw)
        if uses and uses.group(1).startswith("docker://"):
            out.append((number, uses.group(1)[len("docker://"):], uses.span(1)))
            continue
        match = KEY_RE.match(code(raw))
        if not match:
            continue
        key, value = match.group(2), match.group(3).strip("\"'")
        indent = len(match.group(1)) + (2 if re.match(r"\s*-\s", raw) else 0)
        inside = [k for i, k in parents if i < indent]
        if (key == "container" and value) or (key == "image" and ("container" in inside or "services" in inside)):
            at = raw.find(value)
            out.append((number, value, (at, at + len(value))))
    return out
