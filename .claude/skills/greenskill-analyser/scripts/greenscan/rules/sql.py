"""SQL rules on ``.sql`` files and SQL embedded in string literals of application code:
GS502 (SELECT *), GS505 (list without LIMIT), GS506 (non-sargable predicate), GS508 (ORDER BY RAND /
COUNT for existence), GS510 (cursor / scalar UDF), GS509 (project-wide: filtered column without index)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..lexer import Literal, mask
from ..model import Finding
from ..registry import FileContext, detector, project_detector
from .common import ALL_CODE

_SQL_LIKE = re.compile(r"^\s*(?:SELECT\b[\s\S]*\bFROM\b|INSERT\s+INTO\b|UPDATE\s+\S+\s+SET\b|DELETE\s+FROM\b|"
                       r"WITH\s+\w+\s+AS\s*\(|CREATE\s+(?:UNIQUE\s+)?(?:TABLE|INDEX)\b|DECLARE\b|MERGE\b)", re.I)


@dataclass
class Stmt:
    """One SQL statement located in a file."""

    masked: str          # string literals blanked (inner SQL quotes)
    raw: str
    base: int            # offset of ``raw[0]`` in the file text
    literals: list       # literals inside the statement (offsets relative to raw)
    embedded: bool


def _split(masked: str, raw: str, base: int, lits: list, embedded: bool) -> list[Stmt]:
    out = []
    pos = 0
    for m in re.finditer(r";|^\s*GO\s*$", masked, re.M | re.I):
        end = m.start()
        if masked[pos:end].strip():
            out.append(Stmt(masked[pos:end], raw[pos:end], base + pos,
                            [_shift(l, pos) for l in lits if pos <= l.start < end], embedded))
        pos = m.end()
    if masked[pos:].strip():
        out.append(Stmt(masked[pos:], raw[pos:], base + pos, [_shift(l, pos) for l in lits if l.start >= pos],
                        embedded))
    return out


def _shift(lit: Literal, delta: int) -> Literal:
    return Literal(lit.start - delta, lit.end - delta, lit.value, lit.kind)


def statements(ctx: FileContext) -> list[Stmt]:
    """SQL statements of the file (whole file for .sql, SQL-looking literals otherwise)."""
    if "sql_stmts" in ctx.cache:
        return ctx.cache["sql_stmts"]
    out: list[Stmt] = []
    if ctx.lang == "sql":
        out = _split(ctx.masked, ctx.text, 0, list(ctx.index.literals), False)
    else:
        for lit in ctx.index.literals:
            if lit.kind in ("regex", "char") or len(lit.value) < 12 or not _SQL_LIKE.search(lit.value):
                continue
            raw = lit.value
            base = ctx.text.find(raw, lit.start) if raw else -1
            if base < 0:
                continue
            m_masked, m_lits = mask(raw, "sql")
            out.extend(_split(m_masked, raw, base, m_lits, True))
    ctx.cache["sql_stmts"] = out
    return out


def _report(ctx: FileContext, rule: str, st: Stmt, rel_off: int, conf: str, op: str = "", **kw) -> None:
    ctx.report(rule, st.base + rel_off, conf=conf, op=op, **kw)


def _clauses_after_where(masked: str) -> list[tuple[int, int]]:
    """Spans (relative) of WHERE / ON / HAVING predicates."""
    spans = []
    for m in re.finditer(r"\b(WHERE|ON|HAVING)\b", masked, re.I):
        if m.group(1).upper() == "ON" and re.search(r"\b(?:INDEX\s+[\w.\"`\[\]]+|TRIGGER\s+[\w.]+\s+\w+(?:\s+\w+)?|"
                                                    r"CONFLICT|GRANT\s+[\w, ]+)\s*$",
                                                    masked[max(0, m.start() - 120):m.start()], re.I):
            continue
        end_m = re.compile(r"\b(?:GROUP\s+BY|ORDER\s+BY|LIMIT|HAVING|UNION|WINDOW|FETCH|OFFSET|RETURNING|"
                           r"(?:LEFT|RIGHT|INNER|FULL|CROSS)?\s*JOIN|WHERE)\b", re.I).search(masked, m.end())
        spans.append((m.end(), end_m.start() if end_m else len(masked)))
    return spans


_FUNC_ON_COL = re.compile(
    r"\b(UPPER|LOWER|YEAR|MONTH|DAY|DATE|SUBSTRING|SUBSTR|LEFT|RIGHT|TRIM|LTRIM|RTRIM|CAST|CONVERT|DATEPART|"
    r"DATE_FORMAT|DATE_TRUNC|strftime|COALESCE|ISNULL|IFNULL|NVL|ABS|ROUND|LENGTH|LEN|TO_CHAR|EXTRACT|CONCAT|"
    r"REPLACE)\s*\(\s*(?:[\w$]+\s+FROM\s+)?([A-Za-z_][\w.]*)\s*(?:[,)]|AS\b)[^=<>!]{0,60}?\)?\s*"
    r"(=|<>|!=|<=|>=|<|>|\bLIKE\b|\bIN\b|\bBETWEEN\b)", re.I)


@detector(("GS502", "GS505", "GS506", "GS508", "GS509", "GS510"), ("sql",) + ALL_CODE)
def sql_rules(ctx: FileContext) -> None:
    for st in statements(ctx):
        sm = st.masked
        head = sm.lstrip()
        lead = len(sm) - len(head)
        # GS502 — SELECT *
        for m in re.finditer(r"\bSELECT\s+(?:DISTINCT\s+)?(?:TOP\s*\(?\s*\d+\s*\)?\s+)?((?:[A-Za-z_]\w*\.)?\*)", sm, re.I):
            before = sm[max(0, m.start() - 30):m.start()]
            if re.search(r"\bEXISTS\s*\(\s*$", before, re.I):
                continue
            _report(ctx, "GS502", st, m.start(1), "high")
        # GS508 — ORDER BY RAND() / COUNT(*) used as existence test
        for m in re.finditer(r"\bORDER\s+BY\s+(?:RAND|RANDOM|NEWID|DBMS_RANDOM\.VALUE)\s*\(\s*\)", sm, re.I):
            _report(ctx, "GS508", st, m.start(), "high",
                    op="ORDER BY RAND() : trie toute la table pour tirer une ligne")
        for m in re.finditer(r"\bCOUNT\s*\(\s*(?:\*|1|\w+)\s*\)\s*(?:>|>=|<>|!=|=)\s*[01]\b|"
                             r"\(\s*SELECT\s+COUNT\s*\(\s*(?:\*|1)\s*\)[^()]*\)\s*(?:>|>=|<>|!=|=)\s*[01]\b", sm, re.I):
            _report(ctx, "GS508", st, m.start(), "high",
                    op="COUNT(*) pour tester l'existence : compte toutes les lignes au lieu de s'arrêter à la première")
        # GS510 — cursors / scalar UDF in predicates
        for m in re.finditer(r"\bDECLARE\s+@?\w+\s+(?:INSENSITIVE\s+|SCROLL\s+)?CURSOR\b", sm, re.I):
            _report(ctx, "GS510", st, m.start(), "high", op="curseur ligne à ligne")
        for a, b in _clauses_after_where(sm):
            for m in re.finditer(r"\b(?:dbo|[a-z_]\w*)\.([A-Za-z_]\w*)\s*\(", sm[a:b]):
                if re.match(r"(?i)(?:COUNT|SUM|MAX|MIN|AVG|COALESCE|LOWER|UPPER)$", m.group(1)):
                    continue
                _report(ctx, "GS510", st, a + m.start(), "high", op="UDF scalaire dans le prédicat (appelée par ligne)")
        if ctx.lang == "sql":
            for m in re.finditer(r"\bFOR\s+\w+\s+IN\s+(?:SELECT|EXECUTE)\b[\s\S]*?\bLOOP\b", sm, re.I):
                _report(ctx, "GS510", st, m.start(), "medium", op="boucle PL/pgSQL ligne à ligne")
        # GS506 — non-sargable predicates
        for a, b in _clauses_after_where(sm):
            seg = sm[a:b]
            for m in _FUNC_ON_COL.finditer(seg):
                col = m.group(2)
                if col.startswith(("@", ":", "$")) or re.match(r"^\d", col) or col.upper() in ("NULL", "CURRENT_DATE",
                                                                                              "NOW"):
                    continue
                _report(ctx, "GS506", st, a + m.start(), "high", op=f"{m.group(1).upper()}() sur la colonne {col}")
            for m in re.finditer(r"\bLIKE\s+(['\"])", seg, re.I):
                lit_off = a + m.end() - 1
                lit = next((l for l in st.literals if l.start == lit_off), None)
                val = lit.value if lit else st.raw[lit_off + 1:lit_off + 3]
                if val.startswith("%"):
                    _report(ctx, "GS506", st, a + m.start(), "high", op="LIKE '%…' (joker en tête)")
            for m in re.finditer(r"\bLIKE\s+(?:CONCAT\s*\(\s*'%|'%'\s*\|\|)", seg, re.I):
                _report(ctx, "GS506", st, a + m.start(), "high", op="LIKE '%' || … (joker en tête)")
        # GS505 — list query without LIMIT
        if not st.embedded and re.match(r"(?i)SELECT\b", head) and re.search(r"\bFROM\b", sm, re.I) and \
                not re.search(r"\b(?:LIMIT|TOP|FETCH\s+(?:FIRST|NEXT)|ROWNUM|OFFSET)\b", sm, re.I) and \
                not re.search(r"\bINTO\s+[@:]?\w", sm[:sm.upper().find("FROM")], re.I):
            sel_list = sm[:re.search(r"\bFROM\b", sm, re.I).start()]
            aggregate = re.search(r"\b(?:COUNT|SUM|AVG|MIN|MAX)\s*\(", sel_list, re.I) and \
                not re.search(r"\bGROUP\s+BY\b", sm, re.I)
            if not aggregate and re.search(r"\bORDER\s+BY\b", sm, re.I):
                _report(ctx, "GS505", st, lead, "high" if not st.embedded else "medium",
                        message="Requête de liste triée sans LIMIT/pagination : volume transféré non borné")
            elif not aggregate and not st.embedded and not re.search(r"\b(?:WHERE|GROUP\s+BY)\b", sm, re.I):
                _report(ctx, "GS505", st, lead, "medium")
        if ctx.project is not None:
            ctx.project.sql_statements.append((ctx.rel, ctx.lang, st, ctx.index))


# ---------------------------------------------------------------------------------------------------------
# GS509 — columns filtered/joined without an index (project-wide)
# ---------------------------------------------------------------------------------------------------------
_IDENT = r"[A-Za-z_][\w]*"


def _norm(name: str) -> str:
    return name.split(".")[-1].strip('"`[]').lower()


@project_detector("GS509", ("sql", "python", "javascript", "typescript", "java", "csharp", "go", "php", "rust"))
def gs509(project) -> list[Finding]:
    tables: dict[str, set[str]] = {}
    indexed_all: set[tuple[str, str]] = set()
    file_tables: dict[str, set[str]] = {}            # rel -> tables created in that file
    file_indexed: dict[str, set[tuple[str, str]]] = {}
    for rel, lang, st, idx in project.sql_statements:
        sm = st.masked
        indexed = file_indexed.setdefault(rel, set())
        for m in re.finditer(r"\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.\"`\[\]]+)\s*\(", sm, re.I):
            t = _norm(m.group(1))
            body_start = m.end()
            depth, j = 1, body_start
            while j < len(sm) and depth:
                depth += {"(": 1, ")": -1}.get(sm[j], 0)
                j += 1
            body = sm[body_start:j - 1]
            cols = set()
            for part in re.split(r",(?![^()]*\))", body):
                p = part.strip()
                cm = re.match(r"([\w\"`\[\]]+)\s+\w+", p)
                if cm and cm.group(1).upper() not in ("PRIMARY", "UNIQUE", "CONSTRAINT", "FOREIGN", "CHECK", "INDEX", "KEY"):
                    col = _norm(cm.group(1))
                    cols.add(col)
                    if re.search(r"\bPRIMARY\s+KEY\b|\bUNIQUE\b", p, re.I):
                        indexed.add((t, col))
                km = re.match(r"(?:CONSTRAINT\s+\w+\s+)?(?:PRIMARY\s+KEY|UNIQUE(?:\s+(?:KEY|INDEX))?|"
                              r"(?:FULLTEXT\s+)?(?:INDEX|KEY)(?:\s+[\w\"`]+)?)\s*\(\s*([\w\"`]+)", p, re.I)
                if km:
                    indexed.add((t, _norm(km.group(1))))
            tables[t] = tables.get(t, set()) | cols
            file_tables.setdefault(rel, set()).add(t)
        for m in re.finditer(r"\bCREATE\s+(?:UNIQUE\s+)?(?:CLUSTERED\s+|NONCLUSTERED\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?"
                             r"[\w.\"`]+\s+ON\s+([\w.\"`\[\]]+)\s*(?:USING\s+\w+\s*)?\(\s*([\w\"`\[\]]+)", sm, re.I):
            indexed.add((_norm(m.group(1)), _norm(m.group(2))))
    for s in file_indexed.values():
        indexed_all |= s
    if not tables:
        return []
    out: list[Finding] = []
    seen: set[tuple[str, int, str]] = set()
    for rel, lang, st, idx in project.sql_statements:
        sm = st.masked
        if not re.match(r"(?is)\s*(?:SELECT|UPDATE|DELETE|WITH)\b", sm):
            continue
        alias: dict[str, str] = {}
        for m in re.finditer(r"\b(?:FROM|JOIN|UPDATE)\s+([\w.\"`]+)(?:\s+(?:AS\s+)?(?!WHERE|JOIN|ON|LEFT|RIGHT|INNER|"
                             r"GROUP|ORDER|LIMIT|SET|CROSS|FULL)(" + _IDENT + r"))?", sm, re.I):
            t = _norm(m.group(1))
            alias[t] = t
            if m.group(2):
                alias[m.group(2).lower()] = t
        from_tables = [t for t in alias.values() if t in tables]
        if not from_tables:
            continue
        for a, b in _clauses_after_where(sm):
            seg = sm[a:b]
            for m in re.finditer(r"(?:(" + _IDENT + r")\.)?(" + _IDENT + r")\s*(?:=(?!=)|\bIN\s*\()|"
                                 r"=\s*(?:(" + _IDENT + r")\.)(" + _IDENT + r")\b", seg, re.I):
                qual, col = (m.group(1), m.group(2)) if m.group(2) else (m.group(3), m.group(4))
                col_l = col.lower()
                if qual:
                    t = alias.get(qual.lower())
                else:
                    cands = [t for t in set(from_tables) if col_l in tables.get(t, set())]
                    t = cands[0] if len(cands) == 1 else None
                # a schema declared in the same file is authoritative for that file (self-contained scripts)
                indexed = file_indexed.get(rel, set()) if t in file_tables.get(rel, set()) else indexed_all
                if not t or t not in tables or col_l not in tables[t] or (t, col_l) in indexed:
                    continue
                if re.match(r"\s*(?:=|IN\s*\()\s*(?:0|1|TRUE|FALSE|'[^']{0,1}')\s*(?:\)|\b|$)",
                            seg[m.end(2) if m.group(2) else m.end():], re.I) or \
                        re.search(r"(?i)^(?:is_|has_)|(?:verified|active|enabled|deleted|published|status|flag)$",
                                  col_l):
                    continue  # low-cardinality / boolean column: an index rarely helps
                off = st.base + a + m.start()
                line = idx.line_of(off)
                key = (rel, line, f"{t}.{col_l}")
                if key in seen:
                    continue
                seen.add(key)
                f = Finding(rule="GS509", file=rel, line=line, column=idx.col_of(off), language=lang,
                            message=f"Colonne {t}.{col_l} utilisée en WHERE/JOIN sans index déclaré : parcours "
                                    f"complet de table à chaque requête",
                            fix=f"CREATE INDEX idx_{t}_{col_l} ON {t}({col_l}); (vérifier avec EXPLAIN)",
                            confidence="medium", detection="heuristic")
                out.append(f)
    # one finding per line
    by_line: dict[tuple[str, int], Finding] = {}
    for f in out:
        by_line.setdefault((f.file, f.line), f)
    return list(by_line.values())
