#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The shape of a workflow file by indentation: mappings, lists and block scalars, each with its line. NOT a YAML parser: anchors, aliases, merge keys, tags and flow mappings are left as text, and
`sure` is False when the file uses something that could change the shape (a rule that needs the whole truth then says nothing). Linear over the lines; the depth is bounded."""
import re

MAX_DEPTH, MAX_NODES = 32, 20000
KEY_RE = re.compile(r"""^("[^"]{0,200}"|'[^']{0,200}'|[^\s"'#:{\[][^:#]{0,200}?|[^\s"'#:{\[])\s*:(?:\s+(.*))?\Z""")
BLOCK_RE = re.compile(r"^[|>][+-]?\d?\Z")
COMMENT_RE = re.compile(r"(?:^|\s)#.*\Z")


def plain(text):
    """The text of a scalar without its comment and quotes."""
    text = text.strip()
    if text[:1] in ("'", '"'):
        end = text.find(text[0], 1)
        if end > 0:
            return text[1:end]
    return COMMENT_RE.sub("", text).strip()


class Node:
    def __init__(self, key, line, indent, value="", raw=""):
        self.key, self.line, self.indent, self.value, self.raw, self.kids, self.block = key, line, indent, value, raw, [], False

    def get(self, key):
        return next((kid for kid in self.kids if kid.key == key), None)

    def keys(self):
        return [kid.key for kid in self.kids if kid.key is not None]

    def is_list(self):
        return bool(self.kids) and self.kids[0].key is None

    def items(self):
        """The scalars of a list written as `[a, b]`, as `- a` lines or as one value."""
        if self.kids:
            return [kid.value for kid in self.kids if kid.key is None and not kid.kids]
        if self.value.startswith("[") and self.value.endswith("]"):
            return [plain(part) for part in self.value[1:-1].split(",") if part.strip()]
        return [self.value] if self.value else []


def parse(lines):
    """(root, sure) of the lines of one file."""
    root = Node("", 0, -1)
    stack, sure, count = [root], True, 0
    block, block_indent = None, 0
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if block is not None:
            if not stripped:
                continue
            if len(line) - len(line.lstrip()) > block_indent:
                block.value += ("\n" if block.value else "") + stripped
                continue
            block = None
        if not stripped or stripped.startswith("#") or stripped in ("---", "..."):
            continue
        indent = len(line) - len(line.lstrip())
        text = line[indent:].rstrip()
        item = text == "-" or text.startswith("- ")
        count += 1
        if count > MAX_NODES:
            return root, False
        while len(stack) > 1:
            top = stack[-1]
            if top.indent < indent or (item and top.indent == indent and top.key is not None and not top.value and not (top.kids and not top.kids[0].key is None)):
                break
            stack.pop()
        if item:
            node = Node(None, number, indent)
            stack[-1].kids.append(node)
            stack.append(node)
            rest = text[1:].lstrip()
            if not rest:
                continue
            indent += len(text) - len(rest)
            text = rest
        match = KEY_RE.match(text)
        if match:
            value = (match.group(2) or "").strip()
            key = match.group(1).strip("\"'")
            if value.startswith("#"):
                value = ""
            node = Node(key, number, indent, raw=value)
            if BLOCK_RE.match(COMMENT_RE.sub("", value).strip()):
                node.block = True
                block, block_indent = node, indent
            else:
                node.value = plain(value)
            if key == "<<" or value.startswith(("*", "&")):
                sure = False
            stack[-1].kids.append(node)
            if len(stack) < MAX_DEPTH:
                stack.append(node)
        elif item:
            stack[-1].value, stack[-1].raw = plain(text), text
        else:
            sure = False      # a scalar over several lines, a flow that goes on: the shape may not be what it looks like
    return root, sure


def jobs(root):
    """[(name, node)] of the jobs of a workflow."""
    block = root.get("jobs")
    return [(kid.key, kid) for kid in block.kids if kid.key is not None] if block else []


def steps(job):
    block = job.get("steps")
    return [kid for kid in block.kids if kid.key is None] if block else []


def events(root):
    """{event: node or None} of `on:`."""
    node = root.get("on") or root.get("true")
    if node is None:
        return {}
    if node.kids and not node.is_list():
        return {kid.key: kid for kid in node.kids}
    return {name: None for name in node.items()}
