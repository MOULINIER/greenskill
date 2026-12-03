"""Shared helpers for detectors: light type inference for brace languages, function summaries
(inter-procedural "this local function does HTTP/DB/file/LLM work"), loop-variable dependency."""
from __future__ import annotations

import re
from typing import Iterable

from ..lexer import C_FAMILY, Region
from ..registry import FileContext

BRACE = ("javascript", "typescript", "java", "csharp", "go", "rust", "php")
JS = ("javascript", "typescript")
ALL_CODE = BRACE + ("python",)

# ---------------------------------------------------------------------------------------------------------
# Effect patterns (masked code). Used both directly (call in loop) and for function summaries.
# ---------------------------------------------------------------------------------------------------------
HTTP_CALL: dict[str, str] = {
    "python": r"\b(?:requests|httpx|session|client|http|sess)\.(?:get|post|put|delete|patch|head|request)\s*\(|"
              r"\burlopen\s*\(|\burllib\.request\.urlopen\s*\(|\b\w*(?:conn|connection|http)\w*\.request\s*\(|"
              r"\baiohttp\b.*\.get\s*\(",
    "javascript": r"(?<![\w.])fetch\s*\(|\baxios(?:\.(?:get|post|put|delete|patch|request|head))?\s*\(|"
                  r"\bhttps?\.(?:get|request)\s*\(|\$\.(?:ajax|get|post|getJSON)\s*\(|\bgot(?:\.\w+)?\s*\(|"
                  r"\bsuperagent\.\w+\s*\(|\bky(?:\.\w+)?\s*\(|new\s+XMLHttpRequest\s*\(",
    "java": r"\.send(?:Async)?\s*\(\s*\w*[Rr]equest|\brestTemplate\.\w+\s*\(|\bwebClient\.\w+\s*\(|"
            r"\.openConnection\s*\(|\bHttpRequest\.newBuilder\s*\(|\bokHttpClient\.newCall\s*\(",
    "csharp": r"\.(?:GetAsync|GetStringAsync|GetByteArrayAsync|GetStreamAsync|PostAsync|PutAsync|DeleteAsync|"
              r"SendAsync|PatchAsync|GetFromJsonAsync|PostAsJsonAsync|PutAsJsonAsync|Send)\s*[<(]",
    "go": r"\bhttp\.(?:Get|Post|PostForm|Head)\s*\(|\b\w*[cC]lient\.(?:Do|Get|Post|PostForm|Head)\s*\(",
    "rust": r"\breqwest::(?:blocking::)?get\s*\(|\.send\s*\(\s*\)\s*(?:\.await)?|\bureq::(?:get|post)\s*\(",
    "php": r"\bcurl_exec\s*\(|\bfile_get_contents\s*\(\s*(?=['\"]https?:|\$\w*(?:[uU]rl|[sS]ervice|[eE]ndpoint|[aA]pi|"
           r"[hH]ost|[oO]rigin|[bB]ase)\w*)|->(?:request|get|post)\s*\(\s*['\"](?:GET|POST|https?:)|"
           r"\bHttp::(?:get|post|put|delete)\s*\(",
}
HTTP_CALL["typescript"] = HTTP_CALL["javascript"]
HTTP_CALL["c"] = r"\bcurl_easy_perform\s*\("
HTTP_CALL["cpp"] = (HTTP_CALL["c"] + r"|\bcpr\s*::\s*(?:Get|Post|Put|Delete|Patch|Head|Options)\s*\("
                    r"|(?<![\w.:>])(?P<client>\w+)\s*\.\s*(?:Get|Post|Put|Delete|Patch|Head|Options)\s*\(")

LLM_HINT = re.compile(r"/v1/(?:chat/)?completions|/v1/messages|/v1/embeddings|/v1/responses|api\.openai\.com|"
                      r"api\.anthropic\.com|generativelanguage\.googleapis|/api/(?:generate|chat)\b|"
                      r"\b(?:chat\.completions|messages|responses|completions|embeddings)\.create\s*\(|"
                      r"\bgenerate_content\s*\(|\bollama\.(?:chat|generate)\s*\(|\blitellm\.completion\s*\(|"
                      r"\bChatCompletion\.create\s*\(|\bcreateChatCompletion\s*\(", re.I)

DB_CALL: dict[str, str] = {
    "python": r"\.(?:execute|executescript)\s*\(|\.objects\.(?:get|filter|exclude|count|first|last|all|values|"
              r"aggregate|exists|create|get_or_create|update_or_create)\s*\(|\bsession\.(?:query|get|execute|"
              r"scalar|scalars)\s*\(|\.query\.(?:get|filter|filter_by|all|first)\s*\(",
    "javascript": r"\.(?:get|all|run|iterate)\s*\(|\b(?:db|pool|conn|connection|client|knex|sequelize|database|"
                  r"tx|trx)\.(?:query|execute|exec|get|all|run|one|oneOrNone|many|any|none)\s*\(|"
                  r"\bprisma\.\w+\.(?:find\w*|count|aggregate|create|update|upsert|delete)\s*\(|"
                  r"\.(?:findById|findOne|findByPk|findAll|findUnique|findFirst|findMany|countDocuments)\s*\(",
    "java": r"\.(?:executeQuery|executeUpdate|execute)\s*\(|\bjdbcTemplate\.\w+\s*\(|"
            r"\b\w*[Rr]epository\.(?:find\w*|get\w*|count\w*|exists\w*|save\w*)\s*\(|"
            r"\b(?:entityManager|em|session)\.(?:find|createQuery|createNativeQuery|get|persist|merge)\s*\(",
    "csharp": r"\.(?:ExecuteReader|ExecuteScalar|ExecuteNonQuery)(?:Async)?\s*\(|"
              r"\.(?:Query|QueryFirst\w*|QuerySingle\w*|Execute|ExecuteScalar)(?:Async)?\s*[<(]",
    "go": r"\.(?:Query|QueryRow|Exec|QueryContext|QueryRowContext|ExecContext|NamedExec|NamedQuery)\s*\(|"
          r"\b(?:db|tx|sqlxDB|conn|database)\.(?:Get|Select)\s*\(",
    "rust": r"\bsqlx::query\w*!?\s*\(|\.(?:fetch_one|fetch_all|fetch_optional|query_row|query_map)\s*\(|"
            r"\bconn\.execute\s*\(",
    "php": r"->(?:query|execute|exec)\s*\(|\b(?:mysqli_query|pg_query|pg_execute|mysqli_stmt_execute)\s*\(|"
           r"\b[A-Z]\w*::(?:find|findOrFail|where|firstWhere|first|create|count|whereIn)\s*\(|\bDB::\w+\s*\(",
}
DB_CALL["typescript"] = DB_CALL["javascript"]
DB_CALL["c"] = DB_CALL["cpp"] = (
    r"\b(sqlite3_(?:exec|step|prepare(?:16)?(?:_v[23])?)|PQexec(?:Params|Prepared)?|mysql_query)\s*\("
)

FILE_READ: dict[str, str] = {
    "python": r"(?<![\w.])open\s*\(|\.open\s*\(|\.read_text\s*\(|\.read_bytes\s*\(|\bjson\.load\s*\(\s*open",
    "javascript": r"\b(?:fs\.)?(?:readFileSync|readFile|openSync|readdirSync)\s*\(|\bfs\.promises\.readFile\s*\(",
    "java": r"\bFiles\.(?:readString|readAllLines|readAllBytes|lines|newBufferedReader)\s*\(|new\s+File(?:Reader|InputStream)\s*\(",
    "csharp": r"\bFile\.(?:ReadAllText|ReadAllLines|ReadAllBytes|ReadLines|OpenRead|OpenText|Open)(?:Async)?\s*\(",
    "go": r"\bos\.(?:ReadFile|Open|OpenFile)\s*\(|\bioutil\.ReadFile\s*\(",
    "rust": r"\b(?:fs|std::fs)::(?:read_to_string|read|File::open)\s*\(|\bFile::open\s*\(",
    "php": r"\b(?:file_get_contents|file|fopen|parse_ini_file|simplexml_load_file)\s*\(",
}
FILE_READ["typescript"] = FILE_READ["javascript"]
FILE_READ["c"] = r"\bfopen\s*\("
FILE_READ["cpp"] = (FILE_READ["c"] + r"|\bstd\s*::\s*(?:if|of)stream(?:\s+\w+)?\s*(?=[({])[({]")


def native_declaration(ctx: FileContext, name: str, type_pattern: str, before: int) -> re.Match[str] | None:
    """Find a typed local or parameter in a visible brace scope."""
    fn = ctx.index.named_function(before)
    if fn is None:
        return None
    pattern = (type_pattern + r"\s*[*&]*\s*\b" + re.escape(name) + r"\s*(?=[=;({),\[])")
    visible = ctx.index.chain(before)
    pattern = re.compile(pattern)
    found = None
    for m in pattern.finditer(ctx.masked, fn.head_start, before):
        if all(r in visible for r in ctx.index.chain(m.start())):
            found = m
    return found


def cpp_small_array(ctx: FileContext, name: str, before: int) -> bool:
    """Recognize a fixed array of at most eight elements, including simple CTAD."""
    name = re.escape(name)
    pattern = (r"\bstd\s*::\s*array\s*(?:<[^;{}()]+?,\s*([1-8])\s*>\s*)?"
               r"(?:const\s+)?\b" + name + r"\s*(?=[=;{),])"
               r"|\b(?:bool|char|short|int|long|float|double|size_t)\s+(?:const\s+)?"
               + name + r"\s*\[\s*([1-8])\s*\]")
    visible = [*ctx.index.chain(before), ctx.index.root]
    for decl in reversed(list(re.compile(pattern).finditer(ctx.masked, 0, before))):
        if not all(scope in visible or (scope.head == "namespace" and scope.parent in visible)
                   for scope in ctx.index.chain(decl.start())):
            continue
        if decl[1] or decl[2]:
            return True
        init = re.match(r"\{([^{}()\[\]<>]+)\}", ctx.masked[decl.end():before])
        if not init:
            continue
        # Literal contents are masked, including embedded commas. Count only the outer separators.
        original = ctx.text[decl.end() + 1:decl.end() + init.end() - 1].strip()
        return bool(original) and 1 + init[1].count(",") - original.endswith(",") <= 8
    return False

NATIVE_SLEEP = re.compile(
    r"\b(?P<api>usleep|Sleep)\s*\(\s*(?P<value>[\d']+)\s*\)|"
    r"\bnanosleep\s*\(\s*&\s*\(\s*struct\s+timespec\s*\)\s*\{\s*(?P<sec>[\d']+)\s*,\s*(?P<nsec>[\d']+)\s*\}|"
    r"\bstd\s*::\s*this_thread\s*::\s*sleep_for\s*\(\s*(?:std\s*::\s*chrono\s*::\s*"
    r"(?P<unit>milliseconds|microseconds|nanoseconds|seconds)\s*[({]\s*(?P<count>[\d']+)\s*[)}]|"
    r"(?P<literal>[\d']+)\s*(?P<suffix>ms|us|ns|s)\s*\))"
)


def native_sleep_ms(m: re.Match[str]) -> float:
    def number(group: str) -> int:
        return int(m.group(group).replace("'", ""))

    if m.group("api"):
        return number("value") / (1000 if m.group("api") == "usleep" else 1)
    if m.group("sec"):
        return 1000 * number("sec") + number("nsec") / 1_000_000
    ratio = {"milliseconds": 1, "ms": 1, "microseconds": 0.001, "us": 0.001,
             "nanoseconds": 0.000001, "ns": 0.000001, "seconds": 1000, "s": 1000}
    return number("count" if m.group("unit") else "literal") * ratio[m.group("unit") or m.group("suffix")]


_compiled: dict[tuple[str, str], re.Pattern[str]] = {}


def rx(table: dict[str, str], lang: str) -> re.Pattern[str] | None:
    pat = table.get(lang)
    if not pat:
        return None
    key = (id(table).__str__(), lang)
    r = _compiled.get(key)
    if r is None:
        r = re.compile(pat)
        _compiled[key] = r
    return r


# ---------------------------------------------------------------------------------------------------------
# Function summaries
# ---------------------------------------------------------------------------------------------------------
def summaries(ctx: FileContext) -> dict[str, set[str]]:
    """``{function_name: tags}`` for named functions of the file; tags ⊂ {http, llm, db, file, regex}.

    Propagated through local calls (two passes), so ``kernel → fetchProfile → fetch`` is seen.
    """
    if "summaries" in ctx.cache:
        return ctx.cache["summaries"]
    lang = ctx.lang
    funcs: dict[str, list[Region]] = {}
    for r in ctx.index.iter_regions(("func",)):
        if r.name and len(r.name) > 1:
            funcs.setdefault(r.name, []).append(r)
    tags: dict[str, set[str]] = {}
    http, db, fr = rx(HTTP_CALL, lang), rx(DB_CALL, lang), rx(FILE_READ, lang)
    if lang == "rust":
        from .rust_native import rust_http_calls
        http_offsets = [off for off, _, _, _ in rust_http_calls(ctx)]
        http = None
    else:
        http_offsets = []
    for name, regs in funcs.items():
        t: set[str] = set()
        for r in regs:
            body = ctx.index.body(r)
            raw = ctx.index.body(r, masked=False)
            if http and http.search(body) or any(r.start < off < r.end for off in http_offsets):
                t.add("http")
            if LLM_HINT.search(raw) or ("http" in t and re.search(r"\bprompts?\b|max_tokens|maxTokens", raw)):
                t.add("llm")
            if db and db.search(body) and (lang not in JS or re.search(r"\b(?:prepare|query|exec|db|sql|stmt|"
                                                                     r"prisma|knex|find\w*)\b", body, re.I)):
                t.add("db")
            if fr and fr.search(body) and "http" not in t:
                t.add("file")
        if "llm" in t and "http" not in t and not re.search(r"\.create\s*\(|generate|completion|prompt",
                                                           ctx.index.body(regs[0]), re.I):
            t.discard("llm")
        tags[name] = t
    if tags:
        names = [n for n in tags if n]
        call_re = re.compile(r"(?<![\w$])(" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
                             + r")\s*\(") if names else None
        for _ in range(2):
            for name, regs in funcs.items():
                for r in regs:
                    if call_re is None:
                        continue
                    for m in call_re.finditer(ctx.index.body(r)):
                        callee = m.group(1)
                        if callee != name:
                            tags[name] |= tags.get(callee, set())
    ctx.cache["summaries"] = tags
    ctx.cache["func_regions"] = funcs
    return tags


def local_calls(ctx: FileContext, tag: str) -> list[tuple[re.Match[str], str]]:
    """Call sites of local functions whose summary contains ``tag`` (definition headers excluded)."""
    tags = summaries(ctx)
    names = [n for n, t in tags.items() if tag in t]
    if not names:
        return []
    funcs: dict[str, list[Region]] = ctx.cache.get("func_regions", {})
    heads = {r.head_start for regs in funcs.values() for r in regs}
    call_re = re.compile(r"(?<![\w$])(" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
                         + r")\s*\(")
    out = []
    for m in call_re.finditer(ctx.masked):
        before = ctx.masked[max(0, m.start() - 12):m.start()]
        if re.search(r"(?:function|def|fn|func|async)\s*\*?\s*$", before):
            continue
        line_start = ctx.masked.rfind("\n", 0, m.start()) + 1
        if any(line_start <= h <= m.start() and ctx.index.line_of(h) == ctx.index.line_of(m.start()) for h in heads) \
                and re.match(r"\s*(?:public|private|protected|static|async|def|function|func|fn|long|int|void|"
                             r"string|bool|var|[\w<>\[\]]+\s+)*$", ctx.masked[line_start:m.start()]):
            continue
        loops = ctx.loops(m.start())
        if loops and bench_loop(ctx, loops[0]):
            continue
        out.append((m, m.group(1)))
    return out


_BENCH = re.compile(r"\b(?:Stopwatch|perf_counter(?:_ns)?|performance\.now|process\.hrtime|System\.nanoTime|"
                    r"time\.Now\(\)|time\.Since|Instant::now|hrtime|microtime\s*\(\s*true|timeit)\b")


def bench_loop(ctx: FileContext, r: Region) -> bool:
    """A measurement loop (repeats a kernel on purpose while timing it)."""
    key = ("bench", r.start)
    if key not in ctx.cache:
        ctx.cache[key] = bool(_BENCH.search(ctx.index.body(r))) and \
            bool(re.search(r"(?i)warm|sample|iteration|timings|repeat|elapsed|kernel_ns|_ns\b", ctx.index.body(r) + r.head))
    return ctx.cache[key]


# ---------------------------------------------------------------------------------------------------------
# Loop variables
# ---------------------------------------------------------------------------------------------------------
_ASSIGN_IN_BODY = re.compile(r"(?:\b(?:const|let|var|val|auto|my)\s+|\$|(?<![\w.$]))([A-Za-z_][\w]*)\s*(?::\s*[\w<>\[\]]+\s*)?"
                             r"(?::=|=(?![=>]))")


def loop_names(ctx: FileContext, loops: list[Region], upto: int) -> set[str]:
    """Names bound by the enclosing loops plus names assigned in their bodies before ``upto``."""
    names: set[str] = set()
    for lp in loops:
        names.update(v.lstrip("$") for v in lp.loop_vars)
        body = ctx.masked[lp.start:upto]
        for m in _ASSIGN_IN_BODY.finditer(body):
            names.add(m.group(1))
        # Java/C#/Go typed declarations: "Type name =" / "name :="
        for m in re.finditer(r"\b([A-Za-z_]\w*)\s*(?::=|=(?![=>]))", body):
            names.add(m.group(1))
        # C-style for loop variable declared in the header
        hm = re.search(r"\(\s*(?:let|var|int|long|auto|size_t)?\s*\$?(\w+)\s*=", lp.head)
        if hm:
            names.add(hm.group(1))
    names.discard("")
    return names


_HOLES = re.compile(r"\{([^{}]*)\}|\$([A-Za-z_]\w*)")


def args_with_holes(ctx: FileContext, open_paren: int) -> str:
    """Masked call arguments + the code inside interpolation holes of string literals
    (``$"…{x}…"``, ``f"…{x}…"``, ``"…$x…"``) so that loop-variable dependencies are visible."""
    masked = ctx.call_args(open_paren)
    raw = ctx.call_args(open_paren, masked=False)
    holes = " ".join(a or b for a, b in _HOLES.findall(raw))
    return masked + " " + holes


def depends_on(text: str, names: Iterable[str]) -> bool:
    for n in names:
        if n and re.search(r"(?<![\w.])\$?" + re.escape(n) + r"\b", text):
            return True
    return False


# ---------------------------------------------------------------------------------------------------------
# Brace-language type inference
# ---------------------------------------------------------------------------------------------------------
_STRING_T = re.compile(r"^(?:String|string|str|&str|&'static str|StringBuffer)$")
_NUM_T = re.compile(r"^(?:int|long|short|byte|double|float|decimal|number|bigint|uint\d*|int\d*|u\d+|i\d+|f\d+|usize|"
                    r"isize|Integer|Long|Double|Float|nint|nuint|ulong|uint|ushort|sbyte|char|rune|bool|boolean)\??$")
_BUILDER_T = re.compile(r"StringBuilder|strings\.Builder|bytes\.Buffer|StringWriter|StringJoiner")
_SET_T = re.compile(r"\b(?:HashSet|ISet|SortedSet|Set|ReadOnlySet|FrozenSet|BTreeSet|IReadOnlySet|"
                    r"TreeSet|LinkedHashSet|ImmutableHashSet)\b|map\[[^\]]+\](?:struct\{\}|bool)")
_MAP_T = re.compile(r"\b(?:HashMap|Dictionary|IDictionary|Map|TreeMap|LinkedHashMap|ConcurrentDictionary|"
                    r"ConcurrentHashMap|BTreeMap|FrozenDictionary|IReadOnlyDictionary|Record|WeakMap)\b|map\[")
_LIST_T = re.compile(r"\b(?:List|ArrayList|IList|IEnumerable|ICollection|IReadOnlyList|IReadOnlyCollection|Vec|"
                     r"LinkedList|Collection|Iterable|Array|ImmutableList|ReadonlyArray)\b|\[\]$|^\[\]|\w\[\]")


def classify_decl(type_text: str, init: str) -> str | None:
    """Coarse kind from a declared type and/or initializer: string|number|builder|set|map|list|None."""
    t = (type_text or "").strip()
    i = (init or "").strip()
    if t:
        if _BUILDER_T.search(t):
            return "builder"
        if _STRING_T.match(t):
            return "string"
        if _NUM_T.match(t):
            return "number"
        if _SET_T.search(t):
            return "set"
        if _MAP_T.search(t):
            return "map"
        if _LIST_T.search(t):
            return "list"
    if i:
        tail = re.search(r"\.\s*(ToHashSet|ToDictionary|ToLookup|ToList|ToArray|toList|toSet|toArray|collect|"
                         r"toMap)\s*\(([^()]*)\)\s*$", i)
        if tail:
            t2 = tail.group(1)
            if t2 in ("ToHashSet", "toSet") or (t2 == "collect" and "toSet" in tail.group(2)):
                return "set"
            if t2 in ("ToDictionary", "ToLookup", "toMap") or (t2 == "collect" and "toMap" in tail.group(2)):
                return "map"
            return "list"
        if i[0] in "\"'`" or i.startswith(("$\"", "@\"", "String(", "string.Empty", "String.Empty", "\"\"", "str(",
                                            "String::new", "String::from", "format!", "fmt.Sprintf", "sprintf(",
                                            "strval(", "''")) or re.match(r"^\w+\.(?:toString|ToString|join|Join|"
                                                                          r"trim|Trim|toUpperCase|toLowerCase)\(", i):
            return "string"
        if re.match(r"^-?\d", i) or re.match(r"^(?:0x|Math\.|Number\(|parseInt|parseFloat|int\(|len\()", i):
            return "number"
        if _BUILDER_T.search(i):
            return "builder"
        if re.match(r"^new\s+(?:\w+\.)*(?:Hash|Sorted|Linked|Tree|Concurrent)?Set\b|^new Set\b|^set\(|^HashSet::|"
                    r"^make\(map\[[^\]]+\](?:struct\{\}|bool)|^\w+\.ToHashSet\(|\.ToHashSet\(\)$|"
                    r"^Set\.of\(|Collectors\.toSet\(\)|^new\s*\(\)\s*$", i):
            return "set" if "ToHashSet" in i or "Set" in i or "set(" in i or "struct{}" in i or "bool" in i else None
        if re.match(r"^new\s+(?:\w+\.)*(?:Hash|Sorted|Linked|Tree|Concurrent)?(?:Map|Dictionary)\b|^new Map\b|"
                    r"^make\(map\[|^map\[|^HashMap::|^\{\s*\}$|^Map\.of|^\w+\.ToDictionary\(|\.ToDictionary\(", i):
            return "map"
        if re.match(r"^\[|^new\s+(?:\w+\.)*(?:Array)?List\b|^new\s+\w+\[|^Array\.|^Arrays\.asList|^List\.of|"
                    r"^vec!|^Vec::|^\[\]\w|^make\(\[\]|^array\(|^Enumerable\.|^\w+\.(?:ToList|ToArray|split|"
                    r"Split|filter|map|slice|keys|values)\(|\.(?:ToList|ToArray|toList)\(\)$", i):
            if re.search(r"\)\s*\[[^\]]+\]\s*$", i):
                return "string" if re.search(r"\.(?:split|Split)\(", i) else None  # element of the sequence
            return "list"
    return None


def var_kind(ctx: FileContext, name: str, before: int) -> str | None:
    """Kind of variable ``name`` from its closest declaration before offset ``before`` (masked text).

    String literal contents are masked, so ``= "abc"`` shows as ``= "   "`` - still a string."""
    key = ("vk", name, ctx.index.named_function(before).start if ctx.index.named_function(before) else -1)
    if key in ctx.cache:
        return ctx.cache[key]
    src = ctx.masked
    nm = re.escape(name.lstrip("$"))
    pat = re.compile(
        r"(?:(?P<type>[\w$.<>\[\]?,&' ]{1,80}?)\s+)?\$?(?<![\w.])" + nm +
        r"\s*(?::\s*(?P<ts>[\w$.<>\[\]|, ]+?))?\s*(?::=|=(?![=>]))\s*(?P<init>[^;\n]{0,120})"
        r"|\bvar\s+" + nm + r"\s+(?P<gotype>[\w.\[\]{}]+)"
        r"|(?P<ptype>[\w$.<>\[\]?]+)\s+\$?" + nm + r"\s*[,)]"            # parameter: Type name
        r"|\$?" + nm + r"\s*:\s*(?P<pts>[\w$.<>\[\]|]+)\s*[,)=]")        # parameter: name: Type
    fn = ctx.index.named_function(before)
    lo = fn.head_start if fn else 0
    found = None
    for m in pat.finditer(src, lo, before):
        found = m
    if found is None and lo > 0:
        for m in pat.finditer(src, 0, lo):
            found = m
    kind = None
    if found is not None:
        if found.group("gotype"):
            kind = classify_decl(found.group("gotype"), "")
        elif found.group("ptype") or found.group("pts"):
            kind = classify_decl(found.group("ptype") or found.group("pts"), "")
        else:
            typ = (found.group("ts") or found.group("type") or "").strip()
            typ = typ.split()[-1] if typ else ""
            if typ in ("var", "let", "const", "val", "auto", "final", "static", "readonly", "mut", "private",
                       "public", "protected", "internal", "dim"):
                typ = ""
            kind = classify_decl(typ, found.group("init") or "")
    ctx.cache[key] = kind
    return kind


def receiver_before(masked: str, dot: int) -> str:
    """Receiver expression ending right before ``dot`` (``foo.bar[0].baz`` → whole chain, simple)."""
    j = dot
    depth = 0
    while j > 0:
        c = masked[j - 1]
        if c in ")]":
            depth += 1
        elif c in "([":
            if depth == 0:
                break
            depth -= 1
        elif depth == 0 and not (c.isalnum() or c in "_$.?!" or (c == ">" and masked[j - 2:j] == "->") or
                                 (c == "-" and masked[j:j + 1] == ">")):
            break
        j -= 1
    return masked[j:dot].strip()


def last_ident(expr: str) -> str:
    m = re.search(r"([A-Za-z_$][\w$]*)\s*$", expr)
    return m.group(1) if m else ""


def first_ident(expr: str) -> str:
    m = re.match(r"\s*\$?([A-Za-z_][\w]*)", expr)
    return m.group(1) if m else ""


def string_assigned_to(ctx: FileContext, var: str, before: int) -> str:
    """Raw content of the string literal(s) most recently assigned / prepared / set as CommandText for
    ``var`` before ``before`` (``stmt = db.prepare('SELECT…')``, ``cmd.CommandText = "…"``)."""
    v = re.escape(var.lstrip("$"))
    pat = re.compile(r"\$?(?<![\w])" + v + r"(?:\.CommandText)?\s*(?::=|=(?!=))\s*([^;]{0,400}?)(?:;|\n\s*\n)", re.S)
    found = None
    fn = ctx.index.named_function(before)
    lo = fn.head_start if fn else 0
    for m in pat.finditer(ctx.masked, 0, before):
        found = m
    m2 = None
    for m in re.finditer(r"new\s+\w*Command\s*\(", ctx.masked[lo:before]):
        m2 = m
    if found is None:
        return ""
    lits = ctx.index.literals_in(found.start(1), found.end(1) + 1)
    if not lits:
        # cmd.CommandText = "…" assigned on a separate statement
        cm = None
        for m in re.finditer(r"\b" + v + r"\.CommandText\s*=\s*", ctx.masked[:before]):
            cm = m
        if cm:
            lits = ctx.index.literals_in(cm.end(), cm.end() + 400)[:3]
    _ = m2
    return " ".join(lit.value for lit in lits[:4])


SQL_START = re.compile(r"^\s*(?:SELECT|INSERT|UPDATE|DELETE|WITH|REPLACE|MERGE|UPSERT)\b", re.I)
SQL_INSERT = re.compile(r"^\s*(?:INSERT|REPLACE|UPSERT)\b|^\s*MERGE\b", re.I)


def sql_literal_near(ctx: FileContext, start: int, end: int) -> str:
    """Concatenated string-literal contents in ``[start, end)`` that look like SQL (else '')."""
    vals = [lit.value for lit in ctx.index.literals_in(start, end) if lit.kind != "regex"]
    s = " ".join(vals)
    return s if SQL_START.search(s) or re.search(r"\b(?:SELECT|INSERT|UPDATE|DELETE)\b", s, re.I) else ""
