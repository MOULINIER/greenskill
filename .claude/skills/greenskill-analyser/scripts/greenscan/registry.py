"""Detector registry and the per-file context handed to detectors.

Adding a rule = one function::

    @detector("GS999", ("python", "javascript"))
    def my_rule(ctx: FileContext) -> None:
        for m in re.finditer(r"\\bslowThing\\(", ctx.masked):
            if ctx.in_loop(m.start()):
                ctx.report("GS999", m.start(), conf="high")

or one table entry with :func:`call_rule` (regex on masked code + a location constraint).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

from .lexer import CodeIndex, Literal, Region
from .model import Finding
from . import texts

Detector = Callable[["FileContext"], None]


@dataclass
class _Entry:
    rules: tuple[str, ...]
    langs: frozenset[str]
    func: Detector
    segments: frozenset[str]


_DETECTORS: list[_Entry] = []
_PROJECT: list[tuple[tuple[str, ...], frozenset[str], Callable[..., None]]] = []
_MATRIX: dict[str, set[str]] = {}


def _register_matrix(rules: Iterable[str], langs: Iterable[str]) -> None:
    for r in rules:
        _MATRIX.setdefault(r, set()).update(langs)


def detector(rules: str | tuple[str, ...], langs: Iterable[str], segments: Iterable[str] = ("code",)
             ) -> Callable[[Detector], Detector]:
    """Register a per-file detector for ``langs``.

    ``segments`` selects which views of a file the detector receives: ``code`` (normal source or embedded
    ``<script>``/``<style>`` block), ``html`` (markup of html/vue/svelte/php/template files), ``template``
    (server templates), ``asset`` (binary assets, size only), ``config``.
    """
    rules_t = (rules,) if isinstance(rules, str) else tuple(rules)
    langs_f = frozenset(langs)

    def deco(fn: Detector) -> Detector:
        _DETECTORS.append(_Entry(rules_t, langs_f, fn, frozenset(segments)))
        _register_matrix(rules_t, langs_f)
        return fn
    return deco


def project_detector(rules: str | tuple[str, ...], langs: Iterable[str]) -> Callable[[Callable[..., None]], Any]:
    """Register a whole-project detector ``fn(project: ProjectData) -> list[Finding-like reports]``."""
    rules_t = (rules,) if isinstance(rules, str) else tuple(rules)
    langs_f = frozenset(langs)

    def deco(fn: Callable[..., None]) -> Callable[..., None]:
        _PROJECT.append((rules_t, langs_f, fn))
        _register_matrix(rules_t, langs_f)
        return fn
    return deco


def detectors_for(lang: str, segment: str, wanted: Callable[[str], bool] | None = None) -> list[Detector]:
    out = []
    for e in _DETECTORS:
        if lang in e.langs and segment in e.segments and (wanted is None or any(wanted(r) for r in e.rules)):
            out.append(e.func)
    return out


def project_detectors(wanted: Callable[[str], bool] | None = None) -> list[Callable[..., None]]:
    return [fn for rules, _, fn in _PROJECT if wanted is None or any(wanted(r) for r in rules)]


def rule_matrix() -> dict[str, list[str]]:
    """``{rule: [languages implemented]}`` - the evaluation only measures recall on these pairs."""
    from . import rules as _  # noqa: F401  (import registers everything)
    return {r: sorted(_MATRIX[r]) for r in sorted(_MATRIX)}


# ---------------------------------------------------------------------------------------------------------
# File context
# ---------------------------------------------------------------------------------------------------------
@dataclass
class FileContext:
    """Everything a detector needs about one file view (segment)."""

    rel: str
    lang: str
    segment: str
    text: str
    masked: str
    index: CodeIndex
    kind: str = "code"
    size: int = 0
    tree: Any = None
    project: Any = None
    findings: list[Finding] = field(default_factory=list)
    cache: dict[str, Any] = field(default_factory=dict)

    # -- location helpers ------------------------------------------------------------------------------
    def line_of(self, off: int) -> int:
        return self.index.line_of(off)

    def loops(self, off: int) -> list[Region]:
        """Enclosing non-trivial loops (small literal iterables, even through a variable, are ignored)."""
        return [r for r in self.index.loops(off) if not self._small_var_loop(r)]

    def in_loop(self, off: int) -> bool:
        return bool(self.loops(off))

    def _small_var_loop(self, r: Region) -> bool:
        if self.lang == "python" and self.tree is not None:
            return False  # The AST already tracks simple bindings and collection mutations.
        key = ("smallvar", r.start)
        if key not in self.cache:
            it = r.iterable.strip()
            m = re.match(r"^\$?([A-Za-z_][\w]*)(?:\.(?:keys|values|items|entries)\(\))?$", it)
            self.cache[key] = bool(m) and self.small_literal(m.group(1), r.head_start)
        return self.cache[key]

    def small_literal(self, name: str, before: int) -> bool:
        """``name`` is initialised from a small literal collection (≤ 8 elements)."""
        nm = re.escape(name.lstrip("$"))
        m = None
        for m2 in re.finditer(r"(?<![\w.])\$?" + nm + r"\s*(?::\s*[^=;\n]+)?\s*=\s*(?:new\s*[\w.]*\s*(?:<[^>]*>)?\s*\[\s*\]\s*(?=\{)|"
                              r"new\s+[\w.]+\s*(?:<[^>]*>)?\s*(?:\(\s*\))?\s*(?=\{)|"
                              r"(?:List\.of|Set\.of|Arrays\.asList|array|frozenset|tuple|set|ImmutableList\.of)\s*(?=\()|"
                              r"vec!\s*(?=\[)|\[\]\w+\s*(?=\{)|(?=[\[{(]))([\[({])",
                              self.masked[:before]):
            m = m2
        if m is None:
            return False
        open_i = m.end() - 1
        close = {"[": "]", "(": ")", "{": "}"}[self.masked[open_i]]
        depth = 0
        j = open_i
        while j < min(len(self.masked), open_i + 600):
            c = self.masked[j]
            if c in "[({":
                depth += 1
            elif c in "])}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        inner = self.masked[open_i + 1:j]
        if c != close or "..." in inner or " for " in inner or re.search(r"\bfrom\b|=>|range", inner):
            return False
        items = [x for x in inner.split(",") if x.strip()]
        return 0 < len(items) <= 8

    def in_handler(self, off: int) -> bool:
        return self.index.in_handler(off)

    def literal_at(self, off: int) -> Literal | None:
        return self.index.literal_at(off)

    def call_args(self, open_paren: int, masked: bool = True) -> str:
        """Text between ``(`` at ``open_paren`` and its matching ``)`` (bounded scan)."""
        src = self.masked
        depth = 0
        n = len(src)
        j = open_paren
        lim = min(n, open_paren + 4000)
        while j < lim:
            c = src[j]
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
                if depth == 0:
                    return (src if masked else self.text)[open_paren + 1:j]
            j += 1
        return (src if masked else self.text)[open_paren + 1:lim]

    def statement(self, off: int) -> str:
        """Masked text of the statement around ``off`` (from previous ``;{}`` to next ``;``/newline)."""
        s = max(self.masked.rfind(";", 0, off), self.masked.rfind("{", 0, off), self.masked.rfind("}", 0, off),
                self.masked.rfind("\n", 0, off)) + 1
        e1 = self.masked.find(";", off)
        e2 = self.masked.find("\n", off)
        e = min(x for x in (e1, e2, len(self.masked)) if x >= 0)
        return self.masked[s:e]

    # -- reporting -------------------------------------------------------------------------------------
    def report(self, rule: str, off: int | None = None, *, line: int | None = None, conf: str = "high",
               message: str | None = None, fix: str | None = None, detection: str | None = None,
               end_line: int | None = None, column: int | None = None, ctx_off: int | None = None,
               **fmt: Any) -> Finding:
        """Create a finding. ``off`` (offset in the text) or ``line`` locates it."""
        idx = self.index
        if off is None:
            line = line or 1
            off = idx.offset_of_line(line)
            col = column or 1
        else:
            line = idx.line_of(off)
            col = column or idx.col_of(off)
        coff = off if ctx_off is None else ctx_off
        context: dict[str, Any] = {}
        loops = idx.loops(coff)
        fn = idx.named_function(coff) or idx.function(coff)
        if fn is not None and fn.name:
            context["function"] = fn.name
        if loops:
            context["loop_line"] = idx.line_of(loops[0].head_start)
            context["loop_depth"] = len(loops)
        if idx.in_handler(coff):
            context["in_handler"] = True
        msg = message if message is not None else texts.message(rule, self.lang)
        fx = fix if fix is not None else texts.fix(rule, self.lang)
        fmt.setdefault("op", "")
        try:
            msg = msg.format(**fmt).replace(" ()", "").replace("( ", "(").rstrip(" :")
            fx = fx.format(**fmt) if "{" in fx else fx
        except (KeyError, IndexError, ValueError):
            pass
        f = Finding(rule=rule, file=self.rel, line=line, column=col, end_line=end_line, language=self.lang,
                    message=msg, fix=fx, confidence=conf, detection=detection or "", context=context)
        self.findings.append(f)
        return f


# ---------------------------------------------------------------------------------------------------------
# Table-driven "call X in context Y" rules
# ---------------------------------------------------------------------------------------------------------
Guard = Callable[[FileContext, "re.Match[str]"], "str | bool | None"]


@dataclass
class CallRule:
    rule: str
    langs: frozenset[str]
    regex: re.Pattern[str]
    where: str = "loop"          # loop | any | handler | async | func | handler_or_loop
    conf: str = "high"
    message: str | None = None
    fix: str | None = None
    guard: Guard | None = None
    needles: tuple[str, ...] = ()
    detection: str | None = None


_CALL_RULES: list[CallRule] = []


def call_rule(rule: str, langs: Iterable[str], pattern: str, where: str = "loop", conf: str = "high",
              message: str | None = None, fix: str | None = None, guard: Guard | None = None,
              needles: Iterable[str] = (), flags: int = 0, detection: str | None = None) -> None:
    """Declare a regex rule applied to masked code. ``guard(ctx, m)`` may veto (falsy) or override the
    confidence by returning ``"high"|"medium"|"low"``."""
    cr = CallRule(rule, frozenset(langs), re.compile(pattern, flags), where, conf, message, fix, guard,
                  tuple(needles), detection)
    _CALL_RULES.append(cr)
    _register_matrix((rule,), cr.langs)


def run_call_rules(ctx: FileContext, wanted: Callable[[str], bool] | None = None) -> None:
    """Apply every table rule for ``ctx.lang``."""
    masked = ctx.masked
    for cr in _CALL_RULES:
        if ctx.lang not in cr.langs or (wanted is not None and not wanted(cr.rule)):
            continue
        if cr.needles and not any(n in masked for n in cr.needles):
            continue
        for m in cr.regex.finditer(masked):
            off = m.start()
            w = cr.where
            if w == "loop" and not ctx.in_loop(off):
                continue
            if w == "handler" and not ctx.in_handler(off):
                continue
            if w == "async" and not (ctx.index.in_async(off) or ctx.in_handler(off)):
                continue
            if w == "handler_or_loop" and not (ctx.in_loop(off) or ctx.in_handler(off)):
                continue
            if w == "func" and ctx.index.named_function(off) is None:
                continue
            conf = cr.conf
            if cr.guard is not None:
                g = cr.guard(ctx, m)
                if not g:
                    continue
                if isinstance(g, str):
                    conf = g
            ctx.report(cr.rule, off, conf=conf, message=cr.message, fix=cr.fix, detection=cr.detection)
