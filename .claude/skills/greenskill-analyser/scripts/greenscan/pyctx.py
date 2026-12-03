"""Python support: :class:`~greenscan.lexer.CodeIndex` built from the ``ast`` (precise loop / function /
handler spans) plus light type inference used by the Python detectors."""
from __future__ import annotations

import ast
import re
from functools import cached_property
from typing import Iterator

from .lexer import CodeIndex, Literal, Region, build_indent_index, mask

_HANDLER_DECO = re.compile(r"\.(?:route|get|post|put|delete|patch|websocket|api_route|head|options)\b|"
                           r"\bapi_view\b|\brequire_(?:GET|POST|http_methods)\b|\blogin_required\b|\bview\b")
_HANDLER_METHOD = re.compile(r"^do_(?:GET|POST|PUT|DELETE|PATCH|HEAD)$")


class PyIndex(CodeIndex):
    """CodeIndex whose regions come from the AST. Exposes ``tree`` and ``off(node)``."""

    tree: ast.Module

    @cached_property
    def parents(self) -> dict[ast.AST, ast.AST]:
        return {child: parent for parent in ast.walk(self.tree) for child in ast.iter_child_nodes(parent)}

    @cached_property
    def names(self) -> dict[str, list[ast.Name]]:
        names: dict[str, list[ast.Name]] = {}
        for node in self.parents:
            if isinstance(node, ast.Name):
                names.setdefault(node.id, []).append(node)
        return names

    @cached_property
    def other_bindings(self) -> set[str]:
        names: set[str] = set()
        for node in self.parents:
            if isinstance(node, ast.arg):
                names.add(node.arg)
            elif isinstance(node, ast.alias):
                names.add(node.asname or node.name.split(".")[0])
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
            elif isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar, ast.MatchMapping)):
                name = node.rest if isinstance(node, ast.MatchMapping) else node.name
                if name:
                    names.add(name)
        return names

    def enclosing_nodes(self, node: ast.AST) -> Iterator[ast.AST]:
        while node in self.parents:
            node = self.parents[node]
            yield node

    def small_iter(self, node: ast.AST) -> bool:
        """Recognize bounded literals and names that are initialized once and used read-only."""
        if isinstance(node, ast.Call) and not node.keywords:
            if isinstance(node.func, ast.Name) and node.func.id in ("enumerate", "sorted", "range"):
                name = node.func.id
                if name in self.other_bindings or any(isinstance(n.ctx, ast.Store) for n in self.names[name]):
                    return False
                if name != "range" and node.args:
                    return self.small_iter(node.args[0])
            if isinstance(node.func, ast.Attribute) and node.func.attr in ("keys", "items", "values") and not node.args:
                return self.small_iter(node.func.value)
        if not isinstance(node, ast.Name):
            return _small_iter(node)
        if node.id in self.other_bindings:
            return False
        references = self.names[node.id]
        writes = [ref for ref in references if not isinstance(ref.ctx, ast.Load)]
        if len(writes) != 1 or self.off(writes[0]) >= self.off(node):
            return False
        assignment = self.parents[writes[0]]
        if not isinstance(assignment, (ast.Assign, ast.AnnAssign)) or (
            isinstance(assignment, ast.Assign) and len(assignment.targets) != 1
        ):
            return False
        if self.parents[assignment] not in self.enclosing_nodes(node) or not isinstance(
            assignment.value, (ast.Tuple, ast.List, ast.Set, ast.Dict)
        ) or not _small_iter(assignment.value):
            return False
        return isinstance(assignment.value, ast.Tuple) or all(
            _read_only(ref, self.parents[ref]) for ref in references if ref is not writes[0]
        )

    def off(self, node: ast.AST, end: bool = False) -> int:
        """Character offset of an AST node start (or end)."""
        if end:
            ln, col = getattr(node, "end_lineno", None), getattr(node, "end_col_offset", None)
        else:
            ln, col = getattr(node, "lineno", None), getattr(node, "col_offset", None)
        if ln is None or col is None:
            return 0
        start = self.offset_of_line(ln)
        line = self.line_text(ln)
        if line.isascii():
            return start + col
        return start + len(line.encode("utf-8")[:col].decode("utf-8", "replace"))


def _read_only(ref: ast.Name, parent: ast.AST) -> bool:
    if isinstance(parent, (ast.For, ast.comprehension)):
        return parent.iter is ref
    if isinstance(parent, ast.Compare):
        return any(rhs is ref and isinstance(op, (ast.In, ast.NotIn))
                   for op, rhs in zip(parent.ops, parent.comparators))
    if isinstance(parent, ast.Attribute):
        return parent.attr in ("count", "index", "items", "keys", "values")
    return isinstance(parent, ast.Call) and isinstance(parent.func, ast.Name) and (
        parent.func.id in ("len", "enumerate", "sorted")
    )


def _small_iter(it: ast.AST | None) -> bool:
    if isinstance(it, (ast.Tuple, ast.List, ast.Set)):
        return len(it.elts) <= 8 and not any(isinstance(e, ast.Starred) for e in it.elts)
    if isinstance(it, ast.Dict):
        return len(it.keys) <= 8 and None not in it.keys
    if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range" and not it.keywords:
        values = []
        for arg in it.args:
            negative = isinstance(arg, ast.UnaryOp) and isinstance(arg.op, ast.USub)
            literal = arg.operand if negative else arg
            if not isinstance(literal, ast.Constant) or type(literal.value) is not int:
                return False
            values.append(-literal.value if negative else literal.value)
        if 1 <= len(values) <= 3:
            try:
                return len(range(*values)) <= 16
            except (ValueError, OverflowError):
                pass
    return False


def _target_names(t: ast.AST) -> tuple[str, ...]:
    return tuple(n.id for n in ast.walk(t) if isinstance(n, ast.Name))


def _unparse(node: ast.AST | None) -> str:
    if node is None:
        return ""
    try:
        return ast.unparse(node)
    except Exception:  # pragma: no cover
        return ""


def build_py_index(text: str) -> PyIndex | CodeIndex:
    """Parse ``text``; fall back to an indentation index when it is not valid Python 3."""
    masked, literals = mask(text, "python")
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        idx = build_indent_index(text, masked, literals)
        idx.tree = None  # type: ignore[attr-defined]
        return idx
    idx = PyIndex(text, masked, literals, [])
    idx.tree = tree
    regions: list[Region] = []
    handler_classes: set[ast.ClassDef] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases = " ".join(_unparse(b) for b in node.bases)
            if re.search(r"Handler|View|Resource|Controller", bases):
                handler_classes.add(node)
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    child._gs_cls = node  # type: ignore[attr-defined]
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            s = idx.off(node.body[0]) if node.body else idx.off(node)
            r = Region(s, idx.off(node, end=True), "func", head=f"def {node.name}", head_start=idx.off(node),
                       name=node.name, is_async=isinstance(node, ast.AsyncFunctionDef))
            decos = " ".join(_unparse(d) for d in node.decorator_list)
            args = [a.arg for a in node.args.args]
            cls = getattr(node, "_gs_cls", None)
            if _HANDLER_DECO.search(decos) or _HANDLER_METHOD.match(node.name) or \
                    (args[:1] in (["request"], ["req"])) or (args[:2] == ["self", "request"]) or \
                    (cls in handler_classes and node.name.lower() in ("get", "post", "put", "delete", "patch")):
                r.handler = True
            r.extra["node"] = node
            regions.append(r)
        elif isinstance(node, ast.ClassDef):
            s = idx.off(node.body[0]) if node.body else idx.off(node)
            regions.append(Region(s, idx.off(node, end=True), "class", head=f"class {node.name}",
                                  head_start=idx.off(node), name=node.name))
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            s = idx.off(node.body[0])
            r = Region(s, idx.off(node, end=True), "loop", head_start=idx.off(node))
            if isinstance(node, ast.While):
                r.head = "while " + _unparse(node.test)
                r.infinite = isinstance(node.test, ast.Constant) and bool(node.test.value)
            else:
                r.head = f"for {_unparse(node.target)} in {_unparse(node.iter)}"
                r.loop_vars = _target_names(node.target)
                r.iterable = _unparse(node.iter)
                r.small = isinstance(node, ast.For) and idx.small_iter(node.iter)
                r.extra["async_for"] = isinstance(node, ast.AsyncFor)
            r.extra["node"] = node
            regions.append(r)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            g0 = node.generators[0]
            r = Region(idx.off(node), idx.off(node, end=True), "iter", head_start=idx.off(node))
            r.skip = (idx.off(g0.iter), idx.off(g0.iter, end=True))
            r.loop_vars = tuple(v for g in node.generators for v in _target_names(g.target))
            r.iterable = _unparse(g0.iter)
            r.small = len(node.generators) == 1 and not g0.is_async and idx.small_iter(g0.iter)
            r.head = f"for {_unparse(g0.target)} in {r.iterable}"
            r.extra["node"] = node
            regions.append(r)
        elif isinstance(node, ast.Lambda):
            r = Region(idx.off(node), idx.off(node, end=True), "lambda", head="lambda", head_start=idx.off(node),
                       loop_vars=tuple(a.arg for a in node.args.args))
            regions.append(r)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("map", "filter") \
                and node.args and isinstance(node.args[0], ast.Lambda) and len(node.args) > 1:
            r = Region(idx.off(node.args[0]), idx.off(node.args[0], end=True), "iter", head=node.func.id,
                       head_start=idx.off(node), iterable=_unparse(node.args[1]),
                       loop_vars=tuple(a.arg for a in node.args[0].args.args))
            regions.append(r)
    idx.regions = regions
    idx._build_tree(regions)
    return idx


# ---------------------------------------------------------------------------------------------------------
# Light type inference
# ---------------------------------------------------------------------------------------------------------
_STR_CALLS = {"str", "repr", "format", "chr", "input"}
_STR_METHODS = {"strip", "lstrip", "rstrip", "lower", "upper", "replace", "format", "join", "decode", "title",
                "capitalize", "casefold", "zfill", "center", "ljust", "rjust", "read", "readline", "getvalue",
                "strftime", "hexdigest", "isoformat"}


def kind_of_expr(node: ast.AST | None) -> str | None:
    """Coarse static type of an expression: str|list|tuple|set|dict|number|bytes|deque|None."""
    if node is None:
        return None
    if isinstance(node, ast.Constant):
        v = node.value
        if isinstance(v, str):
            return "str"
        if isinstance(v, bytes):
            return "bytes"
        if isinstance(v, bool) or v is None:
            return None
        if isinstance(v, (int, float, complex)):
            return "number"
    if isinstance(node, ast.JoinedStr):
        return "str"
    if isinstance(node, (ast.List, ast.ListComp)):
        return "list"
    if isinstance(node, ast.Tuple):
        return "tuple"
    if isinstance(node, (ast.Set, ast.SetComp)):
        return "set"
    if isinstance(node, (ast.Dict, ast.DictComp)):
        return "dict"
    if isinstance(node, ast.BinOp):
        lk, rk = kind_of_expr(node.left), kind_of_expr(node.right)
        if isinstance(node.op, ast.Mod) and lk == "str":
            return "str"
        if isinstance(node.op, ast.Add):
            return lk or rk
        if isinstance(node.op, ast.Mult) and "str" in (lk, rk):
            return "str"
        if lk == rk == "number":
            return "number"
        return None
    if isinstance(node, ast.Call):
        f = node.func
        if isinstance(f, ast.Name):
            if f.id in _STR_CALLS:
                return "str"
            if f.id in ("list", "sorted"):
                return "list"
            if f.id == "tuple":
                return "tuple"
            if f.id in ("set", "frozenset"):
                return "set"
            if f.id in ("dict", "defaultdict", "Counter", "OrderedDict"):
                return "dict"
            if f.id in ("int", "float", "len", "sum", "abs", "round", "min", "max") and f.id not in ("min", "max"):
                return "number"
            if f.id == "deque":
                return "deque"
        if isinstance(f, ast.Attribute):
            if f.attr in _STR_METHODS:
                return "str"
            if f.attr in ("split", "splitlines", "readlines", "keys_list", "fetchall", "findall"):
                return "list"
            if f.attr in ("defaultdict", "Counter", "OrderedDict"):
                return "dict"
            if f.attr == "deque":
                return "deque"
    return None


def _ann_kind(ann: ast.AST | None) -> str | None:
    if ann is None:
        return None
    s = _unparse(ann).lower()
    for key, k in (("str", "str"), ("list", "list"), ("sequence", "list"), ("tuple", "tuple"), ("frozenset", "set"),
                   ("set", "set"), ("dict", "dict"), ("mapping", "dict"), ("int", "number"), ("float", "number")):
        if s.startswith(key) or s.startswith("typing." + key):
            return k
    return None


class ScopeTypes:
    """Name → coarse kind for one function (falls back to module-level assignments)."""

    def __init__(self, tree: ast.AST) -> None:
        self.module: dict[str, set[str]] = {}
        self._funcs: dict[ast.AST, dict[str, set[str]]] = {}
        if isinstance(tree, ast.Module):
            self.module = self._collect(tree.body, top=True)

    @staticmethod
    def _add(d: dict[str, set[str]], name: str, kind: str | None) -> None:
        d.setdefault(name, set()).add(kind or "?")

    def _collect(self, body: list[ast.stmt], top: bool = False, func: ast.AST | None = None) -> dict[str, set[str]]:
        d: dict[str, set[str]] = {}
        if func is not None and isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for a in func.args.args + func.args.kwonlyargs + func.args.posonlyargs:
                self._add(d, a.arg, _ann_kind(a.annotation))
        stack: list[ast.AST] = list(body)
        while stack:
            n = stack.pop()
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(n, ast.Assign):
                k = kind_of_expr(n.value)
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        self._add(d, t.id, k)
            elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                self._add(d, n.target.id, _ann_kind(n.annotation) or kind_of_expr(n.value))
            elif isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension)):
                for t in ast.walk(n.target):
                    if isinstance(t, ast.Name):
                        self._add(d, t.id, None)
            elif isinstance(n, (ast.With, ast.AsyncWith)):
                for item in n.items:
                    if item.optional_vars is not None:
                        for t in ast.walk(item.optional_vars):
                            if isinstance(t, ast.Name):
                                self._add(d, t.id, None)
            stack.extend(ast.iter_child_nodes(n))
        return d

    def kinds(self, name: str, func: ast.AST | None) -> set[str]:
        """Possible kinds of ``name`` inside ``func`` (or module scope)."""
        if func is not None:
            if func not in self._funcs:
                self._funcs[func] = self._collect(getattr(func, "body", []), func=func)
            local = self._funcs[func]
            if name in local:
                return local[name]
        return self.module.get(name, set())

    def kind(self, name: str, func: ast.AST | None) -> str | None:
        """Single kind if unambiguous, else ``None``."""
        ks = self.kinds(name, func) - {"?"}
        allk = self.kinds(name, func)
        if len(ks) == 1 and "?" not in allk:
            return next(iter(ks))
        if len(ks) == 1:
            return next(iter(ks))
        return None


def walk_with_func(tree: ast.AST) -> Iterator[tuple[ast.AST, ast.AST | None]]:
    """Yield ``(node, enclosing_function_or_None)`` for every node."""
    stack: list[tuple[ast.AST, ast.AST | None]] = [(tree, None)]
    while stack:
        node, fn = stack.pop()
        yield node, fn
        nf = node if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else fn
        for child in ast.iter_child_nodes(node):
            stack.append((child, nf))


def dotted(node: ast.AST) -> str:
    """``a.b.c`` for Name/Attribute chains (calls collapsed to ``()``), else ``""``."""
    parts: list[str] = []
    while True:
        if isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        elif isinstance(node, ast.Name):
            parts.append(node.id)
            break
        elif isinstance(node, ast.Call):
            parts.append("()")
            node = node.func
        else:
            parts.append("?")
            break
    return ".".join(reversed(parts)).replace(".()", "()")


__all__ = ["PyIndex", "build_py_index", "ScopeTypes", "kind_of_expr", "walk_with_func", "dotted", "Literal"]
