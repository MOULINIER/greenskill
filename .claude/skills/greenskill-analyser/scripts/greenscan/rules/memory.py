"""Memory rules: GS201 (read whole file), GS202 (capacity), GS203 (useless materialisation),
GS204 (unbounded growth)."""
from __future__ import annotations

import ast
import re

from ..lexer import Region
from ..pyctx import dotted
from ..registry import FileContext, detector
from .common import C_FAMILY, JS, cpp_small_array, native_declaration

# ---------------------------------------------------------------------------------------------------------
# GS201 - whole file read into memory then split
# ---------------------------------------------------------------------------------------------------------
@detector("GS201", C_FAMILY)
def gs201_native(ctx: FileContext) -> None:
    src = ctx.masked
    if ctx.lang == "cpp":
        # Two stream iterators initialize a complete copy of the input.
        for m in re.finditer(r"\bstd\s*::\s*string\s+(\w+)\s*[({]\s*"
                             r"std\s*::\s*istreambuf_iterator\s*<\s*char\s*>\s*[({]", src):
            end_iterator = re.match(r"\s*(\w+)\s*[)}]\s*,\s*(?:std\s*::\s*istreambuf_iterator\s*<\s*char\s*>\s*"
                                    r"(?:\(\s*\)|\{\s*\})|\{\s*\})\s*[)}]\s*;", src[m.end():m.end() + 180])
            fn = ctx.index.function(m.start())
            if not end_iterator or fn is None:
                continue
            data, source = map(re.escape, (m[1], end_iterator[1]))
            rest = src[m.end() + end_iterator.end():fn.end]
            replay = re.search(r"\bstd\s*::\s*istringstream\s+(\w+)\s*[({]\s*" + data + r"\s*[)}]\s*;", rest)
            if not replay:
                continue
            stream = re.escape(replay[1])
            if (not re.search(r"\b" + data + r"\b", rest[:replay.start()] + rest[replay.end():])
                    and not re.search(r"\b" + source + r"\b", rest)
                    and re.search(r"\bstd\s*::\s*getline\s*\(\s*" + stream + r"\s*,", rest[replay.end():])):
                ctx.report("GS201", m.start(), conf="medium", op="copie via istreambuf_iterator avant getline")
    else:
        for m in re.finditer(r"\b(\w+)\s*=\s*ftell\s*\(\s*(\w+)\s*\)", src):
            size, stream = map(re.escape, m.groups())
            fn = ctx.index.function(m.start())
            if fn is None or not re.search(r"\bfseek\s*\(\s*" + stream + r"\s*,\s*0L?\s*,\s*SEEK_END\s*\)",
                                           src[fn.start:m.start()]):
                continue
            read = re.search(r"\bfread\s*\(\s*(\w+)\s*,\s*(?:1\s*,\s*(?:\(\s*size_t\s*\)\s*)?" + size +
                             r"|(?:\(\s*size_t\s*\)\s*)?" + size + r"\s*,\s*1)\s*,\s*" + stream + r"\s*\)",
                             src[m.end():fn.end])
            if read and re.search(r"\bstrtok(?:_r)?\s*\(\s*" + re.escape(read.group(1)) + r"\s*,",
                                  src[m.end() + read.end():fn.end]):
                ctx.report("GS201", m.end() + read.start(), op="ftell + fread + strtok")


@detector("GS201", JS + ("java", "csharp", "go", "rust", "php"))
def gs201_brace(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    if lang in JS:
        for m in re.finditer(r"\b(?:fs\.)?(?:readFileSync|readFile)\s*\(", src):
            args = ctx.call_args(m.end() - 1)
            end = m.end() + len(args) + 1
            after = src[end:end + 60]
            if re.match(r"\s*\)?\s*(?:\.\s*toString\s*\([^)]*\)\s*)?\.\s*split\s*\(", after):
                ctx.report("GS201", m.start(), conf="high", op="readFileSync(…).split()")
                continue
            vm = re.search(r"(?:const|let|var)\s+([\w$]+)\s*=\s*(?:await\s+)?[\w.]*$",
                           src[max(0, m.start() - 80):m.start()])
            if vm:
                v = vm.group(1)
                fn = ctx.index.function(m.start())
                rest = src[end:(fn.end if fn else len(src))]
                if re.search(r"(?<![\w$.])" + re.escape(v) + r"\s*(?:\.\s*toString\s*\([^)]*\)\s*)?\.\s*split\s*\(",
                             rest):
                    ctx.report("GS201", m.start(), conf="high", op="readFileSync(…) puis split()")
        return
    if lang == "java":
        for m in re.finditer(r"\bFiles\.readAllLines\s*\(|\bFiles\.readString\s*\([^;]*\)\s*\.\s*(?:split|lines)\s*\(",
                             src):
            ctx.report("GS201", m.start(), conf="high", op="Files.readAllLines/readString")
        return
    if lang == "csharp":
        for m in re.finditer(r"\bFile\.ReadAllLines(?:Async)?\s*\(|\bFile\.ReadAllText(?:Async)?\s*\([^;]*\)\s*\.\s*Split\s*\(",
                             src):
            ctx.report("GS201", m.start(), conf="high", op="File.ReadAllLines/ReadAllText().Split()")
        return
    if lang == "go":
        for m in re.finditer(r"\b(\w+)\s*,\s*\w+\s*:?=\s*(?:os|ioutil)\.ReadFile\s*\(|\b(\w+)\s*,\s*\w+\s*:?=\s*io\.ReadAll\s*\(",
                             src):
            v = m.group(1) or m.group(2)
            fn = ctx.index.function(m.start())
            rest = src[m.end():(fn.end if fn else len(src))]
            if re.search(r"\b(?:strings|bytes)\.(?:Split|Fields|SplitN)\s*\(\s*(?:string\s*\(\s*)?" + re.escape(v) + r"\b",
                         rest):
                ctx.report("GS201", m.start(), conf="high", op="os.ReadFile + strings.Split")
        return
    if lang == "rust":
        for m in re.finditer(r"\b(?:fs|std::fs)::read_to_string\s*\(", src):
            args = ctx.call_args(m.end() - 1)
            after = src[m.end() + len(args):m.end() + len(args) + 40]
            fn = ctx.index.function(m.start())
            if re.search(r"\.\s*lines\s*\(", after) or (fn and re.search(r"\.\s*lines\s*\(\s*\)", ctx.index.body(fn))):
                ctx.report("GS201", m.start(), conf="medium", op="read_to_string + lines()")
        return
    if lang == "php":
        for m in re.finditer(r"\bexplode\s*\(\s*[\"'][^\"']*[\"']\s*,\s*file_get_contents\s*\(|"
                             r"(?<![\w>$])file\s*\(\s*\$", src):
            ctx.report("GS201", m.start(), conf="high", op="file()/file_get_contents + explode")


@detector("GS201", ("python",))
def gs201_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    read_vars: dict[str, ast.AST] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and \
                isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute) and \
                node.value.func.attr in ("read", "read_text") and not node.value.args:
            read_vars[node.targets[0].id] = node
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        attr = node.func.attr
        recv = node.func.value
        if attr in ("splitlines", "split") and (attr == "splitlines" or (node.args and isinstance(node.args[0], ast.Constant)
                                                                          and node.args[0].value in ("\n", "\r\n"))):
            if isinstance(recv, ast.Call) and isinstance(recv.func, ast.Attribute) and \
                    recv.func.attr in ("read", "read_text") and not recv.args:
                ctx.report("GS201", idx.off(node), conf="high", op=".read().splitlines()")  # type: ignore[attr-defined]
            elif isinstance(recv, ast.Name) and recv.id in read_vars:
                ctx.report("GS201", idx.off(read_vars[recv.id]), conf="high",  # type: ignore[attr-defined]
                           op=".read() puis splitlines()")
        elif attr == "readlines" and not node.args:
            ctx.report("GS201", idx.off(node), conf="high", op=".readlines()")  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------------------------------------
# GS202 - growable collection without initial capacity although the size is known
# ---------------------------------------------------------------------------------------------------------
_GS202_DECL = {
    "java": r"\b(\w+)\s*=\s*new\s+(?:ArrayList|HashMap|HashSet|StringBuilder|ArrayDeque|LinkedHashMap)\s*<[^>]*>?\s*\(\s*\)",
    "csharp": r"\b(\w+)\s*=\s*new\s+(?:List|Dictionary|HashSet|StringBuilder|Queue|Stack)\s*(?:<[^()]*>)?\s*\(\s*\)",
    "go": r"\bvar\s+(\w+)\s+\[\][\w.*]+\s*$|\b(\w+)\s*:?=\s*(?:\[\][\w.*]+\s*\{\s*\}|make\s*\(\s*\[\][\w.*]+\s*,\s*0\s*\))",
    "rust": r"\blet\s+mut\s+(\w+)\s*(?::\s*[\w<>]+\s*)?=\s*(?:Vec::new\s*\(\s*\)|vec!\s*\[\s*\]|String::new\s*\(\s*\)|"
            r"HashMap::new\s*\(\s*\))",
    "cpp": r"\bstd\s*::\s*vector\s*<[^;{}()]+>\s+(\w+)\s*(?:\{\s*\})?\s*;",
}
_GS202_ADD = {"java": r"\.\s*(?:add|put|append)\s*\(", "csharp": r"\.\s*(?:Add|Append|Enqueue|Push)\s*\(",
              "go": r"=\s*append\s*\(", "rust": r"\.\s*(?:push|push_str|insert)\s*\(",
              "cpp": r"\.\s*(?:push_back|emplace_back)\s*\("}

_CPP_SIZED = r"\bstd\s*::\s*(?:(?:array|vector|deque|list|map|unordered_map|set|unordered_set|span)\s*<[^;{}()]+>|string\b)"


def _cpp_append_bound(ctx: FileContext, loop: Region, name: str) -> str | None:
    iterable = loop.iterable
    if ";" not in loop.head:
        if not re.fullmatch(r"\w+(?:\.\w+)*", iterable):
            return None
        if re.fullmatch(r"\w+", iterable):
            if cpp_small_array(ctx, iterable, loop.head_start):
                return None
            if native_declaration(ctx, iterable, _CPP_SIZED, loop.head_start):
                return "medium"
        return "low"
    counter = re.escape(loop.loop_vars[0])
    counted = re.fullmatch(r"for\s*\([^;]+?\b" + counter + r"\s*=\s*0\s*;\s*" + counter +
                           r"\s*<\s*(.+?)\s*;\s*(?:\+\+\s*" + counter + "|" + counter + r"\s*\+\+)\s*\)", loop.head)
    body = ctx.index.body(loop)
    if not counted or re.search(r"(?:\+\+|--)\s*\b" + counter + r"\b|\b" + counter +
                                r"\s*(?:\+\+|--|[+*/%&|^-]=|=(?!=))", body):
        return None
    bound = counted[1]
    if re.fullmatch(r"[0-9][0-9']*[uUlL]*", bound):
        digits = bound.replace("'", "").rstrip("uUlL")
        # Avoid suggesting reserve for tiny loops or interpreting an octal constant as decimal.
        return "medium" if not digits.startswith("0") and len(digits) >= 2 else None
    size = re.fullmatch(r"(\w+(?:\s*\.\s*\w+)*)\s*\.\s*size\s*\(\s*\)", bound)
    if size and re.sub(r"\s+", "", size[1]) != name:
        receiver = r"\s*\.\s*".join(map(re.escape, re.split(r"\s*\.\s*", size[1])))
        mentions = re.compile(r"\b" + receiver + r"\b")
        # Indexing can touch elements, but does not change the container's cardinality.
        remainder = re.sub(mentions.pattern + r"\s*\[\s*" + counter + r"\s*\]", "", body)
        if not mentions.search(remainder):
            return "medium"
    return "low" if re.fullmatch(r"[A-Za-z_]\w*", bound) else None


@detector("GS202", ("java", "csharp", "go", "rust", "cpp"))
def gs202(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    idx = ctx.index
    for m in re.finditer(_GS202_DECL[lang], src, re.M):
        name = next(g for g in m.groups() if g)
        fn = idx.function(m.start())
        if idx.loops(m.start()):
            continue
        end = fn.end if fn else len(src)
        add_re = re.compile(r"(?<![\w.])" + re.escape(name) + r"\s*" + (_GS202_ADD[lang] if lang != "go" else
                                                                        r"=\s*append\s*\(\s*" + re.escape(name) + r"\b"))
        am = add_re.search(src, m.end(), end)
        if not am:
            continue
        loops = idx.loops(am.start())
        if not loops:
            continue
        lp = loops[-1]  # outermost loop in this function
        if lp.start < m.start() or lp.infinite or not lp.iterable or lp.extra.get("filtered"):
            continue
        if lang in ("java", "csharp", "rust", "cpp") and not lp.loop_vars:
            continue
        confidence = "high" if lang == "go" else "medium"
        if lang == "cpp":
            if len(loops) != 1 or fn is None or idx.function(am.start()) is not fn:
                continue
            if re.search(r"\b" + re.escape(name) + r"\s*\.\s*(?:reserve|resize|swap)\s*\(", src[m.end():am.start()]):
                continue
            body = idx.body(lp)
            if re.search(r"\b(?:break|continue|return|goto|throw)\b", body):
                continue
            start = max(lp.start - 1, *(src.rfind(c, lp.start, am.start()) for c in ";{}"))
            if src[start + 1:am.start()].strip():
                continue  # includes unbraced if/else before the append
            confidence = _cpp_append_bound(ctx, lp, name)
            if confidence is None:
                continue
            if add_re.search(src, am.end(), end):
                confidence = "low"
        # unconditional append: no if/else/switch/continue between loop and append
        conditional = False
        for r in idx.chain(am.start()):
            if r is lp:
                break
            if r.kind == "block" and re.match(r"^(?:\}\s*)?(?:if|else|switch|case|match|select)\b", r.head):
                conditional = True
        if conditional or re.search(r"\b(?:continue|break|return)\b", src[lp.start:am.start()]):
            continue
        if re.match(r"\s*(?:while|for\s*\(\s*;)", lp.head) or lp.head.startswith("while"):
            continue
        at = am.start() if lang == "go" else m.start()
        if lang == "cpp" and confidence == "low":
            ctx.report("GS202", at, conf=confidence, ctx_off=am.start(),
                       message="Vector alimenté en boucle : réserve à envisager si le nombre d'ajouts est connu",
                       fix="Mesurer les réallocations et réserver une capacité basée sur un cardinal vérifié.")
        else:
            ctx.report("GS202", at, conf=confidence, ctx_off=am.start())


# ---------------------------------------------------------------------------------------------------------
# GS203 - useless materialisation
# ---------------------------------------------------------------------------------------------------------
@detector("GS203", ("python",))
def gs203_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1 and not node.keywords:
            arg = node.args[0]
            fn = node.func.id
            if fn in ("sum", "any", "all", "max", "min", "set", "frozenset", "tuple") and isinstance(arg, ast.ListComp):
                ctx.report("GS203", idx.off(node), conf="high",  # type: ignore[attr-defined]
                           op=f"{fn}([… for …]) → générateur")
            elif fn == "len" and isinstance(arg, ast.ListComp):
                ctx.report("GS203", idx.off(node), conf="medium", op="len([…]) → sum(1 for …)")  # type: ignore[attr-defined]
            elif fn == "len" and isinstance(arg, ast.Call) and dotted(arg.func) == "list":
                ctx.report("GS203", idx.off(node), conf="medium", op="len(list(…))")  # type: ignore[attr-defined]
        if isinstance(node, ast.For) and isinstance(node.iter, ast.Call) and dotted(node.iter.func) == "list" and \
                node.iter.args and isinstance(node.iter.args[0], (ast.GeneratorExp, ast.Call)) and \
                isinstance(node.iter.args[0], ast.GeneratorExp) or (
                isinstance(node, ast.For) and isinstance(node.iter, ast.Call) and dotted(node.iter.func) == "list" and
                node.iter.args and isinstance(node.iter.args[0], ast.Call) and
                dotted(node.iter.args[0].func) in ("range", "map", "filter", "zip", "enumerate")):
            ctx.report("GS203", idx.off(node.iter), conf="medium", op="for … in list(…)")  # type: ignore[attr-defined]


@detector("GS203", ("csharp", "java") + JS)
def gs203_brace(ctx: FileContext) -> None:
    src = ctx.masked
    idx = ctx.index
    if ctx.lang == "csharp":
        for m in re.finditer(r"\b(?:var|List<[^>]+>|[\w<>\[\]]+)\s+(\w+)\s*=\s*([^;]+?)\.\s*(ToList|ToArray)\s*\(\s*\)\s*;",
                             src):
            name, chain = m.group(1), m.group(2)
            if re.search(r"\b(?:context|_context|db|_db|ctx|dbContext)\.", chain) or "await" in chain:
                continue
            if not re.search(r"\.\s*(?:Where|Select|SelectMany|OrderBy|OrderByDescending|Distinct|Skip|Take|Concat|"
                             r"Zip|Cast|OfType)\s*\(", chain):
                continue
            fn = idx.function(m.start())
            rest = src[m.end():(fn.end if fn else len(src))]
            uses = re.findall(r"(?<![\w.])" + re.escape(name) + r"\b(\s*\.\s*\w+|\s*\[|\s*\))?", rest)
            fe = re.search(r"\bin\s+" + re.escape(name) + r"\s*\)", rest)
            if len(uses) == 1 and fe:
                fe_off = m.end() + fe.start()
                decl_loops = {id(r) for r in ctx.loops(m.start())}
                if any(id(r) not in decl_loops for r in ctx.loops(fe_off)) or idx.function(fe_off) is not fn:
                    continue  # the materialised sequence is re-iterated by an enclosing loop
                at = src.find(".", m.end(2) - 1, m.end()) if False else m.start(3) - 1
                ctx.report("GS203", at, conf="high", op=f".{m.group(3)}() avant un unique foreach")
        for m in re.finditer(r"\bin\s+([\w.]+(?:\([^()]*\))?)\s*\.\s*(?:ToList|ToArray)\s*\(\s*\)\s*\)", src):
            if not re.search(r"\b(?:context|_context|db|_db|ctx)\.", m.group(1)):
                ctx.report("GS203", m.start(), conf="medium", op="foreach sur .ToList()")
    elif ctx.lang == "java":
        for m in re.finditer(r"\.\s*collect\s*\(\s*Collectors\.toList\s*\(\s*\)\s*\)\s*\.\s*(?:stream|forEach)\s*\(|"
                             r"\.\s*toList\s*\(\s*\)\s*\.\s*(?:stream|forEach)\s*\(", src):
            ctx.report("GS203", m.start(), conf="high", op="collect(toList()) puis stream()/forEach")
    else:
        for m in re.finditer(r"(?:\[\s*\.\.\.\s*[\w$.()]+\s*\]|\bArray\.from\s*\(\s*[\w$.()]+\s*\))\s*\.\s*forEach\s*\(",
                             src):
            ctx.report("GS203", m.start(), conf="medium", op="copie en tableau juste pour itérer")
        for m in re.finditer(r"\.\s*filter\s*\(", src):
            args = ctx.call_args(m.end() - 1)
            end = m.end() + len(args) + 1
            after = src[end:end + 30]
            if re.match(r"\s*\.\s*length\s*(?:>|>=|!==|===|!=|==)\s*[01]\b|\s*\[\s*0\s*\]", after):
                ctx.report("GS203", m.start(), conf="medium", op="filter(…).length/[0] → some()/find()")


# ---------------------------------------------------------------------------------------------------------
# GS204 - unbounded growth (module-level cache without eviction, listeners never removed)
# ---------------------------------------------------------------------------------------------------------
_CACHEY = re.compile(r"(?i)cache|memo|seen|history|events?$|buffer|store|sessions|samples|readings|requests|visits|"
                     r"registry|log$|logs$|pending|queue")


@detector("GS204", ("python",))
def gs204_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if not isinstance(tree, ast.Module):
        return
    idx = ctx.index
    globals_: dict[str, ast.AST] = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and isinstance(n.value, (ast.Dict, ast.List, ast.Set)) or (
                isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and
                dotted(n.value.func).split(".")[-1] in ("dict", "list", "set", "defaultdict", "OrderedDict", "deque")
                and not any(k.arg == "maxlen" for k in n.value.keywords) and
                not (dotted(n.value.func).endswith("deque") and len(n.value.args) > 1)):
            for t in n.targets:
                if isinstance(t, ast.Name) and _CACHEY.search(t.id):
                    globals_[t.id] = n
    if not globals_:
        return
    shrink = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) \
                and node.func.attr in ("pop", "popitem", "clear", "remove", "popleft", "discard"):
            shrink.add(node.func.value.id)
        elif isinstance(node, ast.Delete):
            for t in node.targets:
                base = t.value if isinstance(t, ast.Subscript) else t
                if isinstance(base, ast.Name):
                    shrink.add(base.id)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "len" and node.args and \
                isinstance(node.args[0], ast.Name):
            shrink.add(node.args[0].id)
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for node in ast.walk(fn):
            name = None
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                        name = t.value.id
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and \
                    isinstance(node.func.value, ast.Name) and node.func.attr in ("append", "add", "setdefault", "update",
                                                                                   "extend"):
                name = node.func.value.id
            if name and name in globals_ and name not in shrink:
                ctx.report("GS204", idx.off(node), conf="medium", detection="heuristic",  # type: ignore[attr-defined]
                           op=f"« {name} » global sans éviction")
                shrink.add(name)  # one finding per structure


@detector("GS204", JS + ("java", "csharp", "go"))
def gs204_brace(ctx: FileContext) -> None:
    src = ctx.masked
    idx = ctx.index
    decl = {
        "javascript": r"^(?:export\s+)?(?:const|let|var)\s+([\w$]+)\s*=\s*(?:new\s+(?:Map|Set)\s*\(\s*\)|\{\s*\}|\[\s*\])",
        "java": r"\bstatic\s+(?:final\s+)?(?:Map|HashMap|List|ArrayList|Set|HashSet|ConcurrentHashMap)\s*<[^;=]*>\s*(\w+)\s*=",
        "csharp": r"\bstatic\s+(?:readonly\s+)?(?:Dictionary|ConcurrentDictionary|List|HashSet)\s*<[^;=]*>\s*(\w+)\s*=",
        "go": r"^var\s+(\w+)\s*=\s*(?:map\[|make\s*\(\s*map\[)",
    }
    decl["typescript"] = decl["javascript"]
    grow = {"javascript": r"\.\s*(?:set|push|add)\s*\(|\s*\[[^\]]+\]\s*=(?!=)",
            "java": r"\.\s*(?:put|add|computeIfAbsent|putIfAbsent|merge)\s*\(",
            "csharp": r"\.\s*(?:Add|TryAdd|GetOrAdd|AddOrUpdate)\s*\(|\s*\[[^\]]+\]\s*=(?!=)",
            "go": r"\s*\[[^\]]+\]\s*=(?!=)"}
    grow["typescript"] = grow["javascript"]
    shrink = {"javascript": r"\.\s*(?:delete|clear|shift|splice|pop)\s*\(|\.\s*(?:size|length)\s*(?:>|>=|=(?!=))",
              "java": r"\.\s*(?:remove|clear|poll)\s*\(|removeEldestEntry|\.\s*size\s*\(\s*\)\s*>",
              "csharp": r"\.\s*(?:Remove|TryRemove|Clear)\s*\(|\.\s*Count\s*>",
              "go": r"\bdelete\s*\(\s*"}
    shrink["typescript"] = shrink["javascript"]
    lang = ctx.lang
    for m in re.finditer(decl[lang], src, re.M):
        name = m.group(1)
        if not _CACHEY.search(name):
            continue
        if idx.function(m.start()) is not None and lang in JS + ("go",):
            continue
        sh = re.compile(r"(?<![\w$.])" + re.escape(name) + (shrink[lang] if lang != "go" else "") if lang != "go"
                        else shrink["go"] + re.escape(name) + r"\b")
        if sh.search(src):
            continue
        gm = None
        for g in re.finditer(r"(?<![\w$.])" + re.escape(name) + "(?:" + grow[lang] + ")", src):
            if idx.function(g.start()) is not None:
                gm = g
                break
        if gm:
            ctx.report("GS204", gm.start(), conf="medium", detection="heuristic", op=f"« {name} » sans éviction")
    if lang in JS:
        # listeners added in an effect without cleanup
        for r in idx.iter_regions(("effect",)):
            body = idx.body(r)
            for lm in re.finditer(r"\.\s*addEventListener\s*\(", body):
                if "removeEventListener" not in body and not re.search(r"\bsignal\s*:", body):
                    ctx.report("GS204", r.start + lm.start(), conf="high", op="listener jamais retiré")
