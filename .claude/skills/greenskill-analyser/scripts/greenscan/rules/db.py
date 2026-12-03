"""Database rules on application code: GS501 (N+1), GS503 (app-side filtering), GS504 (row-by-row inserts),
GS505 (ORM list without pagination), GS507 (connection per call), GS511 (ORM pitfalls)."""
from __future__ import annotations

import ast
import re

from ..lexer import Region
from ..pyctx import dotted
from ..registry import FileContext, detector
from .common import (ALL_CODE, C_FAMILY, DB_CALL, JS, SQL_INSERT, SQL_START, depends_on, local_calls, loop_names,
                     receiver_before, rx, string_assigned_to)

_TX = re.compile(r"(?i)beginTransaction|BeginTransaction|\bBEGIN\b|START TRANSACTION|\.transaction\s*\(|"
                 r"setAutoCommit\s*\(\s*false|@Transactional|\.Begin(?:Tx)?\s*\(|\bwith\s+\w*(?:conn|db|database|"
                 r"connection)\w*\s*:|TransactionScope|\.atomic\b|addBatch")
_BATCHED = re.compile(r"(?i)chunk|batch|page|slice|window")
_ORM_WRITE = {
    "python": r"\.objects\.(?:create|get_or_create|update_or_create)\s*\(|\.save\s*\(\s*\)|\bsession\.commit\s*\(|"
              r"\.commit\s*\(\s*\)",
    "javascript": r"\bprisma\.\w+\.(?:create|upsert)\s*\(|\.\s*(?:create|insertOne|save)\s*\(",
    "java": r"\b\w*[Rr]epository\.save\s*\(|\b(?:entityManager|em|session)\.(?:persist|merge|save)\s*\(",
    "csharp": r"\.\s*SaveChanges(?:Async)?\s*\(",
    "php": r"\b[A-Z]\w*::create\s*\(|->save\s*\(\s*\)|\bDB::insert\s*\(",
    "go": r"\bdb\.Create\s*\(",
}
_ORM_WRITE["typescript"] = _ORM_WRITE["javascript"]


def _ef_contexts(ctx: FileContext) -> re.Pattern[str] | None:
    """Regex matching the start of an EF Core query chain (``context.Receipts``)."""
    if "ef" in ctx.cache:
        return ctx.cache["ef"]
    src = ctx.masked
    classes = set(re.findall(r"\bclass\s+(\w+)\s*(?:\([^)]*\))?\s*:\s*(?:\w+\s*,\s*)*(?:Identity)?DbContext\b", src))
    names = {"context", "_context", "db", "_db", "ctx", "dbContext", "_dbContext", "dbcontext"}
    for c in classes:
        names.update(re.findall(r"\b(\w+)\s*=\s*new\s+" + re.escape(c) + r"\s*\(", src))
        names.update(re.findall(r"\b" + re.escape(c) + r"\s+(\w+)\s*[,)=;]", src))
    has_ef = bool(classes) or "DbContext" in src or "EntityFrameworkCore" in ctx.text or "DbSet<" in src
    rx_ = re.compile(r"(?<![\w.])(?:" + "|".join(re.escape(n) for n in sorted(names)) + r")\s*\.\s*([A-Z]\w*)\b") \
        if has_ef else None
    ctx.cache["ef"] = rx_
    return rx_


def _sql_for_call(ctx: FileContext, off: int, paren: int) -> str:
    """SQL executed by the DB call at ``off``: literal argument, constant, or prepared statement variable."""
    args = ctx.call_args(paren) if paren >= 0 else ""
    lits = ctx.index.literals_in(paren, paren + len(args) + 2) if paren >= 0 else []
    sql = " ".join(lit.value for lit in lits if lit.kind != "regex")
    if SQL_START.search(sql):
        return sql
    # chained: db.prepare('…').get(…) / $db->query('…')->fetch
    stmt_start = max(ctx.masked.rfind(";", 0, off), ctx.masked.rfind("{", 0, off), ctx.masked.rfind("}", 0, off))
    lits = ctx.index.literals_in(stmt_start + 1, off)
    sql = " ".join(lit.value for lit in lits)
    if SQL_START.search(sql):
        return sql
    first = re.match(r"\s*\$?([A-Za-z_]\w*)\s*[,)]", args + ")")
    if first:
        val = string_assigned_to(ctx, first.group(1), off)
        if SQL_START.search(val):
            return val
    recv = receiver_before(ctx.masked, off)
    name = re.sub(r"^.*?([A-Za-z_]\w*)\s*$", r"\1", recv.replace("->", ".")) if recv else ""
    if name:
        val = string_assigned_to(ctx, name, off)
        if val:
            return val
    return ""


def _in_transaction(ctx: FileContext, loop: Region) -> bool:
    fn = ctx.index.named_function(loop.head_start) or ctx.index.function(loop.head_start)
    start = fn.head_start if fn else 0
    return bool(_TX.search(ctx.text[start:loop.head_start]) or _TX.search(ctx.index.body(loop, masked=False)[:0]))


@detector("GS501", C_FAMILY)
def db_in_loop_native(ctx: FileContext) -> None:
    for m in rx(DB_CALL, ctx.lang).finditer(ctx.masked):
        loops = ctx.loops(m.start())
        if not loops:
            continue
        lp = loops[0]
        if lp.infinite or _BATCHED.search(" ".join(lp.loop_vars) + " " + lp.iterable):
            continue
        if m.group(1) == "sqlite3_step":
            # Iterating results with sqlite3_step is streaming. Resetting the same statement
            # within the same loop points to separate executions.
            statement = ctx.call_args(m.end() - 1).strip()
            if not re.fullmatch(r"\w+", statement) or not any(
                ctx.loops(reset.start())[:1] == [lp]
                for reset in re.compile(r"\bsqlite3_reset\s*\(\s*" + re.escape(statement) + r"\s*\)")
                .finditer(ctx.masked, lp.start, lp.end)
            ):
                continue
        elif SQL_INSERT.search(_sql_for_call(ctx, m.start(), m.end() - 1)):
            continue
        ctx.report("GS501", m.start(), op=m.group(1) + "()")


@detector(("GS501", "GS504", "GS511"), tuple(lang for lang in ALL_CODE if lang != "rust"))
@detector(("GS501", "GS504"), ("rust",))
def db_in_loop(ctx: FileContext) -> None:
    lang = ctx.lang
    src = ctx.masked
    dbre = rx(DB_CALL, lang)
    reported: set[int] = set()
    loops504: set[int] = set()
    ef = _ef_contexts(ctx) if lang == "csharp" else None
    if dbre:
        for m in dbre.finditer(src):
            off = m.start()
            loops = ctx.loops(off)
            if not loops:
                continue
            lp = loops[0]
            if _BATCHED.search(" ".join(lp.loop_vars) + " " + lp.iterable) or lp.infinite:
                continue
            paren = src.find("(", m.start(), m.end() + 2)
            sql = _sql_for_call(ctx, off, paren)
            if lang in JS + ("go", "csharp", "java") and not sql and not re.search(
                    r"prisma|findById|findOne|findByPk|findAll|findUnique|findFirst|findMany|countDocuments|"
                    r"[Rr]epository|jdbcTemplate|entityManager|QueryFirst|QuerySingle|\bdb\.|\bpool\.|\bknex\b",
                    m.group(0) + receiver_before(src, off)):
                continue
            if lang == "python" and m.group(0).startswith(".execute") and not sql:
                recv = receiver_before(src, off)
                if not re.search(r"(?i)cur|conn|db|database|session|sql|engine", recv):
                    continue
            ln = ctx.line_of(off)
            if ln in reported:
                continue
            reported.add(ln)
            if sql and SQL_INSERT.search(sql):
                if not _in_transaction(ctx, lp):
                    ctx.report("GS504", off, conf="high", op="INSERT exécuté à chaque itération")
                    loops504.add(lp.start)
                continue
            ctx.report("GS501", off, conf="high", op=m.group(0).strip(" (") + "()")
    ow = _ORM_WRITE.get(lang)
    if ow:
        for m in re.finditer(ow, src):
            off = m.start()
            loops = ctx.loops(off)
            if not loops or ctx.line_of(off) in reported or loops[0].start in loops504:
                continue
            if lang in JS and ".create" in m.group(0) and not re.search(r"(?i)prisma|model|db|repo|\b[A-Z]\w*\s*$",
                                                                         receiver_before(src, off)):
                continue
            if lang == "python" and m.group(0).startswith(".save") and not re.search(r"\.objects\.|models\.Model|"
                                                                                     r"django", ctx.text):
                continue
            if lang == "python" and ".commit" in m.group(0):
                recv = receiver_before(src, off)
                if not re.search(r"(?i)conn|db|database|session|cnx", recv):
                    continue
            reported.add(ctx.line_of(off))
            ctx.report("GS504", off, conf="high", op=m.group(0).strip(" (") + "() à chaque itération")
    if ef is not None:
        for m in ef.finditer(src):
            off = m.start()
            if not ctx.in_loop(off) or ctx.line_of(off) in reported:
                continue
            tail = src[m.end():m.end() + 300].split(";")[0]
            if not re.search(r"\.\s*(?:ToList|ToArray|First|FirstOrDefault|Single|SingleOrDefault|Count|Any|Sum|Max|"
                             r"Min|Find|Load|ToDictionary|Last|LastOrDefault|ElementAt)\w*\s*\(", tail):
                continue
            reported.add(ctx.line_of(off))
            if re.match(r"[^;]*?\.\s*Where\s*\(", tail) and re.search(r"\.\s*(?:ToList|ToArray)\w*\s*\(", tail):
                # child collection filtered by foreign key → navigation property / Include
                ctx.report("GS511", off, conf="high", op="collection enfant rechargée à chaque itération → Include/navigation")
            else:
                ctx.report("GS501", off, conf="high", op="requête EF Core dans la boucle (N+1)")
    # local helpers that query the database
    for m, name in local_calls(ctx, "db"):
        off = m.start()
        loops = ctx.loops(off)
        if not loops or ctx.line_of(off) in reported:
            continue
        fn = ctx.index.named_function(off)
        if fn is not None and fn.name == name:
            continue
        lp = loops[0]
        if _BATCHED.search(" ".join(lp.loop_vars) + " " + lp.iterable):
            continue
        args = ctx.call_args(m.end() - 1)
        if not depends_on(args, loop_names(ctx, loops, off)):
            continue
        conn = _CONNECT.get(lang)
        if conn and (re.search(conn, ctx.index.body(lp)) or any(
                r.name == name and re.search(conn, ctx.index.body(r)) for r in ctx.index.iter_regions(("func",)))):
            continue  # the helper opens its own connection per call → GS507 is the smell to fix first
        reported.add(ctx.line_of(off))
        ctx.report("GS501", off, conf="medium", op=f"{name}() interroge la base à chaque itération")
    _lazy_relations(ctx, reported)


# ---------------------------------------------------------------------------------------------------------
# Lazy-loaded relations inside loops (GS511 + GS501)
# ---------------------------------------------------------------------------------------------------------
_PHP_COLLECTION = re.compile(r"\b[A-Z]\w*::(?:all|query|where|orderBy|latest|oldest|get)\s*\(|->\s*get\s*\(\s*\)")


def _lazy_relations(ctx: FileContext, reported: set[int]) -> None:
    lang = ctx.lang
    src = ctx.masked
    idx = ctx.index
    if lang == "php":
        for r in idx.iter_regions(("loop",)):
            if not r.loop_vars or not r.iterable:
                continue
            it = r.iterable.strip()
            v = it.lstrip("$")
            init = ""
            if _PHP_COLLECTION.search(it):
                init = it
            elif re.match(r"^\$\w+$", it):
                am = None
                for a in re.finditer(r"\$" + re.escape(v) + r"\s*=\s*([^;]+);", src[:r.head_start]):
                    am = a
                init = am.group(1) if am else ""
            if not init or not _PHP_COLLECTION.search(init) or re.search(r"->\s*(?:with|load)\s*\(|::with\s*\(", init):
                continue
            var = r.loop_vars[-1]
            body = idx.body(r)
            lm = re.search(r"\$" + re.escape(var) + r"\s*->\s*(\w+)\s*\??->\s*\w+", body)
            if lm:
                off = r.start + lm.start()
                if ctx.line_of(off) in reported:
                    continue
                reported.add(ctx.line_of(off))
                if re.search(r"\)\s*:\s*$", r.head) or "endforeach" in src[r.start:r.end + 20]:
                    # view template: the visible symptom is one query per rendered row
                    ctx.report("GS501", off, conf="high", op=f"accès paresseux à « {lm.group(1)} » dans la vue "
                                                             f"(une requête par élément) → ::with('{lm.group(1)}')")
                else:
                    ctx.report("GS511", off, conf="high", op=f"relation « {lm.group(1)} » chargée paresseusement dans "
                                                             f"la boucle (N+1) → ::with('{lm.group(1)}')")
    elif lang == "python" and ctx.tree is not None:
        for node in ast.walk(ctx.tree):
            if not isinstance(node, ast.For) or not isinstance(node.target, ast.Name):
                continue
            it = ast.unparse(node.iter) if hasattr(ast, "unparse") else ""
            if not re.search(r"\.objects\.(?:all|filter|exclude|order_by)\(|session\.query\(|\.query\.(?:all|filter)",
                             it) or re.search(r"select_related|prefetch_related|joinedload|selectinload|subqueryload",
                                              it):
                continue
            var = node.target.id
            for sub in ast.walk(ast.Module(body=node.body, type_ignores=[])):
                if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Attribute) and \
                        isinstance(sub.value.value, ast.Name) and sub.value.value.id == var:
                    off = idx.off(sub)  # type: ignore[attr-defined]
                    ctx.report("GS511", off, conf="medium",
                               op=f"relation « {sub.value.attr} » chargée paresseusement (select_related/prefetch_related)")
                    break
    elif lang == "java":
        for r in idx.iter_regions(("loop",)):
            if not re.search(r"\.\s*findAll\w*\s*\(", r.iterable) and not re.search(r"[Rr]epository", r.iterable):
                continue
            if not r.loop_vars:
                continue
            v = r.loop_vars[-1]
            lm = re.search(r"\b" + re.escape(v) + r"\.get\w+\(\)\.get\w+\(\)", idx.body(r))
            if lm:
                ctx.report("GS511", r.start + lm.start(), conf="medium", op="association LAZY parcourue (JOIN FETCH)")


# ---------------------------------------------------------------------------------------------------------
# GS503 - filtering / aggregation done in the application
# ---------------------------------------------------------------------------------------------------------
@detector("GS503", ("python",))
def gs503_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index

    def is_all_rows(n: ast.AST) -> bool:
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            if n.func.attr == "fetchall":
                return True
            if n.func.attr == "all" and re.search(r"\.objects$|\.query$|session\.query\(", dotted(n.func.value) or
                                                  ast.unparse(n.func.value)):
                return True
        return False
    rows_vars: dict[str, ast.AST] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and \
                is_all_rows(node.value):
            rows_vars[node.targets[0].id] = node

    def refers_rows(n: ast.AST) -> bool:
        return is_all_rows(n) or (isinstance(n, ast.Name) and n.id in rows_vars)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.args:
            a = node.args[0]
            if node.func.id == "len" and refers_rows(a):
                ctx.report("GS503", idx.off(node), conf="high", op="len(fetchall()/all()) → COUNT(*)")  # type: ignore[attr-defined]
            elif node.func.id in ("sum", "max", "min") and isinstance(a, (ast.GeneratorExp, ast.ListComp)) and \
                    refers_rows(a.generators[0].iter):
                ctx.report("GS503", idx.off(node), conf="high", op=f"{node.func.id}(…) sur toutes les lignes → SUM/MAX SQL")  # type: ignore[attr-defined]
        elif isinstance(node, (ast.ListComp, ast.GeneratorExp)) and node.generators[0].ifs and \
                refers_rows(node.generators[0].iter):
            ctx.report("GS503", idx.off(node), conf="high", op="filtre Python sur toutes les lignes → WHERE")  # type: ignore[attr-defined]


@detector("GS503", ("php", "javascript", "typescript", "java", "csharp"))
def gs503_brace(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    pats = {
        "php": r"\b[A-Z]\w*::all\s*\(\s*\)\s*->\s*(?:where|filter|count|sum|avg|max|min|first|reject|pluck)\s*\(|"
               r"->\s*get\s*\(\s*\)\s*->\s*(?:where|filter|count|sum|avg|reject)\s*\(|\bcount\s*\(\s*[A-Z]\w*::all\s*\(|"
               r"\bcount\s*\(\s*\$\w+->query\s*\([^;]*->fetchAll\s*\(|->fetchAll\s*\([^)]*\)\s*\)\s*;?\s*$",
        "javascript": r"\.\s*(?:findAll|find)\s*\(\s*(?:\{\s*\})?\s*\)\s*\)?\s*\.\s*(?:filter|length|reduce)\b|"
                      r"\.\s*all\s*\(\s*\)\s*\.\s*(?:filter|length|reduce)\b",
        "java": r"\.\s*findAll\s*\(\s*\)\s*\.\s*(?:stream\s*\(\s*\)\s*\.\s*(?:filter|count|mapToInt|mapToLong|"
                r"mapToDouble)|size)\s*\(",
        "csharp": r"\.\s*(?:ToList|ToArray|AsEnumerable)\s*\(\s*\)\s*\.\s*(?:Where|Count|Sum|Max|Min|Average|Any|"
                  r"First|FirstOrDefault|GroupBy)\s*\(",
    }
    pats["typescript"] = pats["javascript"]
    ef = _ef_contexts(ctx) if lang == "csharp" else None
    for m in re.finditer(pats[lang], src, re.M):
        off = m.start()
        if lang == "csharp":
            stmt_start = max(src.rfind(";", 0, off), src.rfind("{", 0, off), src.rfind("}", 0, off))
            chain = src[stmt_start + 1:off]
            if ef is None or not ef.search(chain):
                continue
            ctx.report("GS511", off, conf="high", op="ToList()/AsEnumerable() avant le filtre : tout est matérialisé")
            if re.search(r"(?:Where|First|FirstOrDefault|Any)\s*\($", m.group(0)):
                continue  # filtering after materialisation → GS511 only; aggregation → GS503 too
        if lang == "javascript" and ".all" in m.group(0) and "prepare" not in ctx.statement(off):
            continue
        ctx.report("GS503", off, conf="high", op=m.group(0).strip()[:40])


# ---------------------------------------------------------------------------------------------------------
# GS505 (ORM side) - list endpoint without pagination
# ---------------------------------------------------------------------------------------------------------
_RESPONSE = re.compile(r"response\s*\(\s*\)\s*->\s*json|JsonResponse|json_encode|\bres\.(?:json|send)\s*\(|"
                       r"\bjsonify\s*\(|\bJsonResponse\s*\(|\bResults\.(?:Ok|Json)\s*\(|\breturn\s+Ok\s*\(|"
                       r"ResponseEntity\.ok")
_NO_PAGE = re.compile(r"limit|take|paginate|simplePaginate|cursorPaginate|forPage|chunk|first\s*\(|find\s*\(|"
                      r"Skip|Take|offset|\[\s*:\s*\d+\s*\]|\bLIMIT\b|setMaxResults|PageRequest|Pageable", re.I)


@detector("GS505", ("php", "javascript", "typescript", "python", "csharp", "java"))
def gs505_orm(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    pats = {"php": r"\b[A-Z]\w*::(?:all\s*\(\s*\)|query\s*\(\s*\)[^;]*->\s*get\s*\(\s*\)|orderBy\s*\([^;]*->\s*get\s*\(\s*\))",
            "javascript": r"\.\s*(?:findAll|findMany)\s*\(\s*(?:\{\s*\})?\s*\)|\.\s*find\s*\(\s*\{\s*\}\s*\)",
            "python": r"\.objects\.all\s*\(\s*\)|\.query\.all\s*\(\s*\)",
            "csharp": r"\b(?:context|_context|db|_db|ctx)\.\s*[A-Z]\w*\s*(?:\.\s*(?:AsNoTracking|OrderBy\w*)\s*\([^;]*?\))*"
                      r"\.\s*ToList(?:Async)?\s*\(\s*\)",
            "java": r"\b\w*[Rr]epository\.findAll\s*\(\s*\)"}
    pats["typescript"] = pats["javascript"]
    for m in re.finditer(pats[lang], src):
        off = m.start()
        fn = ctx.index.named_function(off) or ctx.index.function(off)
        if fn is None:
            continue
        body = ctx.index.body(fn, masked=False)
        if not (_RESPONSE.search(body) or ctx.in_handler(off)):
            continue
        stmt = src[off:src.find(";", off) if src.find(";", off) > 0 else off + 200]
        if _NO_PAGE.search(stmt):
            continue
        ctx.report("GS505", off, conf="high" if _RESPONSE.search(body) else "medium",
                   message="Liste renvoyée sans pagination : toute la table est chargée et transférée à chaque requête")


# ---------------------------------------------------------------------------------------------------------
# GS507 - database connection opened per call / iteration
# ---------------------------------------------------------------------------------------------------------
_CONNECT = {
    "python": r"\b(?:sqlite3|psycopg2?|pymysql|MySQLdb|mysql\.connector|pyodbc|cx_Oracle|duckdb)\.connect\s*\(|"
              r"\bcreate_engine\s*\(",
    "javascript": r"\bnew\s+(?:DatabaseSync|Database|sqlite3\.Database|Pool|pg\.Client|Client)\s*\(|"
                  r"\bmysql2?\.createConnection\s*\(|\bMongoClient\.connect\s*\(",
    "java": r"\bDriverManager\.getConnection\s*\(",
    "csharp": r"\bnew\s+(?:SqlConnection|SqliteConnection|NpgsqlConnection|MySqlConnection|OracleConnection)\s*\(",
    "go": r"\bsql\.Open\s*\(|\bgorm\.Open\s*\(",
    "php": r"\bnew\s+\\?(?:PDO|mysqli)\s*\(|\bmysqli_connect\s*\(|\bpg_connect\s*\(",
    "rust": r"\b(?:Connection|SqliteConnection|PgConnection|MySqlConnection)::(?:open|connect)\s*\(",
}
_CONNECT["typescript"] = _CONNECT["javascript"]
_SETUP_FN = re.compile(r"(?i)^(main|init\w*|__init__|__construct|setup\w*|connect\w*|get_?(?:db|conn\w*|database|pool)|"
                       r"create_?(?:db|conn\w*|database|app|pool|schema)|open_?\w*|configure\w*|migrate\w*|seed\w*|"
                       r"bootstrap|lifespan|build\w*|new\w*|make\w*|Program|Startup)$")


@detector("GS507", ALL_CODE)
def gs507(ctx: FileContext) -> None:
    lang = ctx.lang
    for m in re.finditer(_CONNECT[lang], ctx.masked):
        off = m.start()
        if ctx.in_loop(off):
            ctx.report("GS507", off, conf="high", op="connexion ouverte à chaque itération")
            continue
        if lang == "csharp":
            continue  # ADO.NET pools connections: one per method is the recommended pattern
        fn = ctx.index.named_function(off)
        if fn is None or _SETUP_FN.match(fn.name or ""):
            continue
        if lang == "java":
            cls = ctx.index.in_kind(off, {"class"})
            assignment = ctx.masked[ctx.index.offset_of_line(ctx.line_of(off)):off]
            if cls and fn.name == cls.name and re.search(r"\bthis\.\w+\s*=\s*$", assignment):
                continue  # The connection is retained by the object.
        if any(r.start > off for r in ctx.index.iter_regions(("loop", "iter")) if fn.start <= r.start <= fn.end):
            continue  # the connection is opened once then reused by a loop: that is the batched form
        if ctx.in_handler(off):
            ctx.report("GS507", off, conf="high", op="connexion ouverte à chaque requête")
        elif lang in ("php", "go", "java"):
            ctx.report("GS507", off, conf="medium", op=f"connexion ouverte à chaque appel de {fn.name}()")
        elif _called_in_loop(ctx, fn.name):
            ctx.report("GS507", off, conf="high", op=f"{fn.name}() ouvre une connexion à chaque appel")


def _called_in_loop(ctx: FileContext, name: str) -> bool:
    for m in re.finditer(r"(?<![\w$.])" + re.escape(name) + r"\s*\(", ctx.masked):
        if ctx.in_loop(m.start()):
            caller = ctx.index.named_function(m.start())
            if caller is not None and caller.name not in ("main", "Main"):
                return True
    return False


# ---------------------------------------------------------------------------------------------------------
# GS511 - EF Core read tracking / Include chains, JPA EAGER
# ---------------------------------------------------------------------------------------------------------
@detector("GS511", ("csharp", "java"))
def gs511(ctx: FileContext) -> None:
    src = ctx.masked
    if ctx.lang == "java":
        for m in re.finditer(r"fetch\s*=\s*FetchType\.EAGER", src):
            ctx.report("GS511", m.start(), conf="medium", op="association EAGER : chargée même quand inutile")
        return
    ef = _ef_contexts(ctx)
    if ef is None:
        return
    for m in ef.finditer(src):
        off = m.start()
        stmt_end = src.find(";", off)
        chain = src[off:stmt_end if stmt_end > 0 else off + 300]
        if not re.search(r"\.\s*(?:ToList|ToArray|ToDictionary|First|FirstOrDefault|Single|SingleOrDefault|"
                         r"ToListAsync|ToArrayAsync|FirstOrDefaultAsync|SingleOrDefaultAsync)\s*\(", chain):
            continue
        if ctx.in_loop(off):
            continue  # reported as N+1 by db_in_loop
        if re.search(r"\.\s*(?:ToList|ToArray|AsEnumerable)\s*\(\s*\)\s*\.\s*(?:Where|Select|Count|Sum|OrderBy\w*|"
                     r"Any|First\w*)\s*\(", chain):
            continue  # reported by gs503_brace (GS511 + GS503)
        includes = len(re.findall(r"\.\s*Include\s*\(", chain))
        if includes >= 2 and "AsSplitQuery" not in chain:
            ctx.report("GS511", off, conf="low", op="Include multiples sans AsSplitQuery : explosion cartésienne")
        if "AsNoTracking" in chain:
            continue
        fn = ctx.index.named_function(off) or ctx.index.function(off)
        body = ctx.index.body(fn) if fn else src
        if re.search(r"\.\s*(?:SaveChanges|Add|AddRange|Remove|RemoveRange|Update|Attach)\w*\s*\(", body):
            continue
        ctx.report("GS511", off, conf="medium", op="requête en lecture seule suivie par le change tracker "
                                                   "→ AsNoTracking()")
