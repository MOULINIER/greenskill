"""CPU / algorithmic rules: GS101-GS115."""
from __future__ import annotations

import ast
import re

from ..pyctx import ScopeTypes, dotted, kind_of_expr, walk_with_func
from ..registry import FileContext, call_rule, detector
from .common import BRACE, C_FAMILY, JS, depends_on, first_ident, last_ident, loop_names
from .common import cpp_small_array, native_declaration, receiver_before, var_kind

# ---------------------------------------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------------------------------------
_STRINGY_NAME = re.compile(r"(?i)(?:html|csv|out(?:put)?|text|markup|sql|json|xml|str|buf(?:fer)?|line|body|content|"
                           r"message|msg|report|label|result|manifest|catalog(?:ue)?|export|page|doc|payload|query|"
                           r"row|summary|template|svg|css|items|list|log)$")
_CPP_STRING = r"\bstd\s*::\s*(?:string|wstring|u8string|u16string|u32string)"


def _decl_offset(ctx: FileContext, name: str, before: int) -> int:
    """Offset of the last declaration/assignment ``name = …`` before ``before`` (``-1`` if none)."""
    nm = re.escape(name.lstrip("$"))
    pos = -1
    for m in re.finditer(r"(?<![\w.])\$?" + nm + r"\s*(?::\s*[\w<>\[\]|, ]+)?\s*(?::=|=(?![=>]))", ctx.masked[:before]):
        pos = m.start()
    for m in re.finditer(r"\bvar\s+" + nm + r"\s+\w", ctx.masked[:before]):
        pos = max(pos, m.start())
    return pos


def _small_literal(ctx: FileContext, name: str, before: int) -> bool:
    return ctx.small_literal(name, before)


# ---------------------------------------------------------------------------------------------------------
# GS101 - string concatenation in a loop
# ---------------------------------------------------------------------------------------------------------
@detector("GS101", BRACE)
def gs101_brace(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    if lang == "php":
        for m in re.finditer(r"\$(\w+)\s*\.=", src):
            loops = ctx.loops(m.start())
            if loops and _decl_offset(ctx, m.group(1), m.start()) < loops[0].start:
                ctx.report("GS101", m.start(), conf="medium")  # PHP .= is amortised in place
        for m in re.finditer(r"\$(\w+)\s*=\s*\$\1\b\s*\.(?!=)", src):
            loops = ctx.loops(m.start())
            if loops and _decl_offset(ctx, m.group(1), m.start()) < loops[0].start:
                ctx.report("GS101", m.start(), conf="high")
        return
    if lang == "rust":
        for m in re.finditer(r"\b(\w+)\s*=\s*(?:format!\s*\(\s*(\")|(\w+)(?:\.clone\(\))?\s*\+\s*&)",
                             src):
            target = m.group(1)
            lit = ctx.literal_at(m.start(2)) if m.group(2) else None
            captures = lit is not None and re.search(r"(?<!\{)\{" + re.escape(target) + r"(?=[:}])", lit.value)
            explicit = lit is not None and re.match(r"\s*,\s*" + re.escape(target) + r"\b", src[lit.end:])
            if (m.group(3) == target or captures or explicit) and ctx.in_loop(m.start()):
                ctx.report("GS101", m.start(), conf="high")
        return
    for m in re.finditer(r"(?<![\w$.])((?:this\.|self\.)?[A-Za-z_$][\w$]*)\s*(\+=|=\s*\1\s*\+)\s*([^;\n]*)", src):
        name, rhs = m.group(1), m.group(3)
        loops = ctx.loops(m.start())
        if not loops:
            continue
        base = name.split(".")[-1]
        kind = var_kind(ctx, base, m.start())
        if kind in ("number", "builder", "list", "set", "map"):
            continue
        decl = _decl_offset(ctx, base, m.start())
        if decl > loops[0].start:  # accumulator re-created inside the innermost loop → bounded
            continue
        has_lit = bool(re.search(r"[\"'`]", rhs)) and not re.search(r"^\s*'.'\s*$", rhs)
        if lang in ("java", "csharp", "go") and re.match(r"^\s*'(?:\\.|.)'\s*$", rhs):
            has_lit = False
        if kind == "string" or (has_lit and kind is None and not re.search(r"\.length\b|\bparse(?:Int|Float)\(", rhs)):
            ctx.report("GS101", m.start(), conf="high" if kind == "string" or has_lit else "medium")
        elif kind is None and _STRINGY_NAME.search(base) and not re.search(r"[-*/%]|\b\d+\b", rhs):
            ctx.report("GS101", m.start(), conf="low")


@detector("GS101", ("python",))
def gs101_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    st = ScopeTypes(tree)
    idx = ctx.index
    for node, fn in walk_with_func(tree):
        target = value = None
        if isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add) and isinstance(node.target, ast.Name):
            target, value = node.target.id, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and \
                isinstance(node.value, ast.BinOp) and isinstance(node.value.op, ast.Add) and \
                isinstance(node.value.left, ast.Name) and node.value.left.id == node.targets[0].id:
            target, value = node.targets[0].id, node.value.right
        if target is None:
            continue
        off = idx.off(node)  # type: ignore[attr-defined]
        loops = idx.loops(off)
        if not loops:
            continue
        kinds = st.kinds(target, fn) - {"?"}
        vk = kind_of_expr(value)
        if kinds & {"number", "list", "tuple", "bytes"} or vk in ("number", "list", "tuple"):
            continue
        # accumulator assigned inside the innermost loop → bounded per iteration
        inner = loops[0]
        reassigned_inside = any(
            isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == target for t in n.targets)
            and inner.start <= idx.off(n) < off for n in ast.walk(fn or tree))  # type: ignore[attr-defined]
        if reassigned_inside:
            continue
        if "str" in kinds or vk == "str":
            ctx.report("GS101", off, conf="high")
        elif not kinds and _STRINGY_NAME.search(target):
            ctx.report("GS101", off, conf="low")


@detector("GS101", ("cpp",))
def gs101_cpp(ctx: FileContext) -> None:
    for m in re.finditer(r"(?<![\w.:>])(\w+)\s*=\s*\1\s*\+(?!\+)", ctx.masked):
        loops = ctx.loops(m.start())
        if not loops:
            continue
        decl = native_declaration(ctx, m.group(1), _CPP_STRING, m.start())
        if decl and decl.start() < loops[0].head_start:
            ctx.report("GS101", m.start(),
                       message="Concaténation dans une boucle : l'opérateur + recopie le préfixe croissant à chaque tour")


# ---------------------------------------------------------------------------------------------------------
# GS102 - linear search inside a loop
# ---------------------------------------------------------------------------------------------------------
@detector("GS102", C_FAMILY)
def gs102_native(ctx: FileContext) -> None:
    src = ctx.masked
    pattern = r"\b(strstr)\s*\("
    if ctx.lang == "cpp":
        pattern += r"|\b(std\s*::\s*(?:ranges\s*::\s*)?find)\s*\("
    for m in re.finditer(pattern, src):
        loops = ctx.loops(m.start())
        if not loops:
            continue
        args = ctx.call_args(m.end() - 1)
        if m.group(1):
            operands = re.fullmatch(r"\s*(\w+)\s*,\s*(\w+)(?:\s*\[\s*\w+\s*\])?\s*", args)
            op = "strstr()"
        else:
            if "ranges" in m.group(2):
                operands = re.fullmatch(r"\s*(\w+)\s*,\s*(\w+)(?:\s*\[\s*\w+\s*\])?\s*", args)
            else:
                operands = re.fullmatch(r"\s*(\w+)\s*\.\s*c?begin\s*\(\s*\)\s*,\s*\1\s*\.\s*c?end\s*\(\s*\)"
                                        r"\s*,\s*(\w+)(?:\s*\[\s*\w+\s*\])?\s*", args)
            op = re.sub(r"\s+", "", m.group(2)) + "()"
        if operands:
            haystack = operands.group(1)
            if not m.group(1) and cpp_small_array(ctx, haystack, m.start()):
                continue
            names = loop_names(ctx, loops, loops[0].end)
            mutation = (r"\b" + re.escape(haystack) + r"\s*\.\s*"
                        r"(?:assign|clear|emplace(?:_back)?|erase|insert|push_back|pop_back|resize|swap)\s*\(")
            if (haystack not in names and not ctx.small_literal(haystack, m.start())
                    and not re.search(mutation, ctx.index.body(loops[0]))):
                ctx.report("GS102", m.start(), conf="medium" if m.group(1) else "high", op=op)


@detector("GS102", BRACE)
def gs102_brace(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    if lang == "php":
        for m in re.finditer(r"\b(in_array|array_search)\s*\(", src):
            if not ctx.in_loop(m.start()):
                continue
            args = ctx.call_args(m.end() - 1)
            parts = args.split(",")
            hay = parts[1].strip() if len(parts) > 1 else ""
            if hay.startswith("[") or hay.startswith("array("):
                continue
            hv = first_ident(hay)
            if hv and _small_literal(ctx, hv, m.start()):
                continue
            ctx.report("GS102", m.start(), conf="high", op=m.group(1) + "()")
        return
    if lang == "go":
        for m in re.finditer(r"\bslices\.(Contains|Index)\s*\(", src):
            if ctx.in_loop(m.start()):
                hv = first_ident(ctx.call_args(m.end() - 1))
                if hv and _small_literal(ctx, hv, m.start()):
                    continue
                ctx.report("GS102", m.start(), conf="high", op="slices." + m.group(1))
        return
    methods = {"javascript": r"includes|indexOf|lastIndexOf", "typescript": r"includes|indexOf|lastIndexOf",
               "java": r"contains|indexOf|lastIndexOf", "csharp": r"Contains|IndexOf|LastIndexOf",
               "rust": r"contains"}[lang]
    for m in re.finditer(r"\.\s*(" + methods + r")\s*\(", src):
        off = m.start()
        loops = ctx.loops(off)
        if not loops:
            continue
        recv = receiver_before(src, off)
        if not recv or recv.endswith((")", "]")) and not recv.endswith("]"):
            # method-call receiver (e.g. str.toLowerCase().includes) → string most of the time
            continue
        if recv.startswith(("[", "\"", "'", "`")):
            continue
        name = last_ident(recv)
        if not name:
            continue
        args = ctx.call_args(m.end() - 1)
        if re.match(r"^\s*[\"'`]", args) and lang in JS + ("java", "csharp"):
            # substring / char search on strings
            kind0 = var_kind(ctx, name, off)
            if kind0 not in ("list",):
                continue
        kind = var_kind(ctx, name, off)
        if kind in ("set", "map", "string", "number", "builder"):
            continue
        if lang in JS and recv == name:
            decl = _decl_offset(ctx, name, off)
            if decl > loops[0].start and re.search(r"\bconst\s*$", src[max(0, decl - 12):decl]) and \
                    re.match(r"\s*=\s*[\w$.]+\.split\s*\(", src[decl + len(name):]) and \
                    all(any(region is outer for outer in ctx.index.chain(off)) for region in ctx.index.chain(decl)):
                continue  # Searching a fresh split is linear in this iteration's input, like splitting it.
        if _small_literal(ctx, name, off):
            continue
        if re.search(r"(?i)(?:set|map|dict|index|lookup|byid|by[A-Z]\w*|text|str|name|title|label|line|"
                     r"path|url|message|query|code|word)$", name) and kind != "list":
            continue
        if lang == "csharp" and re.search(r"\b(?:context|_context|db|_db|ctx)\.", recv + ctx.statement(off)):
            continue  # EF translates Contains into SQL IN
        # receiver mutated/defined inside the loop → not a hoistable lookup
        conf = "high" if kind == "list" else "medium"
        ctx.report("GS102", off, conf=conf, op=f".{m.group(1)}()")


@detector("GS102", ("python",))
def gs102_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    st = ScopeTypes(tree)
    idx = ctx.index
    for node, fn in walk_with_func(tree):
        hay = None
        op = ""
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], (ast.In, ast.NotIn)):
            hay = node.comparators[0]
            op = "in"
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("index", "count") \
                and len(node.args) == 1:
            hay = node.func.value
            op = "." + node.func.attr + "()"
        if hay is None:
            continue
        off = idx.off(node)  # type: ignore[attr-defined]
        loops = idx.loops(off)
        if not loops:
            continue
        if isinstance(hay, (ast.Set, ast.Dict, ast.Constant, ast.JoinedStr)) or idx.small_iter(hay):
            continue
        if isinstance(hay, (ast.Tuple, ast.List)):
            ctx.report("GS102", off, conf="high", op=op)
            continue
        if isinstance(hay, ast.Call):
            fname = dotted(hay.func)
            if fname in ("list", "sorted") or fname.endswith((".split", ".readlines", ".fetchall")):
                ctx.report("GS102", off, conf="high", op=op)
            continue
        if isinstance(hay, ast.Name):
            kinds = st.kinds(hay.id, fn)
            real = kinds - {"?"}
            if real & {"set", "dict", "str", "bytes", "number", "deque"} or hay.id.isupper() and not real:
                continue
            if any(isinstance(n, ast.For) and any(isinstance(t, ast.Name) and t.id == hay.id for t in ast.walk(n.target))
                   for n in ast.walk(fn or tree)):
                continue
            if real and real <= {"list", "tuple"}:
                ctx.report("GS102", off, conf="high", op=op)
            elif not real and op == "in":
                if re.search(r"(?i)(set|dict|map|index|lookup|by_\w+|text|name|line|path|string|word)s?$", hay.id):
                    continue
                ctx.report("GS102", off, conf="medium", op=op)
        elif isinstance(hay, ast.Attribute) and op == "in":
            if re.search(r"(?i)(set|dict|map|index|lookup|keys|text|name|line|path)s?$", hay.attr):
                continue
            # self.items / obj.list: unknown type
            ctx.report("GS102", off, conf="low", op=op)


# ---------------------------------------------------------------------------------------------------------
# GS103 - regex compiled in a loop
# ---------------------------------------------------------------------------------------------------------
def _js_regexp_guard(ctx: FileContext, m: re.Match[str]) -> str | bool:
    args = ctx.call_args(m.end() - 1)
    return "high" if args.strip() else False


call_rule("GS103", JS, r"\bnew\s+RegExp\s*\(|(?<![\w.$])RegExp\s*\(", guard=_js_regexp_guard, needles=("RegExp",))
call_rule("GS103", ("java",), r"\bPattern\.compile\s*\(", needles=("Pattern.compile",))
call_rule("GS103", ("java",), r"\.\s*(?:matches|replaceAll|replaceFirst)\s*\(\s*\"", needles=("matches", "replace"))
call_rule("GS103", ("java",), r"\.\s*split\s*\(\s*\"(?=[^\"]{2,})", conf="medium", needles=("split",),
          guard=lambda ctx, m: bool(re.search(r"[\\\[\]().*+?|{}^$]", ctx.literal_at(m.end() - 1).value
                                              if ctx.literal_at(m.end() - 1) else "")))
call_rule("GS103", ("csharp",), r"\bnew\s+Regex\s*\(", needles=("Regex",))
call_rule("GS103", ("csharp",), r"\bRegex\.(?:IsMatch|Match|Matches|Replace|Split)\s*\(", conf="medium",
          needles=("Regex.",), guard=lambda ctx, m: bool(re.search(r",\s*(?:\$?\"\s*\"\s*\+|\w+\s*\+|\$\")",
                                                                   ctx.call_args(m.end() - 1))))
call_rule("GS103", ("go",), r"\bregexp\.(?:MustCompile|Compile|MustCompilePOSIX|CompilePOSIX|MatchString|Match)\s*\(",
          needles=("regexp.",))
call_rule("GS103", ("rust",), r"\bRegex(?:Builder)?::new\s*\(", needles=("Regex",))


@detector("GS103", ("cpp",))
def gs103_cpp(ctx: FileContext) -> None:
    src = ctx.masked
    pattern = r"\b(?:(static)\s+)?(?:const\s+)?std\s*::\s*(?:w?regex)\b(?:\s+\w+\s*(?:=\s*)?)?\s*[({]"
    for m in re.finditer(pattern, src):
        if m.group(1) or not ctx.in_loop(m.start()):
            continue
        # A literal pattern identifies compilation and excludes default/copy construction.
        args = ctx.call_args(m.end() - 1)
        if re.match(r'\s*(?:u8|u|U|L)?"', args):
            ctx.report("GS103", m.start())
call_rule("GS103", ("php",), r"\bpreg_(?:match|match_all|replace|split)\s*\(\s*(?:\$\w+\s*\.|['\"][^'\"]*['\"]\s*\.)",
          conf="medium", needles=("preg_",))


@detector("GS103", ("python",))
def gs103_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    module_consts: set[str] = set()
    if isinstance(tree, ast.Module):
        for n in tree.body:
            if isinstance(n, ast.Assign) and isinstance(n.value, (ast.Constant, ast.Call)):
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        module_consts.add(t.id)
    table_elts = {id(getattr(c, "value", None) or getattr(c, "elt", None)) for c in ast.walk(tree)
                  if isinstance(c, (ast.DictComp, ast.ListComp, ast.SetComp))}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = dotted(node.func)
        if not re.match(r"^(?:re|regex)\.(?:compile|match|search|fullmatch|findall|finditer|sub|subn|split)$", name):
            continue
        off = idx.off(node)  # type: ignore[attr-defined]
        if not idx.loops(off) or not node.args:
            continue
        pat = node.args[0]
        const = isinstance(pat, ast.Constant) or (isinstance(pat, ast.Name) and pat.id in module_consts)
        if name.endswith(".compile") and id(node) in table_elts:
            continue  # {key: re.compile(p) for …} builds a precompiled table: that IS the fix
        if name.endswith(".compile"):
            ctx.report("GS103", off, conf="medium" if const else "high")
        elif not const:
            ctx.report("GS103", off, conf="high")


# ---------------------------------------------------------------------------------------------------------
# GS104 - expensive call in the loop condition
# ---------------------------------------------------------------------------------------------------------
_COND_EXPENSIVE = {
    "php": r"\b(count|sizeof|strlen|mb_strlen|iterator_count)\s*\(",
    "csharp": r"\.\s*(Count|LongCount)\s*\(\s*\)|\.\s*(ToList|ToArray)\s*\(\s*\)",
    "javascript": r"\b(querySelectorAll|getElementsByClassName|getElementsByTagName|getElementsByName)\s*\(|"
                  r"\b(Object\.keys|Object\.values|Object\.entries)\s*\(",
    "java": r"\.\s*(count)\s*\(\s*\)|\b(stream)\s*\(\s*\)",
    "go": r"\b(utf8\.RuneCountInString|strings\.Count)\s*\(",
}
_COND_EXPENSIVE["typescript"] = _COND_EXPENSIVE["javascript"]


@detector("GS104", ("php", "csharp", "javascript", "typescript", "java", "go"))
def gs104(ctx: FileContext) -> None:
    pat = re.compile(_COND_EXPENSIVE[ctx.lang])
    for r in ctx.index.iter_regions(("loop",)):
        h = r.head
        if ctx.lang == "go":
            parts = h.split(";")
            cond = parts[1] if len(parts) >= 3 else ""
        else:
            hm = re.match(r"^(?:\w+\s*:\s*)?(for|while)\s*\((.*)\)\s*$", h)
            if not hm:
                continue
            if hm.group(1) == "for":
                parts = hm.group(2).split(";")
                if len(parts) < 3:
                    continue
                cond = parts[1]
            else:
                cond = hm.group(2)
        m = pat.search(cond)
        if not m:
            continue
        # locate the call in the raw header for the column
        off = ctx.masked.find(m.group(0), r.head_start, r.start + 1)
        op = next(g for g in m.groups() if g) + "()"
        ctx.report("GS104", off if off >= 0 else r.head_start, conf="high", op=op)


# ---------------------------------------------------------------------------------------------------------
# GS105 - nested loops used as a join
# ---------------------------------------------------------------------------------------------------------
def _join_compare(body: str, outer: tuple[str, ...], inner: tuple[str, ...]) -> bool:
    o = "|".join(re.escape(v) for v in outer if v)
    i = "|".join(re.escape(v) for v in inner if v)
    if not o or not i:
        return False
    side_o = r"\$?(?:" + o + r")\b(?:\s*(?:\.|->|\[)[\w$'\"\[\]().>-]*)?"
    side_i = r"\$?(?:" + i + r")\b(?:\s*(?:\.|->|\[)[\w$'\"\[\]().>-]*)?"
    cmp_ = r"\s*(?:===?|\.equals\s*\(|\.Equals\s*\(|==)\s*"
    return bool(re.search(side_o + cmp_ + side_i, body) or re.search(side_i + cmp_ + side_o, body) or
                re.search(r"(?:Objects\.equals|Equals|equals)\s*\(\s*" + side_o + r"\s*,\s*" + side_i, body) or
                re.search(r"(?:Objects\.equals|Equals|equals)\s*\(\s*" + side_i + r"\s*,\s*" + side_o, body))


@detector("GS105", BRACE)
def gs105_brace(ctx: FileContext) -> None:
    idx = ctx.index
    for r in idx.iter_regions(("loop",)):
        if r.small or r.infinite or not r.loop_vars:
            continue
        outer = idx.loops(r.head_start)
        if not outer or not outer[0].loop_vars:
            continue
        body = idx.body(r)
        if _join_compare(body, outer[0].loop_vars, r.loop_vars):
            ctx.report("GS105", r.head_start, conf="high", ctx_off=r.start)
    # find/filter/FirstOrDefault by key inside a loop
    meth = r"find|findIndex|filter|some" if ctx.lang in JS else \
        r"FirstOrDefault|First|Where|Any|SingleOrDefault|Find|Single" if ctx.lang == "csharp" else \
        r"filter|anyMatch|noneMatch" if ctx.lang == "java" else r"find|position|any|filter" if ctx.lang == "rust" else ""
    if not meth:
        return
    for m in re.finditer(r"\.\s*(?:" + meth + r")\s*\(", ctx.masked):
        reg = None
        for c in idx.chain(m.end()):
            if c.kind == "iter" and c.start == m.end() - 1:
                reg = c
                break
        if reg is None or not reg.loop_vars:
            continue
        outer = idx.loops(m.start())
        if not outer or not outer[0].loop_vars:
            continue
        stmt = ctx.statement(m.start())
        if ctx.lang == "csharp":
            recv = receiver_before(ctx.masked, m.start()).lstrip("!").removeprefix("this.")
            cls = idx.in_kind(m.start(), {"class"})
            declaration_scope = idx.body(cls) if cls else ctx.masked
            if re.search(r"\b(?:context|_context|db|_db|ctx|dbContext)\.", stmt) or (
                re.fullmatch(r"\w+", recv) and
                re.search(r"\bDbSet\s*<[^>]+>\s+" + re.escape(recv) + r"\b", declaration_scope)
            ):
                continue  # The LINQ predicate is a database query.
        if _join_compare(idx.body(reg), outer[0].loop_vars, reg.loop_vars):
            ctx.report("GS105", m.start(), conf="medium")


@detector("GS105", ("python",))
def gs105_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare) or len(node.ops) != 1 or not isinstance(node.ops[0], ast.Eq):
            continue
        off = idx.off(node)
        loops = idx.loops(off, include_small=True)
        if len(loops) < 2:
            continue
        inner, outer = loops[:2]
        if inner.small or outer.small:
            continue
        inner_node = inner.extra.get("node")
        if isinstance(inner_node, (ast.For, ast.AsyncFor)):
            iterable, target = inner_node.iter, inner_node.target
        elif isinstance(inner_node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            parents = {node, *idx.enclosing_nodes(node)}
            gen = next((g for g in inner_node.generators if parents.intersection(g.ifs)), None)
            if gen is None or idx.small_iter(gen.iter):
                continue
            iterable, target = gen.iter, gen.target
        else:
            continue
        outer_vars = set(outer.loop_vars)
        inner_vars = {n.id for n in ast.walk(target) if isinstance(n, ast.Name)}
        if not outer_vars or not inner_vars or outer_vars & inner_vars:
            continue
        if any(isinstance(n, ast.Name) and n.id in outer_vars for n in ast.walk(iterable)):
            continue  # An inner collection supplied by the outer element is not a join.
        left, right = ({n.id for n in ast.walk(side) if isinstance(n, ast.Name)}
                       for side in (node.left, node.comparators[0]))
        for lhs, rhs in ((left, right), (right, left)):
            if lhs & outer_vars and rhs & inner_vars and not (lhs & inner_vars or rhs & outer_vars):
                ctx.report("GS105", inner.head_start, conf="high", ctx_off=off)
                break


# ---------------------------------------------------------------------------------------------------------
# GS106 - full sort to get min/max/first
# ---------------------------------------------------------------------------------------------------------
@detector("GS106", BRACE)
def gs106_brace(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    pats: list[str] = []
    if lang in JS:
        pats = [r"\.\s*(?:sort|toSorted)\s*\(", ]
    elif lang == "java":
        for m in re.finditer(r"\.\s*sorted\s*\(", src):
            tail = src[m.end() - 1:]
            close = ctx.call_args(m.end() - 1)
            after = src[m.end() + len(close):m.end() + len(close) + 40]
            if re.match(r"\s*\)\s*\.\s*(?:findFirst|findAny)\s*\(|\s*\)\s*\.\s*limit\s*\(\s*1\s*\)", after):
                ctx.report("GS106", m.start(), conf="high")
            del tail
        for m in re.finditer(r"\bCollections\.sort\s*\(\s*(\w+)", src):
            win = src[m.end():m.end() + 300]
            v = m.group(1)
            if re.search(r"\b" + v + r"\.get\s*\(\s*(?:0|" + v + r"\.size\(\)\s*-\s*1)\s*\)", win):
                ctx.report("GS106", m.start(), conf="high")
        return
    elif lang == "csharp":
        for m in re.finditer(r"\.\s*(OrderBy|OrderByDescending)\s*\(", src):
            args = ctx.call_args(m.end() - 1)
            after = src[m.end() + len(args):m.end() + len(args) + 60]
            if not re.match(r"\s*\)\s*\.\s*(?:(?:First|FirstOrDefault|Last|LastOrDefault)\s*\(|"
                            r"Take\s*\(\s*1\s*\)|To(?:Array|List)\s*\(\s*\)\s*\[\s*0\s*\])",
                            after):
                continue
            stmt_start = max(src.rfind(";", 0, m.start()), src.rfind("{", 0, m.start()), src.rfind("}", 0, m.start()))
            chain = src[stmt_start + 1:m.start()]
            if re.search(r"\b(?:context|_context|db|_db|ctx|dbContext|DbSet)\b|\.AsQueryable\(", chain):
                continue
            ctx.report("GS106", m.start(), conf="high")
        return
    elif lang == "go":
        for m in re.finditer(r"\b(?:sort\.(?:Slice|SliceStable|Ints|Strings|Float64s)|slices\.(?:Sort|SortFunc))\s*\(\s*(\w+)",
                             src):
            v = m.group(1)
            win = src[m.end():m.end() + 400]
            if re.search(r"\b" + v + r"\s*\[\s*(?:0|len\(\s*" + v + r"\s*\)\s*-\s*1)\s*\]", win):
                ctx.report("GS106", m.start(), conf="high")
        return
    elif lang == "rust":
        for m in re.finditer(r"\b(\w+)\s*\.\s*sort(?:_unstable)?(?:_by(?:_key)?)?\s*\(", src):
            v = m.group(1)
            win = src[m.end():m.end() + 400]
            if re.search(r"\b" + v + r"\s*(?:\[\s*0\s*\]|\.first\(\)|\.last\(\))", win):
                ctx.report("GS106", m.start(), conf="high")
        return
    elif lang == "php":
        for m in re.finditer(r"\b(?:sort|rsort|usort|asort|arsort|ksort|krsort|uasort)\s*\(\s*\$(\w+)", src):
            v = m.group(1)
            win = src[m.end():m.end() + 300]
            if re.search(r"\$" + v + r"\s*\[\s*0\s*\]|\b(?:reset|end|array_key_first|array_key_last)\s*\(\s*\$" + v, win):
                ctx.report("GS106", m.start(), conf="high")
        return
    for p in pats:
        for m in re.finditer(p, src):
            args = ctx.call_args(m.end() - 1)
            end = m.end() + len(args) + 1
            after = src[end:end + 60]
            if re.match(r"\s*(?:\[\s*0\s*\]|\.\s*(?:at\s*\(\s*-?\d+\s*\)|pop\s*\(\s*\)|shift\s*\(\s*\)|"
                        r"slice\s*\(\s*0\s*,\s*[1-5]\s*\)|slice\s*\(\s*-1\s*\)))", after):
                ctx.report("GS106", m.start(), conf="high")
                continue
            # const ranked = xs.toSorted(...); … ranked[0]
            stmt_start = max(src.rfind(";", 0, m.start()), src.rfind("{", 0, m.start()), src.rfind("\n", 0, m.start()))
            am = re.search(r"(?:const|let|var)\s+([\w$]+)\s*(?::[^=]+)?=\s*[^=]*$", src[stmt_start + 1:m.start()])
            if not am:
                continue
            v = am.group(1)
            fn = ctx.index.function(m.start())
            limit = fn.end if fn else len(src)
            rest = src[end:limit]
            uses = re.findall(r"(?<![\w$.])" + re.escape(v) + r"\b(\s*\[[^\]]*\]|\s*\.\s*\w+)?", rest)
            if not uses:
                continue
            ok = all(re.match(r"\s*(?:\[\s*0\s*\]|\[\s*" + re.escape(v) + r"\.length\s*-\s*1\s*\]|\.\s*at\b)", u or "x")
                     for u in uses)
            if ok:
                ctx.report("GS106", m.start(), conf="high")


@detector("GS106", ("python",))
def gs106_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Call) and \
                dotted(node.value.func) in ("sorted",):
            sl = node.slice
            if isinstance(sl, ast.Constant) and sl.value in (0, -1):
                ctx.report("GS106", idx.off(node), conf="high")  # type: ignore[attr-defined]
            elif isinstance(sl, ast.UnaryOp) and isinstance(sl.op, ast.USub) and isinstance(sl.operand, ast.Constant) \
                    and sl.operand.value == 1:
                ctx.report("GS106", idx.off(node), conf="high")  # type: ignore[attr-defined]
            elif isinstance(sl, ast.Slice) and sl.lower is None and isinstance(sl.upper, ast.Constant) and \
                    isinstance(sl.upper.value, int) and sl.upper.value <= 10 and sl.step is None:
                ctx.report("GS106", idx.off(node), conf="medium",  # type: ignore[attr-defined]
                           fix="heapq.nsmallest(k, …) / heapq.nlargest(k, …) : O(n log k)")
    # x.sort(); return x[0]
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        for i, st in enumerate(body):
            if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and isinstance(st.value.func, ast.Attribute) \
                    and st.value.func.attr == "sort" and isinstance(st.value.func.value, ast.Name):
                v = st.value.func.value.id
                rest = body[i + 1:i + 4]
                uses = [n for s in rest for n in ast.walk(s) if isinstance(n, ast.Name) and n.id == v]
                subs = [n for s in rest for n in ast.walk(s) if isinstance(n, ast.Subscript) and
                        isinstance(n.value, ast.Name) and n.value.id == v and isinstance(n.slice, (ast.Constant, ast.UnaryOp))]
                if subs and len(uses) == len(subs):
                    ctx.report("GS106", idx.off(st), conf="high")  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------------------------------------
# GS107 - useless enumeration / materialisation (C#, Java)
# ---------------------------------------------------------------------------------------------------------
@detector("GS107", ("csharp", "java"))
def gs107(ctx: FileContext) -> None:
    src = ctx.masked
    if ctx.lang == "csharp":
        for m in re.finditer(r"\.\s*(?:Count|LongCount)\s*\(\s*\)\s*(?:>\s*0|!=\s*0|>=\s*1|==\s*0|<\s*1|<=\s*0)\b|"
                             r"\b0\s*(?:<|!=|==)\s*[\w.]+\.\s*Count\s*\(\s*\)", src):
            ctx.report("GS107", m.start(), conf="high", op="Count() comparé à 0 → Any()")
        for m in re.finditer(r"\.\s*(?:ToList|ToArray)\s*\(\s*\)\s*\.\s*(?:Count\s*\(\s*\)|Length\b|Count\b)", src):
            ctx.report("GS107", m.start(), conf="high", op="ToList()/ToArray() juste pour compter")
        for m in re.finditer(r"\.\s*(?:ToList|ToArray)\s*\(\s*\)", src):
            loops = ctx.loops(m.start())
            if not loops:
                continue
            stmt = ctx.statement(m.start())
            if re.search(r"\b(?:context|_context|db|_db|ctx)\.", stmt):
                continue
            recv = receiver_before(src, m.start())
            base = first_ident(recv)
            if base and base not in loops[0].loop_vars and not re.search(r"\b" + re.escape(base) + r"\b",
                                                                          src[loops[0].start:m.start()].split(stmt)[0]
                                                                          if stmt else "") and \
                    not any(base == v for lp in loops for v in lp.loop_vars):
                ctx.report("GS107", m.start(), conf="medium", op="matérialisation répétée dans la boucle")
        _cs_multiple_enumeration(ctx)
    else:
        for m in re.finditer(r"\.\s*count\s*\(\s*\)\s*(?:>\s*0|!=\s*0|>=\s*1|==\s*0|<\s*1)", src):
            ctx.report("GS107", m.start(), conf="high", op="count() comparé à 0 → anyMatch()/isEmpty()")
        for m in re.finditer(r"\.\s*collect\s*\(\s*Collectors\.toList\s*\(\s*\)\s*\)\s*\.\s*size\s*\(\s*\)|"
                             r"\.\s*toList\s*\(\s*\)\s*\.\s*size\s*\(\s*\)", src):
            ctx.report("GS107", m.start(), conf="high", op="collect(toList()).size() → count()")


_LINQ_CONSUME = r"(?:Count|LongCount|Sum|Max|Min|Average|Any|All|First|FirstOrDefault|Last|LastOrDefault|Single|" \
                r"SingleOrDefault|ToList|ToArray|ToDictionary|Aggregate|DefaultIfEmpty|Contains|ElementAt|Skip|Take|" \
                r"Where|Select|OrderBy|OrderByDescending|GroupBy|Distinct|Zip|Concat|SequenceEqual|MaxBy|MinBy)"


def _cs_multiple_enumeration(ctx: FileContext) -> None:
    """A lazy ``IEnumerable`` (method returning IEnumerable / LINQ query) enumerated twice or more."""
    src = ctx.masked
    lazy_methods = set(re.findall(r"\bIEnumerable\s*<[^>]+>\s+(\w+)\s*\(", src))
    for m in re.finditer(r"\b(?:var|IEnumerable\s*<[^>]+>)\s+(\w+)\s*=\s*([^;]+);", src):
        name, init = m.group(1), m.group(2)
        lazy = False
        cm = re.match(r"\s*(?:\w+\.)?(\w+)\s*\(", init)
        materialized = re.search(r"\.\s*(?:ToList|ToArray|ToDictionary|ToHashSet|ToLookup|ToListAsync|ToArrayAsync)"
                                 r"\s*\(\s*\)\s*$", init.strip())
        if cm and cm.group(1) in lazy_methods and not materialized:
            lazy = True
        if re.search(r"\.\s*(?:Where|Select|SelectMany|OrderBy|OrderByDescending|Skip|Take|Distinct|Concat)\s*\(",
                     init) and not re.search(r"\.\s*(?:ToList|ToArray|ToDictionary|ToHashSet|Count|Sum|First\w*|"
                                             r"Single\w*|Any|All|Max|Min|AsNoTracking|ToListAsync)\s*\(\s*[^)]*\)\s*$",
                                             init.strip()):
            lazy = True
            if re.search(r"\b(?:context|_context|db|_db|ctx)\.", init):
                lazy = False
        if not lazy:
            continue
        fn = ctx.index.function(m.start())
        end = fn.end if fn else len(src)
        uses = []
        for u in re.finditer(r"\bin\s+" + re.escape(name) + r"\s*\)|(?<![\w.])" + re.escape(name) +
                             r"\s*\.\s*" + _LINQ_CONSUME + r"\s*\(", src[m.end():end]):
            uses.append(m.end() + u.start())
        in_loop_use = any(ctx.in_loop(u) and not ctx.in_loop(m.start()) for u in uses)
        if len(uses) >= 2 or in_loop_use:
            at = uses[1] if len(uses) >= 2 else uses[0]
            ctx.report("GS107", at, conf="high" if len(uses) >= 2 else "medium",
                       op=f"« {name} » (IEnumerable paresseux) énuméré plusieurs fois")


# ---------------------------------------------------------------------------------------------------------
# GS108 - exceptions as control flow in a loop
# ---------------------------------------------------------------------------------------------------------
_PARSE = {
    "java": r"\b(?:Integer\.parseInt|Integer\.valueOf|Long\.parseLong|Long\.valueOf|Double\.parseDouble|"
            r"Double\.valueOf|Float\.parseFloat|Short\.parseShort|Byte\.parseByte|new\s+BigDecimal|new\s+BigInteger|"
            r"LocalDate\.parse|LocalDateTime\.parse|Instant\.parse|UUID\.fromString)\s*\(",
    "csharp": r"\b(?:int|long|short|byte|double|float|decimal|uint|ulong|Int16|Int32|Int64|Double|Decimal|Single|"
              r"DateTime|DateTimeOffset|Guid|TimeSpan|Enum)\.Parse\s*[<(]|\bConvert\.To(?:Int16|Int32|Int64|Double|"
              r"Decimal|DateTime|Byte|Single)\s*\(",
}
_CATCH = {"java": r"catch\s*\(\s*(?:final\s+)?[\w.|\s]*(?:NumberFormatException|DateTimeParseException|"
                  r"IllegalArgumentException|RuntimeException|Exception)\b",
          "csharp": r"catch(?:\s*\(\s*[\w.]*(?:FormatException|OverflowException|ArgumentException|Exception)\b|\s*\{)"}


@detector("GS108", ("java", "csharp"))
def gs108(ctx: FileContext) -> None:
    idx = ctx.index
    for m in re.finditer(_PARSE[ctx.lang], ctx.masked):
        off = m.start()
        if not ctx.in_loop(off):
            continue
        try_block = None
        for r in idx.chain(off):
            if r.kind in ("func", "lambda") or r.is_loop:
                break
            if r.kind == "block" and re.match(r"^(?:\}\s*)?try\b", r.head):
                try_block = r
                break
        if try_block is None:
            continue
        after = ctx.masked[try_block.end + 1:try_block.end + 200]
        if re.match(r"\s*" + _CATCH[ctx.lang], after):
            ctx.report("GS108", off, conf="high")


@detector("GS108", ("python",))
def gs108_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    for node in ast.walk(tree):
        if not isinstance(node, ast.Try) or not node.handlers:
            continue
        off = idx.off(node)  # type: ignore[attr-defined]
        if not idx.loops(off):
            continue
        caught = " ".join(dotted(h.type) if h.type is not None else "" for h in node.handlers)
        if not re.search(r"ValueError|InvalidOperation|JSONDecodeError|TypeError", caught):
            continue
        for st in node.body[:2]:
            for c in ast.walk(st):
                if isinstance(c, ast.Call) and dotted(c.func) in ("int", "float", "Decimal", "decimal.Decimal",
                                                                   "datetime.strptime", "json.loads",
                                                                   "datetime.fromisoformat", "date.fromisoformat"):
                    ctx.report("GS108", idx.off(c), conf="medium")  # type: ignore[attr-defined]
                    break


# ---------------------------------------------------------------------------------------------------------
# GS109 - boxing in hot loops
# ---------------------------------------------------------------------------------------------------------
@detector("GS109", ("java", "csharp"))
def gs109(ctx: FileContext) -> None:
    src = ctx.masked
    if ctx.lang == "java":
        boxed = {m.group(1): m.start() for m in
                 re.finditer(r"\b(?:Integer|Long|Double|Float|Short|Byte|Character)\s+(\w+)\s*=", src)}
        for name in boxed:
            for m in re.finditer(r"(?<![\w.])" + re.escape(name) + r"\s*(?:\+=|-=|\*=|\+\+|--|=\s*" + re.escape(name) +
                                 r"\s*[-+*/])", src):
                if ctx.in_loop(m.start()):
                    ctx.report("GS109", m.start(), conf="high")
    else:
        boxed = set(re.findall(r"\b(\w+)\s*=\s*new\s+(?:System\.Collections\.)?(?:ArrayList|Hashtable|Stack|Queue|"
                               r"List\s*<\s*object\s*>|Dictionary\s*<[^>]*\bobject\s*>)\s*\(", src))
        boxed |= set(re.findall(r"\b(?:ArrayList|Hashtable)\s+(\w+)\s*[=;]", src))
        for name in boxed:
            for m in re.finditer(r"(?<![\w.])" + re.escape(name) + r"\s*\.\s*(?:Add|Push|Enqueue|Insert)\s*\(", src):
                if ctx.in_loop(m.start()):
                    ctx.report("GS109", m.start(), conf="high")


# ---------------------------------------------------------------------------------------------------------
# GS110 - expensive object instantiated in a loop
# ---------------------------------------------------------------------------------------------------------
call_rule("GS110", ("java",),
          r"\bnew\s+(?:java\.text\.)?(?:SimpleDateFormat|DecimalFormat|ObjectMapper|Gson|GsonBuilder|Random|"
          r"SecureRandom|XmlMapper|JsonMapper|Yaml)\s*\(|\bDateTimeFormatter\.ofPattern\s*\(|"
          r"\bMessageDigest\.getInstance\s*\(|\bCipher\.getInstance\s*\(|\bMac\.getInstance\s*\(|"
          r"\b(?:DocumentBuilderFactory|XPathFactory|TransformerFactory|JAXBContext|SAXParserFactory)\.newInstance\s*\(|"
          r"\bNumberFormat\.get\w*Instance\s*\(|\bValidation\.buildDefaultValidatorFactory\s*\(")
call_rule("GS110", ("csharp",),
          r"\bnew\s+(?:System\.Text\.Json\.)?(?:JsonSerializerOptions|Random|XmlSerializer|CultureInfo|"
          r"DataContractSerializer|DataContractJsonSerializer|JsonSerializerSettings|XmlDocument|NumberFormatInfo)\b|"
          r"\b(?:SHA256|SHA1|SHA384|SHA512|MD5|Aes|RandomNumberGenerator|HMACSHA256)\.Create\s*\(|"
          r"\bCultureInfo\.(?:GetCultureInfo|CreateSpecificCulture)\s*\(|\bEncoding\.GetEncoding\s*\(")
call_rule("GS110", JS,
          r"\bnew\s+Intl\.(?:NumberFormat|DateTimeFormat|Collator|PluralRules|RelativeTimeFormat|ListFormat|"
          r"Segmenter|DisplayNames)\s*\(|\bnew\s+(?:TextEncoder|TextDecoder|DOMParser|XMLSerializer)\s*\(",
          needles=("new ",))
call_rule("GS110", JS, r"\.\s*toLocale(?:String|DateString|TimeString)\s*\(\s*[\w'\"`]", conf="medium",
          needles=("toLocale",))
call_rule("GS110", ("python",),
          r"(?<![\w.])(?:decimal\.)?Context\s*\(|\brandom\.Random\s*\(|\b(?:jinja2\.)?Template\s*\(|"
          r"\bjson\.JSON(?:En|De)coder\s*\(|\bssl\.create_default_context\s*\(|\bFaker\s*\(|\bstruct\.Struct\s*\(|"
          r"\bcsv\.Sniffer\s*\(|\bstring\.Template\s*\(|\bxml\.etree\.ElementTree\.XMLParser\s*\(|\bEnvironment\s*\(")
call_rule("GS110", ("go",), r"\brand\.New\s*\(|\btime\.LoadLocation\s*\(|\btemplate\.(?:New|ParseFiles|ParseGlob|"
                            r"Must)\s*\(|\bx509\.SystemCertPool\s*\(", needles=("rand.", "time.", "template.", "x509"))
call_rule("GS110", ("php",), r"\bnew\s+\\?(?:NumberFormatter|IntlDateFormatter|DateTimeZone|Collator|"
                             r"\\?Twig\\Environment)\s*\(", needles=("new",))


# ---------------------------------------------------------------------------------------------------------
# GS111 - redundant recursion without memoisation
# ---------------------------------------------------------------------------------------------------------
@detector("GS111", ("python",))
def gs111_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        decos = " ".join(dotted(d.func if isinstance(d, ast.Call) else d) for d in fn.decorator_list)
        if re.search(r"cache|memo", decos):
            continue
        params = {a.arg for a in fn.args.args}
        calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call) and
                 ((isinstance(c.func, ast.Name) and c.func.id == fn.name) or
                  (isinstance(c.func, ast.Attribute) and c.func.attr == fn.name and
                   isinstance(c.func.value, ast.Name) and c.func.value.id in ("self", "cls")))]
        if len(calls) < 2:
            continue
        names_used = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
        if any(re.search(r"memo|cache|seen|table|dp", n, re.I) for n in names_used - {fn.name}):
            continue
        arith = [c for c in calls if any(isinstance(a, ast.BinOp) and isinstance(a.op, (ast.Sub, ast.Add)) and
                                         {n.id for n in ast.walk(a) if isinstance(n, ast.Name)} & params
                                         for a in c.args)]
        if len(arith) >= 2:
            ctx.report("GS111", idx.off(arith[0]), conf="high")  # type: ignore[attr-defined]


@detector("GS111", BRACE)
def gs111_brace(ctx: FileContext) -> None:
    for r in ctx.index.iter_regions(("func",)):
        if not r.name or len(r.name) < 2:
            continue
        body = ctx.index.body(r)
        if re.search(r"(?i)memo|cache|\bdp\b|seen", body):
            continue
        calls = [m for m in re.finditer(r"(?<![\w$])(?:this\.|self::|\$this->)?" + re.escape(r.name) + r"\s*\(", body)]
        arith = []
        for m in calls:
            args = ctx.call_args(r.start + m.end() - 1)
            if re.search(r"[\w\]]\s*[-+]\s*\d", args):
                arith.append(m)
        if len(arith) >= 2:
            ctx.report("GS111", r.start + arith[0].start(), conf="high")


# ---------------------------------------------------------------------------------------------------------
# GS113 - deep copy by serialisation
# ---------------------------------------------------------------------------------------------------------
call_rule("GS113", JS, r"\bJSON\.parse\s*\(\s*JSON\.stringify\s*\(", where="any", needles=("JSON.parse",),
          guard=lambda ctx, m: "high" if ctx.in_loop(m.start()) else "medium",
          message="Copie profonde par sérialisation (JSON.parse(JSON.stringify())) : sérialise puis reparse tout "
                  "l'objet (CPU + mémoire)")
call_rule("GS113", ("python",), r"\b(?:json\.loads\s*\(\s*json\.dumps|pickle\.loads\s*\(\s*pickle\.dumps)\s*\(",
          where="any", guard=lambda ctx, m: "high" if ctx.in_loop(m.start()) else "medium")
call_rule("GS113", ("python",), r"(?<![\w])(?:copy\.)?deepcopy\s*\(", where="loop", needles=("deepcopy",),
          message="deepcopy dans une boucle : copie récursive complète de l'objet à chaque itération")


# ---------------------------------------------------------------------------------------------------------
# GS114 - accumulation by copy
# ---------------------------------------------------------------------------------------------------------
def _fixed_object_keys(ctx: FileContext, name: str) -> bool:
    # A variable initialized to {} and only reset or extended with literal keys has bounded size.
    # Decline complex writes so computed keys and additional spreads still get checked.
    ref = r"(?<![\w$.])" + re.escape(name) + r"(?![\w$])"
    writes = list(re.finditer(ref + r"\s*(?::\s*[\w.]+)?\s*=(?!=|>)\s*", ctx.masked))
    if not writes or not re.search(r"\b(?:let|var)\s+$", ctx.masked[max(0, writes[0].start() - 12):writes[0].start()]):
        return False
    if re.search(ref + r"\s*(?:\[|\.[\w$]+\s*[+\-*/?]*=(?!=)|\+=|\+\+|--)", ctx.masked):
        return False
    if re.search(r"(?:(?<![=!<>])=(?!=|>)|\b[\w$.]+\s*\()\s*" + ref, ctx.masked):
        return False  # The object may be aliased or passed to a mutator.
    for pos, write in enumerate(writes):
        if ctx.masked[write.end():write.end() + 1] != "{":
            return False
        props = ctx.call_args(write.end())
        tail = ctx.masked[write.end() + len(props) + 1:]
        if not re.match(r"\}[ \t]*(?:[;}\n]|$)", tail):
            return False
        if props.strip() and (pos == 0 or not re.fullmatch(
            r"\s*\.\.\.\s*" + re.escape(name) + r"\s*,\s*[A-Za-z_$][\w$]*\s*:\s*[^,]+,?\s*", props
        )):
            return False
    return True


@detector("GS114", JS + ("php",))
def gs114_brace(ctx: FileContext) -> None:
    src = ctx.masked
    if ctx.lang == "php":
        for m in re.finditer(r"\$(\w+)\s*=\s*(?:array_merge\s*\(\s*\$(\w+)\b|\[\s*\.\.\.\s*\$(\w+)\b)", src):
            if (m.group(2) or m.group(3)) == m.group(1) and ctx.in_loop(m.start()):
                ctx.report("GS114", m.start(), conf="high", op="array_merge")
        return
    for m in re.finditer(r"(?<![\w$.])([\w$]+)\s*=\s*(?:\[\s*\.\.\.\s*([\w$]+)\b|\{\s*\.\.\.\s*([\w$]+)\b|"
                         r"([\w$]+)\s*\.\s*concat\s*\()", src):
        name = m.group(1)
        if name in (m.group(2), m.group(3), m.group(4)) and ctx.in_loop(m.start()):
            if m.group(3) and _fixed_object_keys(ctx, name):
                continue
            ctx.report("GS114", m.start(), conf="high", op="spread/concat")
    # reduce((acc, x) => [...acc, x]) / ({...acc, k: v}) / acc.concat(x)
    for r in ctx.index.iter_regions(("iter",)):
        if not r.name.endswith(("reduce", "reduceRight")) or not r.loop_vars:
            continue
        acc = r.loop_vars[0]
        body = ctx.index.body(r)
        mm = re.search(r"(?:=>\s*\(?\s*|return\s+)(?:\[\s*\.\.\.\s*" + re.escape(acc) + r"\b|\{\s*\.\.\.\s*" +
                       re.escape(acc) + r"\b|" + re.escape(acc) + r"\s*\.\s*concat\s*\()", body)
        if mm:
            ctx.report("GS114", r.start + mm.start() + (mm.group(0).find("return") if "return" in mm.group(0) else 0),
                       conf="high", op="spread/concat dans reduce")


@detector("GS114", ("python",))
def gs114_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    st = ScopeTypes(tree)
    for node, fn in walk_with_func(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "sum" and \
                len(node.args) == 2 and isinstance(node.args[1], (ast.List, ast.Tuple)):
            ctx.report("GS114", idx.off(node), conf="high", op="sum(listes, [])")  # type: ignore[attr-defined]
            continue
        target = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target = node.targets[0].id
            v = node.value
            hit = False
            if isinstance(v, ast.BinOp) and isinstance(v.op, (ast.Add, ast.BitOr)) and isinstance(v.left, ast.Name) \
                    and v.left.id == target and (isinstance(v.right, (ast.List, ast.Tuple, ast.Dict, ast.ListComp))
                                                 or kind_of_expr(v.right) in ("list", "tuple", "dict")
                                                 or st.kind(target, fn) in ("list", "tuple")):
                hit = True
            elif isinstance(v, (ast.List, ast.Tuple)) and v.elts and isinstance(v.elts[0], ast.Starred) and \
                    isinstance(v.elts[0].value, ast.Name) and v.elts[0].value.id == target:
                hit = True
            elif isinstance(v, ast.Dict) and v.keys and v.keys[0] is None and isinstance(v.values[0], ast.Name) and \
                    v.values[0].id == target:
                hit = True
            if hit and idx.loops(idx.off(node)):  # type: ignore[attr-defined]
                ctx.report("GS114", idx.off(node), conf="high", op=f"{target} = {target} + …")  # type: ignore[attr-defined]
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add) and isinstance(node.target, ast.Name):
            if st.kind(node.target.id, fn) == "tuple" and idx.loops(idx.off(node)):  # type: ignore[attr-defined]
                ctx.report("GS114", idx.off(node), conf="high", op="tuple += (…)")  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------------------------------------
# GS115 - removing/inserting at the head of a list in a loop
# ---------------------------------------------------------------------------------------------------------
def _not_deque(ctx: FileContext, m: re.Match[str]) -> str | bool:
    recv = receiver_before(ctx.masked, m.start())
    name = last_ident(recv)
    if not name:
        return "medium"
    if re.search(r"(?i)deque|queue\b", name) and ctx.lang in ("java", "rust"):
        k = var_kind(ctx, name, m.start())
        if k != "list":
            return False
    nm = re.escape(name)
    decl = re.search(r"(?:\b(?:Deque|ArrayDeque|VecDeque|LinkedList|Queue|deque)\b[^;\n]*\b" + nm + r"\b|\b" + nm +
                     r"\s*=\s*(?:collections\.)?(?:deque|new\s+(?:ArrayDeque|LinkedList)|VecDeque::)|"
                     r"\b" + nm + r"\s*:\s*(?:Deque|VecDeque|deque))", ctx.masked)
    if decl:
        return False
    return "high"


call_rule("GS115", JS, r"\.\s*(?:shift\s*\(\s*\)|unshift\s*\(|splice\s*\(\s*0\s*,\s*1\s*\))",
          guard=_not_deque, needles=("shift", "splice"))
call_rule("GS115", ("python",), r"\.\s*(?:pop\s*\(\s*0\s*\)|insert\s*\(\s*0\s*,)", guard=_not_deque,
          needles=("pop(0", "insert(0", "pop( 0"))
call_rule("GS115", ("java",), r"\.\s*(?:remove\s*\(\s*0\s*\)|add\s*\(\s*0\s*,)", guard=_not_deque,
          needles=("remove(", "add("))
call_rule("GS115", ("csharp",), r"\.\s*(?:RemoveAt\s*\(\s*0\s*\)|Insert\s*\(\s*0\s*,)", guard=_not_deque,
          needles=("RemoveAt", "Insert"))
call_rule("GS115", ("rust",), r"\.\s*(?:remove\s*\(\s*0\s*\)|insert\s*\(\s*0\s*,)", guard=_not_deque,
          needles=("remove(", "insert("))
call_rule("GS115", ("php",), r"\barray_(?:shift|unshift)\s*\(", needles=("array_",))
call_rule("GS115", ("go",), r"\b(\w+)\s*=\s*append\s*\(\s*\[\]\w+\s*\{[^}]*\}\s*,\s*\1\s*\.\.\.", needles=("append",))
