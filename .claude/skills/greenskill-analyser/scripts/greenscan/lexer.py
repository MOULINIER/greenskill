"""Lexer and block tree for brace languages (JS/TS, Java, C#, Go, C, C++, Rust, PHP) + SQL/CSS masking.

Two products:

1. :func:`mask` - the source with comments blanked and string/template/regex literal *contents* blanked
   (delimiters kept, newlines kept → offsets/lines unchanged). Literal contents stay available in a side
   table (:class:`Literal`) for SQL-in-string detection, event names, URLs…
2. :class:`CodeIndex` - a tree of :class:`Region` (brace blocks + selected call-argument parentheses)
   classified as loop / iteration callback / function / lambda / handler / timer / effect / listener…,
   with a query API: *is this offset in a loop? which one? depth? enclosing function? handler? async?*

Everything is regex driven and linear in the file size (no per-line quadratic work).
"""
from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field

C_FAMILY = ("c", "cpp")
BRACE_LANGS = frozenset({"javascript", "typescript", "java", "csharp", "go", "rust", "php", *C_FAMILY})
_BLANK = re.compile(r"[^\n]")


def _blank(s: str) -> str:
    return _BLANK.sub(" ", s)


@dataclass
class Literal:
    """A string-like literal. ``start``/``end`` include delimiters; ``value`` is the raw content."""

    start: int
    end: int
    value: str
    kind: str = "str"          # str | template | regex | char | heredoc | raw


# ---------------------------------------------------------------------------------------------------------
# Masking
# ---------------------------------------------------------------------------------------------------------
_REGEX_PREV_CHARS = set("(,=:[!&|?{};+-*%<>~^")
_REGEX_PREV_WORDS = {"return", "typeof", "case", "do", "else", "in", "of", "new", "delete", "void", "throw",
                     "yield", "await", "instanceof"}
_JS_REGEX_BODY = re.compile(r"(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/[a-zA-Z]*")
_RUST_CHAR = re.compile(r"'(?:\\(?:x[0-9a-fA-F]{2}|u\{[0-9a-fA-F]{1,6}\}|.)|[^\\'\n])'")
_C_CHAR = re.compile(r"'(?:\\.|[^\\'\n]){1,8}'")
_CPP_RAW = r'\b(?:u8|u|U|L)?R"([^()\\\s]{0,16})\('
_CPP_NUMBER = r"\b\d(?:[\w.]|(?<=[eEpP])[+-]|'(?=\w))*"
_C_START = r'^[ \t]*#|//|/\*|["\x27]'
_COMMENT_EDGE = re.compile(r"/\*|\*/")
_HEREDOC = re.compile(r"<<<[ \t]*(['\"]?)([A-Za-z_]\w*)\1[ \t]*\n")

_START_RE = {
    "javascript": re.compile(r"//|/\*|[\"'`/]"),
    "java": re.compile(r"//|/\*|\"|'"),
    "csharp": re.compile(r"//|/\*|\"|'"),
    "go": re.compile(r"//|/\*|[\"'`]"),
    "rust": re.compile(r"""//|/\*|\b(?:br|r)\#*"|\bb["']|["']"""),
    "c": re.compile(_C_START, re.M),
    "cpp": re.compile(_CPP_RAW + "|" + _CPP_NUMBER + "|" + _C_START, re.M),
    "php": re.compile(r"//|/\*|#(?!\[)|[\"']|<<<"),
    "sql": re.compile(r"--|/\*|'"),
    "css": re.compile(r"/\*|[\"']"),
    "python": re.compile(r"#|[\"']"),
    "dockerfile": re.compile(r"(?m)^[ \t]*#"),
}
_START_RE["typescript"] = _START_RE["javascript"]


class _Masker:
    def __init__(self, text: str, lang: str) -> None:
        self.t = text
        self.lang = lang
        self.out: list[str] = []
        self.lits: list[Literal] = []
        self.start_re = _START_RE.get(lang, _START_RE["javascript"])

    # -- helpers ---------------------------------------------------------------------------------------
    def _emit_lit(self, s: int, e: int, open_len: int, close_len: int, kind: str,
                  quotes_only: bool = False) -> None:
        t = self.t
        e = min(e, len(t))
        cs, ce = s + open_len, max(s + open_len, e - close_len)
        self.out.append(re.sub(r'[^"\n]', ' ', t[s:cs]) if quotes_only else t[s:cs])
        self.out.append(_blank(t[cs:ce]))
        self.out.append(re.sub(r'[^"\n]', ' ', t[ce:e]) if quotes_only else t[ce:e])
        self.lits.append(Literal(s, e, t[cs:ce], kind))

    def _logical_line_end(self, start: int, end: int) -> int:
        line_end = self.t.find("\n", start, end)
        while line_end >= 0 and (self.t[line_end - 1:line_end] == "\\" or
                                 self.t[line_end - 2:line_end] == "\\\r"):
            start = line_end + 1
            line_end = self.t.find("\n", start, end)
        return end if line_end < 0 else line_end

    def _rust_comment_end(self, start: int, end: int) -> int:
        depth = 1
        for token in _COMMENT_EDGE.finditer(self.t, start + 2, end):
            depth += 1 if token.group() == "/*" else -1
            if not depth:
                return token.end()
        return end

    def _quoted_end(self, i: int, q: str, escapes: bool = True, multiline: bool = False,
                    doubled: bool = False) -> int:
        """Index just after the closing quote of a literal opened at ``i``."""
        t = self.t
        n = len(t)
        j = i + 1
        while j < n:
            c = t[j]
            if escapes and c == "\\":
                j += 2
                continue
            if c == q:
                if doubled and j + 1 < n and t[j + 1] == q:
                    j += 2
                    continue
                return j + 1
            if c == "\n" and not multiline:
                return j  # unterminated: stop at EOL
            j += 1
        return n

    def _prev_significant(self, i: int) -> tuple[str, str]:
        t = self.t
        j = i - 1
        while j >= 0 and t[j] in " \t\r\n":
            j -= 1
        if j < 0:
            return "", ""
        c = t[j]
        if c.isalnum() or c in "_$":
            k = j
            while k >= 0 and (t[k].isalnum() or t[k] in "_$"):
                k -= 1
            return c, t[k + 1:j + 1]
        return c, ""

    # -- main loop ---------------------------------------------------------------------------------------
    def run(self, pos: int = 0, end: int | None = None, stop_brace: bool = False) -> int:
        """Mask ``t[pos:end]``. With ``stop_brace`` stop at the unbalanced ``}`` (template interpolation)."""
        t = self.t
        n = len(t) if end is None else end
        lang = self.lang
        out = self.out
        pat = self.start_re if not stop_brace else re.compile(self.start_re.pattern + r"|[{}]")
        depth = 0
        while pos < n:
            m = pat.search(t, pos, n)
            if not m:
                out.append(t[pos:n])
                return n
            s = m.start()
            out.append(t[pos:s])
            tok = m.group(0)
            if lang in C_FAMILY and (tok.endswith("#") or tok == "//"):
                pos = self._logical_line_end(s, n)
                out.append(_blank(t[s:pos]))
                continue
            if lang == "cpp" and m.group(1) is not None:
                close = ")" + m.group(1) + '"'
                e = t.find(close, m.end(), n)
                pos = n if e < 0 else e + len(close)
                self._emit_lit(s, pos, len(tok), 0 if e < 0 else len(close), "raw", quotes_only=True)
                continue
            if lang == "cpp" and tok[0].isdigit():
                out.append(tok)
                pos = m.end()
                continue
            if stop_brace and tok in "{}":
                if tok == "{":
                    depth += 1
                elif depth == 0:
                    return s  # caller emits the closing brace
                else:
                    depth -= 1
                out.append(tok)
                pos = s + 1
                continue
            if tok in ("//", "--") or (tok == "#" and lang in ("php", "python")) or lang == "dockerfile":
                e = t.find("\n", s)
                e = n if e < 0 else e
                out.append(_blank(t[s:e]))
                pos = e
                continue
            if tok == "/*":
                if lang == "rust":
                    e = self._rust_comment_end(s, n)
                else:
                    e = t.find("*/", s + 2)
                    e = n if e < 0 else e + 2
                out.append(_blank(t[s:e]))
                pos = e
                continue
            if lang == "python":
                pos = self._python_string(s)
                continue
            if tok == "/":  # JS regex literal or division
                pc, pw = self._prev_significant(s)
                if pc == "" or pc in _REGEX_PREV_CHARS or (pw and pw in _REGEX_PREV_WORDS):
                    rm = _JS_REGEX_BODY.match(t, s + 1)
                    if rm:
                        e = rm.end()
                        close = len(rm.group(0)) - rm.group(0).rfind("/")
                        self._emit_lit(s, e, 1, close, "regex")
                        pos = e
                        continue
                out.append("/")
                pos = s + 1
                continue
            if tok == "`":
                if lang == "go":
                    e = t.find("`", s + 1)
                    e = n if e < 0 else e + 1
                    self._emit_lit(s, e, 1, 1, "raw")
                    pos = e
                else:
                    pos = self._template(s)
                continue
            if tok == "<<<":
                hm = _HEREDOC.match(t, s)
                if not hm:
                    out.append(tok)
                    pos = s + 3
                    continue
                ident = hm.group(2)
                em = re.compile(r"(?m)^[ \t]*" + re.escape(ident) + r"\b").search(t, hm.end())
                e = em.end() if em else n
                self._emit_lit(s, e, hm.end() - s, (em.end() - em.start()) if em else 0, "heredoc")
                pos = e
                continue
            if tok in ("'", "b'"):
                if lang in ("java", "csharp", "go", *C_FAMILY):
                    cm = _C_CHAR.match(t, s)
                    if cm:
                        self._emit_lit(s, cm.end(), 1, 1, "char")
                        pos = cm.end()
                    else:
                        out.append("'")
                        pos = s + 1
                    continue
                if lang == "rust":
                    cm = _RUST_CHAR.match(t, m.end() - 1)
                    if cm:
                        self._emit_lit(s, cm.end(), len(tok), 1, "char")
                        pos = cm.end()
                    else:  # lifetime / label
                        out.append(tok)
                        pos = m.end()
                    continue
                if lang == "sql":
                    e = self._quoted_end(s, "'", escapes=False, multiline=True, doubled=True)
                else:
                    e = self._quoted_end(s, "'", multiline=(lang == "php"))
                self._emit_lit(s, e, 1, 1, "str")
                pos = e
                continue
            # double-quoted family (and rust raw strings)
            if lang == "rust" and tok.startswith(("r", "br")):
                hashes = tok.count("#")
                close = '"' + "#" * hashes
                e = t.find(close, m.end(), n)
                pos = n if e < 0 else e + len(close)
                self._emit_lit(s, pos, len(tok), 0 if e < 0 else len(close), "raw")
                continue
            if lang in ("java", "csharp") and t.startswith('"""', s):
                q = 3
                while t.startswith('"', s + q):
                    q += 1
                e = t.find('"' * q, s + q)
                e = n if e < 0 else e + q
                self._emit_lit(s, e, q, q, "raw")
                pos = e
                continue
            if lang == "csharp":
                k = s - 1
                prefix = ""
                while k >= 0 and t[k] in "@$" and len(prefix) < 3:
                    prefix = t[k] + prefix
                    k -= 1
                if "@" in prefix:
                    e = self._quoted_end(s, '"', escapes=False, multiline=True, doubled=True)
                    self._emit_lit(s, e, 1, 1, "str")
                    pos = e
                    continue
            e = self._quoted_end(m.end() - 1, '"', multiline=lang in ("php", "rust"))
            self._emit_lit(s, e, len(tok), int(e > m.end() and t[e - 1:e] == '"'), "str")
            pos = e
        return n

    def _template(self, s: int) -> int:
        """JS template literal: content blanked, ``${…}`` interpolations masked as code."""
        t = self.t
        n = len(t)
        out = self.out
        j = s + 1
        seg_start = j
        value_parts: list[str] = []
        out.append("`")
        while j < n:
            c = t[j]
            if c == "\\":
                j += 2
                continue
            if c == "`":
                out.append(_blank(t[seg_start:j]))
                value_parts.append(t[seg_start:j])
                out.append("`")
                self.lits.append(Literal(s, j + 1, "".join(value_parts), "template"))
                return j + 1
            if c == "$" and j + 1 < n and t[j + 1] == "{":
                out.append(_blank(t[seg_start:j]))
                value_parts.append(t[seg_start:j] + "${…}")
                out.append("${")
                k = self.run(j + 2, None, stop_brace=True)
                if k < n:
                    out.append("}")
                j = k + 1
                seg_start = j
                continue
            j += 1
        out.append(_blank(t[seg_start:n]))
        self.lits.append(Literal(s, n, "".join(value_parts) + t[seg_start:n], "template"))
        return n

    def _python_string(self, s: int) -> int:
        t = self.t
        n = len(t)
        # string prefix (r, b, f, u, rb, fr…) is already emitted as code: inspect it
        k = s - 1
        while k >= 0 and t[k] in "rRbBfFuU" and s - k <= 2:
            k -= 1
        prefix = t[k + 1:s].lower()
        raw = "r" in prefix
        q = t[s]
        triple = t.startswith(q * 3, s)
        if triple:
            j = s + 3
            while j < n:
                if t[j] == "\\" and not raw:
                    j += 2
                    continue
                if t.startswith(q * 3, j):
                    e = j + 3
                    self._emit_lit(s, e, 3, 3, "str")
                    return e
                j += 1
            self._emit_lit(s, n, 3, 0, "str")
            return n
        e = self._quoted_end(s, q, escapes=True)
        self._emit_lit(s, e, 1, 1, "str")
        return e


def mask(text: str, lang: str) -> tuple[str, list[Literal]]:
    """Return ``(masked_text, literals)``. ``len(masked_text) == len(text)`` is guaranteed."""
    m = _Masker(text, lang)
    m.run(0)
    masked = "".join(m.out)
    if len(masked) != len(text):  # defensive: never break offsets
        masked = masked[:len(text)].ljust(len(text))
    m.lits.sort(key=lambda lit: lit.start)
    return masked, m.lits


# ---------------------------------------------------------------------------------------------------------
# Regions
# ---------------------------------------------------------------------------------------------------------
@dataclass(eq=False)
class Region:
    """A block of code: brace block, call-argument parentheses or (Python) AST node span."""

    start: int
    end: int
    kind: str                      # file|loop|iter|func|lambda|class|block|handler|timer|effect|listener|sensor
    head: str = ""
    head_start: int = 0
    name: str = ""
    is_async: bool = False
    handler: bool = False
    infinite: bool = False
    small: bool = False
    loop_vars: tuple[str, ...] = ()
    iterable: str = ""
    extra: dict = field(default_factory=dict)
    skip: tuple[int, int] | None = None     # sub-span not considered "inside" (Python comprehension iter)
    parent: "Region | None" = None
    children: list["Region"] = field(default_factory=list)
    _starts: list[int] = field(default_factory=list)

    @property
    def is_loop(self) -> bool:
        return self.kind in ("loop", "iter")

    @property
    def is_function(self) -> bool:
        return self.kind in ("func", "lambda") or bool(self.extra.get("callback"))

    def contains(self, off: int) -> bool:
        if not (self.start <= off <= self.end):
            return False
        return not (self.skip and self.skip[0] <= off < self.skip[1])


class CodeIndex:
    """Region tree + line table with the query API used by detectors."""

    def __init__(self, text: str, masked: str, literals: list[Literal], regions: list[Region]) -> None:
        self.text = text
        self.masked = masked
        self.literals = literals
        self._lit_starts = [lit.start for lit in literals]
        self.line_starts = [0] + [m.end() for m in re.finditer(r"\n", text)]
        self.root = Region(0, len(text), "file")
        self.regions = regions
        self._build_tree(regions)

    # -- construction -----------------------------------------------------------------------------------
    def _build_tree(self, regions: list[Region]) -> None:
        regions.sort(key=lambda r: (r.start, -r.end))
        stack = [self.root]
        for r in regions:
            while len(stack) > 1 and not (stack[-1].start <= r.start and r.end <= stack[-1].end):
                stack.pop()
            parent = stack[-1]
            r.parent = parent
            parent.children.append(r)
            stack.append(r)

        def finalize(node: Region) -> None:
            node._starts = [c.start for c in node.children]
        todo = [self.root]
        while todo:
            node = todo.pop()
            finalize(node)
            todo.extend(node.children)

    # -- positions --------------------------------------------------------------------------------------
    def line_of(self, off: int) -> int:
        """1-based line of offset ``off``."""
        return bisect.bisect_right(self.line_starts, off)

    def col_of(self, off: int) -> int:
        return off - self.line_starts[self.line_of(off) - 1] + 1

    def offset_of_line(self, line: int) -> int:
        line = max(1, min(line, len(self.line_starts)))
        return self.line_starts[line - 1]

    def line_text(self, line: int, masked: bool = False) -> str:
        src = self.masked if masked else self.text
        s = self.offset_of_line(line)
        e = src.find("\n", s)
        return src[s:] if e < 0 else src[s:e]

    # -- literals ---------------------------------------------------------------------------------------
    def literal_at(self, off: int) -> Literal | None:
        """Literal whose span contains ``off`` (or starts exactly at it)."""
        i = bisect.bisect_right(self._lit_starts, off) - 1
        if i >= 0 and self.literals[i].start <= off < self.literals[i].end:
            return self.literals[i]
        return None

    def literals_in(self, start: int, end: int) -> list[Literal]:
        i = bisect.bisect_left(self._lit_starts, start)
        out = []
        while i < len(self.literals) and self.literals[i].start < end:
            out.append(self.literals[i])
            i += 1
        return out

    def first_literal_after(self, off: int, limit: int = 200) -> Literal | None:
        i = bisect.bisect_left(self._lit_starts, off)
        if i < len(self.literals) and self.literals[i].start - off <= limit:
            return self.literals[i]
        return None

    # -- regions ----------------------------------------------------------------------------------------
    def chain(self, off: int) -> list[Region]:
        """Regions containing ``off``, innermost first (root excluded)."""
        node = self.root
        path: list[Region] = []
        while True:
            i = bisect.bisect_right(node._starts, off) - 1
            nxt = None
            # siblings never overlap, but a skipped span may hide the containing child → scan back a little
            while i >= 0:
                c = node.children[i]
                if c.start <= off <= c.end:
                    if c.contains(off):
                        nxt = c
                    break
                i -= 1
                if i >= 0 and node.children[i].end < off:
                    break
            if nxt is None:
                break
            path.append(nxt)
            node = nxt
        path.reverse()
        return path

    def loops(self, off: int, include_small: bool = False) -> list[Region]:
        """Loop / iteration-callback regions enclosing ``off`` (innermost first), up to the enclosing
        *named* function (loops do not leak into functions merely declared inside them)."""
        out: list[Region] = []
        for r in self.chain(off):
            if r.kind in ("func", "class") or r.extra.get("deferred"):
                break
            if r.is_loop and (include_small or not r.small):
                out.append(r)
        return out

    def loop_depth(self, off: int) -> int:
        return len(self.loops(off))

    def function(self, off: int) -> Region | None:
        """Nearest enclosing function-like region (named function or lambda)."""
        for r in self.chain(off):
            if r.is_function:
                return r
        return None

    def named_function(self, off: int) -> Region | None:
        for r in self.chain(off):
            if r.kind == "func":
                return r
        return None

    def in_kind(self, off: int, kinds: tuple[str, ...] | set[str] | frozenset[str]) -> Region | None:
        for r in self.chain(off):
            if r.kind in kinds:
                return r
        return None

    def in_handler(self, off: int) -> bool:
        return any(r.kind == "handler" or r.handler for r in self.chain(off))

    def in_async(self, off: int) -> bool:
        fn = self.function(off)
        return bool(fn and fn.is_async)

    def iter_regions(self, kinds: set[str] | frozenset[str] | tuple[str, ...] | None = None):
        """All regions (pre-order), optionally filtered by kind."""
        todo = list(reversed(self.root.children))
        while todo:
            r = todo.pop()
            if kinds is None or r.kind in kinds:
                yield r
            todo.extend(reversed(r.children))

    def body(self, r: Region, masked: bool = True) -> str:
        src = self.masked if masked else self.text
        return src[r.start:r.end + 1]


# ---------------------------------------------------------------------------------------------------------
# Brace-language region builder
# ---------------------------------------------------------------------------------------------------------
_WS = re.compile(r"\s+")
_LOOP_HEAD = re.compile(r"^(?:'?[A-Za-z_]\w*\s*:\s*)?(for|foreach|while|do|loop)\b(?!\s*[:=(]\s*\))")
_CONTROL_HEAD = re.compile(r"^(?:\}\s*)?(?:(?:if|else|switch|try|catch|finally|using|lock|fixed|unsafe|checked|"
                           r"unchecked|synchronized|match|select|defer|case|when)\b|"
                           r"(?:static|get|set|init|add|remove|default|private get|private set|public get)$)")
_CLASS_HEAD = re.compile(r"\b(class|interface|struct|enum|trait|impl|namespace|record|object|module|union)\b")
_FUNC_NAME_JS = re.compile(r"\bfunction\b\s*\*?\s*([\w$]*)")
_ASSIGN_NAME = re.compile(r"(?:\b(?:const|let|var|val)\s+)?([\w$.]+)\s*(?::\s*[\w$<>\[\]|, ]+)?\s*[:=]\s*(?:async\s+)?"
                          r"(?:function\b|\(|[\w$]+\s*=>)")
_METHOD_NAME = re.compile(r"([\w$]+)\s*(?:<[^()]*>)?\s*\((?:[^()]|\([^()]*\))*\)\s*(?:[:\-]>?\s*[^{(=]*)?"
                          r"(?:throws\s+[\w.,\s]+)?(?:where\s+.*)?$")
_GO_FUNC = re.compile(r"^func\b\s*(?:\([^)]*\)\s*)?([\w]*)")
_RUST_FN = re.compile(r"\bfn\s+(\w+)")
_RUST_CLOSURE = re.compile(r"(?:^|[=,(])\s*(?:async\s+)?(?:move\s+)?\|([^|]*)\|\s*(?:->\s*.+)?$")
_NOT_FUNC_NAMES = frozenset({"if", "for", "while", "switch", "catch", "using", "lock", "fixed", "foreach", "return",
                             "synchronized", "new", "nameof", "typeof", "sizeof", "when", "else", "do", "try",
                             "function", "match", "loop", "await", "yield", "throw", "in", "of", "elseif"})
_LAMBDA_HEAD = re.compile(r"(=>|->)\s*$|^\s*(?:async\s+)?(?:move\s+)?\|[^|]*\|\s*(?:->\s*[\w<>&:]+\s*)?$|"
                          r"^(?:async\s+)?function\s*\*?\s*\(|^func\s*\(|^(?:static\s+)?(?:fn|function)\s*\(")
_HANDLER_HEAD = re.compile(
    r"@(?:Get|Post|Put|Delete|Patch|Request)Mapping\b|@(?:GET|POST|PUT|DELETE|PATCH|Path)\b|"
    r"\[\s*(?:Http(?:Get|Post|Put|Delete|Patch)|Route)\b|#\[\s*(?:get|post|put|delete|patch|route)\s*\(|"
    r"http\.ResponseWriter|\bHttpExchange\b|\bHttpContext\b|\b(?:I?ActionResult|IResult)\b|"
    r"\(\s*(?:req|request)\b[^)]*\b(?:res|resp|response|reply|h)\b|\bgin\.Context\b|\becho\.Context\b|"
    r"\bfiber\.Ctx\b|ServerRequestInterface|\bRequest\s+\$request\b")
_ASYNC_HEAD = re.compile(r"\basync\b")

# call-argument regions: (regex, kind). The regex must end right after the opening parenthesis.
_CALL_REGIONS: dict[str, list[tuple[re.Pattern[str], str]]] = {}


def _cr(langs: tuple[str, ...], pattern: str, kind: str) -> None:
    rx = re.compile(pattern)
    for lg in langs:
        _CALL_REGIONS.setdefault(lg, []).append((rx, kind))


_JS = ("javascript", "typescript")
_cr(_JS, r"\.\s*(?:forEach|map|filter|reduce|reduceRight|flatMap|some|every|find|findIndex|findLast|"
         r"findLastIndex|sort|toSorted)\s*(?:<[^()]*?>)?\s*\(", "iter")
_cr(_JS, r"\bArray\.from\s*\(", "iter")
_cr(_JS, r"\b(?:app|router|server|api|fastify|route|routes|r|apiRouter|v1)\s*\.\s*(?:get|post|put|patch|delete|all|"
         r"use|head|options)\s*\(", "handler")
_cr(_JS, r"\.\s*(?:get|post|put|patch|delete)\s*\(\s*(?=['\"`]/)", "handler")
_cr(_JS, r"\b(?:createServer)\s*\(", "handler")
_cr(_JS, r"\b(?:setInterval|setTimeout|requestAnimationFrame|setImmediate|requestIdleCallback)\s*\(", "timer")
_cr(_JS, r"\b(?:useEffect|useLayoutEffect|onMounted|watchEffect|componentDidMount|onMount)\s*\(", "effect")
_cr(_JS, r"\.\s*(?:addEventListener|on|once|addListener)\s*\(", "listener")
_cr(_JS, r"\b(?:watchPosition|getCurrentPosition)\s*\(", "sensor")
_cr(("java",), r"\.\s*(?:forEach|map|filter|flatMap|mapToInt|mapToObj|mapToLong|mapToDouble|anyMatch|allMatch|"
               r"noneMatch|reduce|peek|removeIf|sorted|takeWhile|dropWhile|forEachOrdered|replaceAll|sort)\s*\(",
    "iter")
_cr(("java",), r"\b(?:createContext)\s*\(", "handler")
_cr(("java",), r"(?<![\w.])(?:get|post|put|delete|patch)\s*\(\s*(?=\")", "handler")
_cr(("csharp",), r"\.\s*(?:Select|SelectMany|Where|ForEach|Any|All|Sum|Count|LongCount|Min|Max|MinBy|MaxBy|Average|"
                 r"Aggregate|OrderBy|OrderByDescending|ThenBy|ThenByDescending|GroupBy|ToDictionary|ToLookup|"
                 r"First|FirstOrDefault|Single|SingleOrDefault|Last|LastOrDefault|TakeWhile|SkipWhile|Join|Zip|"
                 r"DistinctBy|ConvertAll|Exists|Find|FindAll|FindIndex|RemoveAll|TrueForAll|Sort)\s*\(", "iter")
_cr(("csharp",), r"\bParallel\.ForEach(?:Async)?\s*\(|\bParallel\.For\s*\(", "iter")
_cr(("csharp",), r"\.\s*Map(?:Get|Post|Put|Delete|Patch|Methods|Fallback)?\s*\(", "handler")
_cr(("php",), r"\b(?:array_map|array_filter|array_walk|array_reduce|usort|uasort|uksort)\s*\(", "iter")
_cr(("php",), r"->\s*(?:map|each|filter|reject|reduce|sortBy|groupBy|flatMap|transform|first|contains)\s*\(",
    "iter")
_cr(("php",), r"\bRoute::(?:get|post|put|patch|delete|any|match)\s*\(", "handler")
_cr(("rust",), r"\.\s*(?:map|for_each|filter|filter_map|flat_map|fold|any|all|find|position|inspect|take_while|"
               r"skip_while|sort_by|sort_by_key|sort_unstable_by|retain|try_for_each|map_while|find_map)\s*\(",
    "iter")
_cr(("go",), r"\b(?:sort\.Slice|sort\.SliceStable|slices\.SortFunc|slices\.IndexFunc|slices\.ContainsFunc)\s*\(",
    "iter")
_cr(("go",), r"\b(?:http\.)?HandleFunc\s*\(|\.\s*(?:GET|POST|PUT|DELETE|PATCH|Get|Post|Put|Delete|Handle|HandleFunc)"
             r"\s*\(\s*(?=[\"`])", "handler")
_cr(("go",), r"\btime\.AfterFunc\s*\(", "timer")

_SMALL_BOUND = 16
_SMALL_NUM_COND = re.compile(r";\s*\w+\s*<=?\s*(\d+)\s*;")
_LIT_COLLECTION = re.compile(
    r"(?:\bof\s+|\bin\s+|:\s*|range\s+|\(\s*)(?:new\s*(?:\w+\s*)?\[\s*\]\s*|List\.of\s*\(|Arrays\.asList\s*\(|"
    r"\[\][\w.*]+|&?\[|array\s*\()?([\[{(])([^\[\]{}()]*)[\]})]\s*(?:\)|\{|\bas\b|$)")


def _collapse(s: str) -> str:
    return _WS.sub(" ", s).strip()


def _header_start(masked: str, brace: int, stop_comma: bool, floor: int, newline_stop: bool = False) -> int:
    """Walk back from ``brace`` to the start of the construct owning this block.

    ``newline_stop`` (Go, JS/TS: no mandatory semicolons) ends the header at a newline once some header
    text has been collected (Allman-style ``{`` on its own line keeps working)."""
    depth = 0
    j = brace - 1
    lim = max(floor, brace - 600)
    while j >= lim:
        c = masked[j]
        if c == "\n" and newline_stop and depth == 0 and masked[j + 1:brace].strip():
            prev = masked[max(0, j - 3):j].rstrip()
            if not prev.endswith((",", "(", "&&", "||", "=", "+", "?", ":", ".")):
                return j + 1
        if c == ")" or c == "]":
            depth += 1
        elif c == "(" or c == "[":
            if depth == 0:
                return j + 1
            depth -= 1
        elif depth == 0 and (c in ";{}" or (stop_comma and c == ",")):
            return j + 1
        j -= 1
    return max(lim, 0)


def _loop_vars(head: str, lang: str) -> tuple[tuple[str, ...], str, bool, bool]:
    """Return ``(vars, iterable, infinite, small)`` for a loop header (masked, collapsed)."""
    h = head
    infinite = False
    small = False
    vars_: tuple[str, ...] = ()
    iterable = ""
    if re.match(r"^(?:'?\w+\s*:\s*)?loop$", h) or re.match(r"^for$", h) or \
            re.search(r"\bwhile\s*\(?\s*(?:true|1|True)\s*\)?\s*$", h) or re.search(r"\bfor\s*\(\s*;\s*;\s*\)", h):
        infinite = True
    if lang == "cpp":
        # A single colon separates the range declaration from the expression. Scope operators do not.
        rm = re.match(r"^for\s*\(([^;]+?)(?<!:):(?!:)\s*(.+)\)$", h)
        if rm:
            decl, iterable = rm.groups()
            binding = re.search(r"\[([^\[\]]+)\]\s*$", decl)
            vars_ = tuple(re.findall(r"\b[A-Za-z_]\w*", binding.group(1))) if binding else _native_params(decl)
            return vars_, iterable, False, bool(re.fullmatch(r"\{(?:[^,{}]+,){0,5}[^,{}]+\}", iterable))
    if lang == "rust" and (wm := re.match(r"^(?:'\w+\s*:\s*)?while\s+let\s+(.+?)\s*=\s*(.+)", h)):
        binding = re.search(r"\(([^()]*)\)$", wm.group(1))
        names = _lambda_params("|" + (binding.group(1) if binding else wm.group(1)) + "|")
        return names, wm.group(2), False, False
    m = (re.search(r"for\s*\(\s*(?:const|let|var|final|auto)?\s*([\w$\[\]{},\s]+?)\s+(?:of|in)\s+(.+)\)\s*$", h)
         or re.search(r"foreach\s*\(\s*(?:var|[\w<>\[\],.?\s]+?)\s+(\(?[\w,\s]+\)?)\s+in\s+(.+)\)\s*$", h)
         or re.search(r"for\s*\(\s*(?:final\s+)?[\w<>\[\],.?\s]+?\s+(\w+)\s*:\s*(.+)\)\s*$", h)
         or re.search(r"for\s+(\(?[\w,\s&]+\)?)\s+in\s+(.+?)\s*$", h)
         or re.search(r"for\s+([\w,\s]+?)\s*:?=\s*range\s+(.+?)\s*$", h))
    if m:
        vars_ = tuple(v for v in re.findall(r"[A-Za-z_$][\w$]*", m.group(1))
                      if v not in ("var", "let", "const", "mut", "ref", "_", "final"))
        iterable = m.group(2).strip()
    else:
        pm = re.search(r"foreach\s*\(\s*(.+?)\s+as\s+(?:&?\$(\w+)\s*=>\s*)?&?\$(\w+)", h)
        if pm:
            iterable = pm.group(1).strip()
            vars_ = tuple(v for v in (pm.group(2), pm.group(3)) if v)
        else:
            cm = (re.search(r"for\s*\(\s*[\w:\s*&]*?\b(\w+)\s*=[^;]*;([^;]*);", h) if lang in C_FAMILY else
                  re.search(r"for\s*\(?\s*(?:let|var|int|long|size_t|auto|var\s+)?\s*\$?(\w+)\s*:?=\s*[^;]*;\s*([^;]*);", h))
            if cm:
                vars_ = (cm.group(1),)
                cond = cm.group(2)
                im = re.search(r"([\w$.\[\]>-]+?)(?:\.length|\.size\(\)|\.Count|\.Length|\.len\(\))", cond) or \
                    re.search(r"\b(?:len|count|sizeof)\s*\(\s*\$?([\w.]+)", cond)
                iterable = im.group(1) if im else cond
                nm = _SMALL_NUM_COND.search(h)
                if nm and int(nm.group(1)) <= _SMALL_BOUND:
                    small = True
    if iterable and not small:
        lm = _LIT_COLLECTION.search(" " + head.split(" in ", 1)[-1] if " in " in head else head)
        if lm and lm.group(2).strip() and "..." not in lm.group(2):
            items = [x for x in lm.group(2).split(",") if x.strip()]
            if 0 < len(items) <= 6:
                small = True
        rm = re.search(r"\b0\s*\.\.=?\s*(\d+)\b", iterable)
        if rm and int(rm.group(1)) <= _SMALL_BOUND:
            small = True
        rm = re.search(r"^(\d+)$", iterable.strip())
        if lang == "go" and rm and int(rm.group(1)) <= _SMALL_BOUND:
            small = True
    return vars_, iterable, infinite, small


def _lambda_params(head: str) -> tuple[str, ...]:
    m = (re.search(r"\(([^()]*)\)\s*(?::\s*[^=]+)?\s*(?:=>|->)\s*$", head) or re.search(r"([\w$]+)\s*(?:=>|->)\s*$", head)
         or re.search(r"\|([^|]*)\|", head) or re.search(r"function\s*\*?\s*\w*\s*\(([^()]*)\)", head)
         or re.search(r"func\s*\(([^()]*)\)", head))
    if not m:
        return ()
    names = []
    for part in m.group(1).split(","):
        part = part.strip().lstrip("&$").strip()
        if not part:
            continue
        # TS/Go/C#/Java/Rust: "x: T", "x T", "T x", "mut x: T"
        if ":" in part:
            part = part.split(":")[0].strip()
        toks = re.findall(r"[A-Za-z_$][\w$]*", part)
        toks = [t for t in toks if t not in ("mut", "var", "final", "ref", "out", "in", "const")]
        if toks:
            names.append(toks[-1] if (" " in part and not part.startswith("{")) and len(toks) > 1 and
                         not re.match(r"^[a-z_$][\w$]*\s+[A-Z*\[]", part) else toks[0])
    return tuple(names)


_CPP_ITER_CALL = re.compile(r"\bstd\s*::\s*(?:ranges\s*::\s*)?"
                            r"(for_each(?:_n)?|transform|find_if(?:_not)?|(?:all|any|none)_of|"
                            r"count_if|remove_if|copy_if|sort|stable_sort)\s*\($")
_CPP_LAMBDA = re.compile(r"(?:^|[=,(?:])\s*\[\]\s*(?:<[^;{}]*?>\s*)?(?:\(\))?\s*"
                         r"(?:(?:mutable|constexpr|consteval|static|noexcept)(?:\(\))?\s*)*"
                         r"(?:->\s*[^;{}]+)?$")
_NATIVE_DECL = re.compile(r"((?:~?[A-Za-z_]\w*)|operator\s*(?:\(\)|\[\]|[^\s\w]+|[\w:]+))\s*$")
_NATIVE_SUFFIX = re.compile(r"\s*(?:(?:const|volatile|override|final|noexcept|try)\b\s*(?:\(\)\s*)?|&&?\s*)*"
                            r"(?:->\s*[^;{}=]+)?")
_CTOR_INIT = re.compile(r"(?:\s*[\w:<>]+\s*(?:\(\)|\{\})\s*,)*\s*[\w:<>]+\s*(\(\)|\{\})?\s*$")


def _native_params(params: str) -> tuple[str, ...]:
    names = (re.search(r"\b([A-Za-z_]\w*)\s*$", part.split("=")[0]) for part in params.split(","))
    return tuple(m.group(1) for m in names if m and m.group(1) not in ("void", "auto"))


def _native_header(src: str, brace: int, closes: dict[int, int],
                   initializers: set[int]) -> tuple[int, str, dict[int, int]]:
    """Flatten balanced groups in a declaration while keeping the original offsets."""
    cursor = brace - 1
    floor = max(0, brace - 2000)
    parts = []
    groups = {}
    while cursor >= floor:
        char = src[cursor]
        if char in ")]" or (char == "}" and cursor in initializers):
            opener = closes.get(cursor)
            if opener is not None and opener >= floor:
                groups[opener] = cursor
                # Attributes are inert in both declarations and statements.
                placeholder = " " if src.startswith("[[", opener) else src[opener]
                parts.append(placeholder + " " * (cursor - opener - 1) + (char if placeholder != " " else " "))
                cursor = opener - 1
                continue
        if char in ";{}([":
            break
        parts.append(char)
        cursor -= 1
    return cursor + 1, "".join(reversed(parts)), groups


def _native_region(src: str, oi: int, ci: int, enclosing: int, closes: dict[int, int],
                   initializers: set[int], lang: str) -> Region:
    hs, flat, groups = _native_header(src, oi, closes, initializers)
    # Work with compact groups but keep their original starts for extracting parameters.
    compact = re.sub(r"([(\[{])\s+([)\]}])", r"\1\2", flat)
    head = _collapse(src[hs:oi])
    start = hs + len(flat) - len(flat.lstrip())
    region = Region(oi, ci, "block", head=head, head_start=start)
    core = compact.strip()
    lp = re.search(r"(?:^|\belse\s+|\)\s*|(?<!:):\s*)(for|while)\s*\(\)\s*$|"
                   r"(?:^|\belse\s+|\)\s*|(?<!:):\s*)(do)\s*$", core)
    if lp:
        region.kind = "loop"
        if lp.group(2):
            region.head_start = src.rfind("do", hs, oi)
            region.head = "do"
            region.infinite = bool(re.match(r"\s*while\s*\(\s*(?:true|1)\s*\)", src[ci + 1:ci + 100]))
        else:
            po = max(p for p in groups if src[p] == "(")
            region.head_start = src.rfind(lp.group(1), hs, po)
            region.head = _collapse(src[region.head_start:oi])
            region.loop_vars, region.iterable, region.infinite, region.small = _loop_vars(region.head, lang)
        return region

    lm = _CPP_LAMBDA.search(core) if lang == "cpp" else None
    if lm:
        # If earlier arguments use subscripts, take the capture immediately preceding the lambda parameters.
        capture = next(p for p in sorted(groups, reverse=True) if flat[p - hs] == "[")
        after = re.match(r"\s*(?:<[^{};]*?>\s*)?\(", src[groups.get(capture, capture) + 1:oi])
        if after:
            po = groups[capture] + after.end()
            if po in groups:
                region.loop_vars = _native_params(src[po + 1:groups[po]])
        algorithm = (_CPP_ITER_CALL.search(src[max(0, enclosing - 120):enclosing + 1])
                     if enclosing >= 0 and src[enclosing] == "(" else None)
        if algorithm and core[lm.start()] in "[,":
            region.kind = "iter"
            region.name = algorithm.group(1)
            region.extra["callback"] = True
            first = re.match(r"\s*([\w.]+?)(?:\.\s*c?begin\s*\(\s*\))?\s*,", src[enclosing + 1:capture])
            if first:
                region.iterable = first.group(1)
        else:
            region.kind = "lambda"
            region.extra["deferred"] = True
        return region
    if _CONTROL_HEAD.match(core) or re.match(r'^(?:return\b|extern\s*"\s*"\s*$)', core):
        return region
    for po, pc in sorted(groups.items()):
        if src[po] != "(":
            continue
        before = re.sub(r"\(\s*\)|\[\s*\]", lambda m: m[0][0] + m[0][-1], flat[:po - hs]).strip()
        nm = _NATIVE_DECL.search(before)
        if not nm:
            continue
        name = nm.group(1)
        prefix = re.sub(r"\b(?:decltype|alignas|_Alignas|explicit)\s*\(\)", "", before[:nm.start()])
        if (name in _NOT_FUNC_NAMES or "[" in prefix or "(" in prefix
                or re.search(r"(?<![=!<>])=(?!=)", prefix)):
            continue
        # A function body cannot be the target of an ordinary call or a braced temporary.
        if enclosing >= 0 and src[enclosing] in "([":
            continue
        tail = re.sub(r"([({])\s+([)}])", r"\1\2", flat[pc + 1 - hs:]).strip()
        qualifier = _NATIVE_SUFFIX.match(tail)
        rest = tail[qualifier.end():].lstrip()
        if lang == "cpp" and rest.startswith(":") and not rest.startswith("::"):
            init = _CTOR_INIT.fullmatch(rest[1:])
            if not init:
                continue
            if init.group(1) is None:
                initializers.add(ci)
                return region
        elif rest and not (lang == "cpp" and re.fullmatch(r"requires\s+[^=;{}]+", rest)):
            continue
        region.kind = "func"
        region.name = _collapse(name)
        return region
    if re.match(r"^(?:template\s*<.*>\s*)?(?:inline\s+)?(?:class|struct|union|enum|namespace)\b", core):
        region.kind = "class"
    return region


def build_brace_index(text: str, lang: str, masked: str | None = None,
                      literals: list[Literal] | None = None) -> CodeIndex:
    """Mask ``text`` and build its :class:`CodeIndex` (brace languages)."""
    if masked is None or literals is None:
        masked, literals = mask(text, lang)
    n = len(masked)
    # bracket matching
    pairs_brace: list[tuple[int, int, int]] = []   # (open, close, enclosing bracket offset or -1)
    paren_match: dict[int, int] = {}
    native_closes: dict[int, int] = {}
    stack: list[tuple[str, int]] = []
    for m in re.finditer(r"[{}()\[\]]", masked):
        c = m.group(0)
        i = m.start()
        if c in "{([":
            stack.append((c, i))
            continue
        want = {"}": "{", ")": "(", "]": "["}[c]
        # tolerate mismatches: pop until the wanted opener
        k = len(stack) - 1
        while k >= 0 and stack[k][0] != want:
            k -= 1
        if k < 0:
            continue
        opener, oi = stack[k]
        del stack[k:]
        if lang in C_FAMILY:
            native_closes[i] = oi
        if c == "}":
            enclosing = stack[-1][1] if stack else -1
            pairs_brace.append((oi, i, enclosing))
        elif c == ")":
            paren_match[oi] = i
    regions: list[Region] = []

    # brace blocks
    initializers: set[int] = set()
    for oi, ci, parent_open in pairs_brace:
        if lang in C_FAMILY:
            regions.append(_native_region(masked, oi, ci, parent_open, native_closes, initializers, lang))
            continue
        enclosing = masked[parent_open] if parent_open >= 0 else ""
        hs = _header_start(masked, oi, stop_comma=enclosing in ("(", "["), floor=0,
                           newline_stop=lang in ("go", "javascript", "typescript"))
        raw_head = masked[hs:oi]
        head = _collapse(raw_head)
        # strip leading annotations/attributes for classification
        core = re.sub(r"^(?:(?:@[\w.]+(?:\([^)]*\))?|\[[^\]]*\]|#\[[^\]]*\])\s*)+", "", head)
        kind = "block"
        name = ""
        r = Region(oi, ci, kind, head=head, head_start=hs + (len(raw_head) - len(raw_head.lstrip())))
        if _LOOP_HEAD.match(core) and not core.startswith("for each"):
            r.kind = "loop"
            r.loop_vars, r.iterable, r.infinite, r.small = _loop_vars(core, lang)
            if core.startswith("do") and core in ("do",):
                # do { } while (cond); → look after the block
                tail = masked[ci + 1:ci + 80]
                if re.match(r"\s*while\s*\(\s*(?:true|1)\s*\)", tail):
                    r.infinite = True
        elif _CONTROL_HEAD.match(core):
            r.kind = "block"
        elif lang == "rust" and (closure := _RUST_CLOSURE.search(core)):
            r.kind = "lambda"
            r.loop_vars = _lambda_params("|" + closure.group(1) + "|")
        elif lang == "rust" and _RUST_FN.search(core):
            r.kind = "func"
            name = _RUST_FN.search(core).group(1)
        elif _LAMBDA_HEAD.search(core) and (enclosing in ("(", "[") or not _ASSIGN_NAME.search(core)):
            r.kind = "lambda"
            r.loop_vars = _lambda_params(core)
            am = _ASSIGN_NAME.search(core)
            if am and enclosing not in ("(", "["):
                r.kind = "func"
                name = am.group(1).split(".")[-1]
        elif lang in ("javascript", "typescript") and (_LAMBDA_HEAD.search(core) or re.search(r"\bfunction\b", core)):
            am = _ASSIGN_NAME.search(core)
            fm = _FUNC_NAME_JS.search(core)
            name = (fm.group(1) if fm and fm.group(1) else (am.group(1).split(".")[-1] if am else ""))
            r.kind = "func" if name and enclosing not in ("(", "[") else "lambda"
            r.loop_vars = _lambda_params(core)
        elif _CLASS_HEAD.search(core) and "(" not in core.split("{")[0][:core.find(" class ") + 1 or 0]:
            r.kind = "class"
            cm = re.search(r"\b(?:class|interface|struct|enum|trait|impl|record|object)\s+([\w$]+)", core)
            name = cm.group(1) if cm else ""
        elif lang == "go" and core.startswith("func"):
            gm = _GO_FUNC.match(core)
            name = gm.group(1) if gm else ""
            r.kind = "func" if name else "lambda"
            if not name:
                r.loop_vars = _lambda_params(core)
        elif lang == "php" and re.search(r"\bfunction\b", core):
            fm = re.search(r"\bfunction\s*&?\s*(\w*)", core)
            name = fm.group(1) if fm else ""
            r.kind = "func" if name else "lambda"
            if not name:
                r.loop_vars = _lambda_params(core)
        else:
            mm = _METHOD_NAME.search(core)
            if mm and mm.group(1) not in _NOT_FUNC_NAMES and not re.search(r"(?:^|[^=!<>])=(?!=|>)", core.split("(")[0]) \
                    and not re.match(r"^new\b", core):
                r.kind = "func"
                name = mm.group(1)
        r.name = name
        if r.is_function:
            r.is_async = bool(_ASYNC_HEAD.search(head))
            if _HANDLER_HEAD.search(head):
                r.handler = True
        regions.append(r)

    # call-argument regions
    for rx, kind in _CALL_REGIONS.get(lang, ()):
        for m in rx.finditer(masked):
            po = m.end() - 1
            while po < n and masked[po] != "(":
                po += 1
            pc = paren_match.get(po)
            if pc is None:
                continue
            args = masked[po + 1:pc]
            if kind == "iter" and lang in ("csharp", "rust", "java") and not re.search(r"=>|->|\|[^|]*\|", args):
                continue
            if kind == "iter" and lang == "php" and m.group(0).startswith("->") and "function" not in args \
                    and "fn" not in args:
                continue
            ls = m.start()
            line_start = masked.rfind("\n", 0, ls) + 1
            r = Region(po, pc, kind, head=_collapse(masked[line_start:po + 1]), head_start=ls)
            callee = m.group(0)
            r.name = re.sub(r"<.*$|[\s(.]", "", callee)
            if kind == "iter":
                # receiver text (iterable) and lambda params
                rs = ls - 1
                depth = 0
                while rs >= 0:
                    c = masked[rs]
                    if c in ")]":
                        depth += 1
                    elif c in "([":
                        if depth == 0:
                            break
                        depth -= 1
                    elif depth == 0 and (c in ";{}=,\n" or c.isspace() and masked[rs - 1:rs] not in (".", ")")):
                        break
                    rs -= 1
                r.iterable = masked[rs + 1:ls].strip()
                r.loop_vars = _lambda_params(_collapse(args.split("=>")[0] + "=>")) if "=>" in args else \
                    _lambda_params(_collapse(args.split("->")[0] + "->")) if "->" in args else \
                    _lambda_params(_collapse(args))
            elif kind == "timer":
                dm = re.search(r",\s*(\d[\d_]*)\s*$", args)
                r.extra["delay"] = int(dm.group(1).replace("_", "")) if dm else None
            elif kind in ("listener", "sensor"):
                lit = None
                for lt in literals:
                    if po < lt.start < pc:
                        lit = lt
                        break
                    if lt.start > pc:
                        break
                r.extra["event"] = lit.value if lit else ""
                if kind == "listener" and r.extra["event"] in ("devicemotion", "deviceorientation",
                                                               "deviceorientationabsolute"):
                    r.kind = "sensor"
            regions.append(r)

    # braceless loops: for(...) stmt;   while(...) stmt;
    if lang in ("javascript", "typescript", "java", "csharp", "php", *C_FAMILY):
        brace_opens = {oi for oi, _, _ in pairs_brace}
        for m in re.finditer(r"\b(for|foreach|while)\s*\(", masked):
            po = m.end() - 1
            pc = paren_match.get(po)
            if pc is None:
                continue
            k = pc + 1
            while k < n and masked[k] in " \t\r\n":
                k += 1
            if k >= n or masked[k] in "{;" or k in brace_opens:
                continue
            if lang in C_FAMILY and masked.startswith("[[", k):
                continue  # attributed braced loops are indexed with their brace above
            if masked[k] == ":" and lang == "php":
                endm = re.compile(r"\bend" + m.group(1) + r"\b").search(masked, k)
                end = endm.start() if endm else n - 1
            else:
                # statement end: next ';' at depth 0 (skipping brackets), or end of nested block
                depth = 0
                j = k
                end = n - 1
                while j < n:
                    c = masked[j]
                    if c in "([{":
                        depth += 1
                    elif c in ")]}":
                        depth -= 1
                        if depth < 0:
                            end = j - 1
                            break
                        if depth == 0 and c == "}" and not re.match(r"\s*(?:else|catch|finally|while)\b",
                                                                    masked[j + 1:j + 20]):
                            end = j
                            break
                    elif c == ";" and depth == 0:
                        end = j
                        break
                    j += 1
            ls = m.start()
            head = _collapse(masked[ls:pc + 1])
            r = Region(k, end, "loop", head=head, head_start=ls)
            r.loop_vars, r.iterable, r.infinite, r.small = _loop_vars(head, lang)
            regions.append(r)
    if lang in C_FAMILY:
        # An unbraced do body that is a single expression or declaration.
        for m in re.finditer(r"\bdo\s+([^;{}]+;)\s*while\s*\(", masked):
            po = m.end() - 1
            pc = paren_match.get(po)
            if pc is not None and re.match(r"\s*;", masked[pc + 1:pc + 20]):
                infinite = masked[po + 1:pc].strip() in ("1", "true")
                regions.append(Region(m.start(1), m.end(1) - 1, "loop", head="do",
                                      head_start=m.start(), infinite=infinite))

    return CodeIndex(text, masked, literals, regions)


def build_indent_index(text: str, masked: str, literals: list[Literal]) -> CodeIndex:
    """Fallback index for Python files that ``ast`` cannot parse: indentation-based blocks."""
    regions: list[Region] = []
    lines = masked.split("\n")
    offs = [0]
    for ln in lines[:-1]:
        offs.append(offs[-1] + len(ln) + 1)
    open_blocks: list[tuple[int, Region]] = []
    head_re = re.compile(r"^(\s*)(async\s+)?(for|while|def|class|with|if|elif|else|try|except|finally)\b(.*):\s*$")
    for i, ln in enumerate(lines):
        if not ln.strip():
            continue
        indent = len(ln) - len(ln.lstrip())
        while open_blocks and indent <= open_blocks[-1][0]:
            _, reg = open_blocks.pop()
            reg.end = max(reg.start, offs[i] - 1)
        m = head_re.match(ln)
        if m:
            kw = m.group(3)
            kind = {"for": "loop", "while": "loop", "def": "func", "class": "class"}.get(kw, "block")
            r = Region(offs[i] + len(ln), len(text), kind, head=_collapse(ln), head_start=offs[i] + indent)
            if kw == "def":
                nm = re.match(r"\s*(?:async\s+)?def\s+(\w+)", ln)
                r.name = nm.group(1) if nm else ""
                r.is_async = bool(m.group(2))
            if kw == "for":
                fm = re.match(r"\s*(?:async\s+)?for\s+(.+?)\s+in\s+(.+):", ln)
                if fm:
                    r.loop_vars = tuple(re.findall(r"\w+", fm.group(1)))
                    r.iterable = fm.group(2)
            if kw == "while" and re.match(r"\s*while\s+(True|1)\s*:", ln):
                r.infinite = True
            regions.append(r)
            open_blocks.append((indent, r))
    return CodeIndex(text, masked, literals, regions)
