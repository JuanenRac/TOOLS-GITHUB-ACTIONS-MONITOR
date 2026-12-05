# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Reads the board definitions of the profile repository as DATA: the files are parsed, never imported and never run.

Understood: assignments at the top of a file of constants, lists, tuples, dictionaries, names defined before, `+` between sequences, and calls to a function of the same file whose body is a single `return`
of those (plus `apply_status_updates`, done here). Anything else is not a definition: the name that holds it is left out. Standard library only.
"""
import ast
import threading

MAX_FILE = 4 * 1024 * 1024
MAX_ITEMS = 20000      # the longest sequence or text a `+` may build
MAX_DEPTH = 40
MAX_STEPS = 500000      # the work one file may ask for: calls that fan out multiply it


class NotData(ValueError):
    pass


def _value(node, names, functions, depth=0):
    _work.steps = getattr(_work, "steps", 0) + 1
    if _work.steps > MAX_STEPS:
        raise NotData("too much work")
    if depth > MAX_DEPTH:
        raise NotData("too deep")
    walk = lambda child: _value(child, names, functions, depth + 1)      # noqa: E731
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.List):
        return [walk(x) for x in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(walk(x) for x in node.elts)
    if isinstance(node, ast.Dict) and all(k is not None for k in node.keys):
        return {walk(k): walk(v) for k, v in zip(node.keys, node.values, strict=True)}
    if isinstance(node, ast.Name) and node.id in names:
        return names[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = walk(node.left), walk(node.right)
        if type(left) is type(right) and isinstance(left, (str, list, tuple)) and len(left) + len(right) <= MAX_ITEMS:
            return left + right
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        args = [walk(x) for x in node.args]
        named = {k.arg: walk(k.value) for k in node.keywords if k.arg}
        if len(named) != len(node.keywords):
            raise NotData("unpacking")
        if node.func.id == "apply_status_updates" and len(args) == 2 and not named:
            return tuple({**item, **args[1].get(item.get("title"), {})} for item in args[0])
        if node.func.id in functions:
            return _call(functions[node.func.id], args, named, names, functions, depth)
    raise NotData(type(node).__name__)


_work = threading.local()      # the steps of the file being read, per thread


def _call(function, args, named, names, functions, depth):
    body = [s for s in function.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    spec = function.args
    if len(body) != 1 or not isinstance(body[0], ast.Return) or body[0].value is None or spec.vararg or spec.kwarg or spec.kwonlyargs or spec.posonlyargs:
        raise NotData("not a data function")
    params = [a.arg for a in spec.args]
    local = dict(zip(params[len(params) - len(spec.defaults):], (_value(d, names, functions, depth + 1) for d in spec.defaults), strict=True))
    if len(args) > len(params):
        raise NotData("arguments")
    local.update(zip(params, args, strict=False))
    local.update(named)
    if set(local) != set(params):
        raise NotData("arguments")
    return _value(body[0].value, {**names, **local}, functions, depth + 1)


def load(path):
    """The names a definitions file assigns, as plain data. Raises OSError, SyntaxError or ValueError when the file cannot be read."""
    if path.stat().st_size > MAX_FILE:
        raise NotData("file too big")
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    names, functions = {}, {}
    _work.steps = 0
    for statement in tree.body:
        if isinstance(statement, ast.FunctionDef) and not statement.decorator_list:
            functions[statement.name] = statement
            continue
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
            target, source = statement.targets[0], statement.value
        elif isinstance(statement, ast.AnnAssign) and statement.value is not None:
            target, source = statement.target, statement.value
        else:
            continue
        if not isinstance(target, ast.Name):
            continue
        try:
            names[target.id] = _value(source, names, functions)
        except (NotData, TypeError, AttributeError, KeyError, RecursionError):
            names.pop(target.id, None)      # a value this reader does not understand is never replaced by an older one
    return names


def summary(folder):
    """{board: {"title", "cards", "status": {name: count}}} from `roadmap_defs.py` and `seed_ecosystem_roadmap.py` of `folder` (a Path). Raises ValueError when a definition is not there."""
    seed = load(folder / "seed_ecosystem_roadmap.py")
    boards = load(folder / "roadmap_defs.py").get("ROADMAPS")
    items = seed.get("SEED_ITEMS")
    if not isinstance(boards, dict) or not isinstance(items, tuple):
        raise NotData("ROADMAPS or SEED_ITEMS is not plain data")

    def counted(title, states):
        return {"title": title, "cards": len(states), "status": {k: states.count(k) for k in set(states)}}

    try:
        out = {"hydra-umc": counted("HYDRA-UMC Roadmap", [i.get("status", "Backlog") for i in items])}
        for name, board in boards.items():
            updates = board.get("status_updates") or {}
            out[name] = counted(board["title"], [updates[i["title"]]["status"] if updates.get(i["title"]) else i.get("status", "Backlog") for i in board["items"]])
    except (TypeError, AttributeError, KeyError) as error:
        raise NotData("unexpected shape: " + type(error).__name__) from None
    return out
