"""File I/O and logging rules: GS301 (re-open per iteration/request), GS302 (unbuffered I/O),
GS303 (blocking call in async/handler), GS304 (logs in hot loops / eager formatting)."""
from __future__ import annotations

import ast
import re

from ..pyctx import dotted
from ..registry import FileContext, call_rule, detector
from .common import ALL_CODE, C_FAMILY, FILE_READ, JS, args_with_holes, depends_on, local_calls, loop_names, rx

# ---------------------------------------------------------------------------------------------------------
# GS301 - same file opened/read in every iteration (or every request)
# ---------------------------------------------------------------------------------------------------------
_APPEND_OPEN = {
    "python": r"(?<![\w.])open\s*\([^)]*,\s*['\"]a[b+t]?['\"]|\.open\s*\(\s*['\"]a[b+t]?['\"]",
    "javascript": r"\b(?:fs\.)?appendFileSync\s*\(|\b(?:fs\.)?openSync\s*\([^)]*['\"]a\+?['\"]",
    "java": r"new\s+FileWriter\s*\([^;]*,\s*true\s*\)|StandardOpenOption\.APPEND",
    "csharp": r"\bFile\.AppendAll(?:Text|Lines)(?:Async)?\s*\(|new\s+StreamWriter\s*\([^;]*,\s*(?:append\s*:\s*)?true\s*\)",
    "go": r"\bos\.OpenFile\s*\([^)]*O_APPEND",
    "php": r"\bfopen\s*\([^)]*,\s*['\"]a\+?['\"]|\bfile_put_contents\s*\([^;]*FILE_APPEND",
    "rust": r"\.append\s*\(\s*true\s*\)",
}
_APPEND_OPEN["typescript"] = _APPEND_OPEN["javascript"]


@detector("GS301", ALL_CODE + C_FAMILY)
def gs301(ctx: FileContext) -> None:
    lang = ctx.lang
    src = ctx.masked
    fr = rx(FILE_READ, lang)
    seen: set[int] = set()
    ap = _APPEND_OPEN.get(lang)
    if ap:
        for m in re.finditer(ap, src):
            if ctx.in_loop(m.start()):
                seen.add(ctx.line_of(m.start()))
                ctx.report("GS301", m.start(), conf="high", op="ouverture en ajout à chaque itération")
    if fr:
        for m in fr.finditer(src):
            off = m.start()
            if ctx.line_of(off) in seen:
                continue
            loops = ctx.loops(off)
            if lang in C_FAMILY:
                args = ctx.call_args(m.end() - 1)
                path = args.split(",", 1)[0].strip()
                if not re.fullmatch(r'"\s*"|\w+(?:\.\w+)*', path):
                    continue
                if "ofstream" in m[0] and not re.search(r"\bstd\s*::\s*ios(?:_base)?\s*::\s*app\b", args):
                    continue
                if "fopen" in m[0]:
                    lits = ctx.index.literals_in(m.end(), m.end() + len(args))
                    if not lits or not lits[-1].value.startswith(("r", "a")) or "," not in args:
                        continue
                if not loops:
                    continue
            else:
                args = args_with_holes(ctx, src.find("(", m.start(), m.end() + 1)) if "(" in m.group(0) else ""
            if lang == "python" and m.group(0).startswith("."):
                # path.open(...) / path.read_text(): the receiver is the path
                recv = re.search(r"([\w.\[\]]+)\s*$", src[max(0, off - 60):off])
                args = (recv.group(1) if recv else "") + " " + args
            if loops:
                if lang == "php" and re.search(r"(?i)\$\w*(?:url|service|endpoint|api|host|origin|base)", args) or \
                        re.search(r"[\"']https?:", ctx.text[off:off + 120]):
                    continue
                names = loop_names(ctx, loops, off)
                if depends_on(args, names):
                    continue
                seen.add(ctx.line_of(off))
                ctx.report("GS301", off, conf="high", op="même fichier relu à chaque itération")
            elif ctx.in_handler(off) and lang not in JS:
                lits = ctx.index.literals_in(off, off + 200)
                if lits and re.search(r"(?i)config|settings|\.json|\.ya?ml|\.ini|\.toml|calibration|profile",
                                      lits[0].value) or re.search(r"(?i)config|settings|CONFIG", args):
                    seen.add(ctx.line_of(off))
                    ctx.report("GS301", off, conf="medium", op="configuration relue à chaque requête")
    # local helper that reads a file, called in a loop with loop-invariant arguments
    if lang in C_FAMILY:
        return
    for m, name in local_calls(ctx, "file"):
        off = m.start()
        loops = ctx.loops(off)
        if not loops or ctx.line_of(off) in seen:
            continue
        fn = ctx.index.named_function(off)
        if fn is not None and fn.name == name:
            continue
        args = args_with_holes(ctx, m.end() - 1)
        if depends_on(args, loop_names(ctx, loops, off)):
            continue
        ctx.report("GS301", off, conf="high", op=f"{name}() relit le fichier à chaque itération")


# ---------------------------------------------------------------------------------------------------------
# GS302 - unbuffered I/O
# ---------------------------------------------------------------------------------------------------------
@detector("GS302", ("java", "csharp", "go", "rust", "python") + JS)
def gs302(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    if lang == "csharp":
        for m in re.finditer(r"new\s+FileStream\s*\(", src):
            args = ctx.call_args(m.end() - 1)
            if re.search(r"bufferSize\s*:\s*[01]\b|,\s*[01]\s*$", args):
                ctx.report("GS302", m.start(), conf="high", op="FileStream bufferSize 1")
        return
    if lang == "python":
        for m in re.finditer(r"\bos\.write\s*\(|\.flush\s*\(\s*\)", src):
            if ctx.in_loop(m.start()):
                ctx.report("GS302", m.start(), conf="high" if "os.write" in m.group(0) else "medium",
                           op="os.write/flush par élément")
        for m in re.finditer(r"(?<![\w.])open\s*\([^)]*buffering\s*=\s*0", src):
            ctx.report("GS302", m.start(), conf="high", op="buffering=0")
        return
    if lang in JS:
        for m in re.finditer(r"\b(?:fs\.)?writeSync\s*\(", src):
            if ctx.in_loop(m.start()):
                ctx.report("GS302", m.start(), conf="high", op="writeSync par élément")
        return
    decl = {
        "java": r"\b(\w+)\s*=\s*(?:new\s+(?:FileOutputStream|FileInputStream|FileWriter|FileReader|RandomAccessFile)|"
                r"Files\.new(?:Input|Output)Stream)\s*\(",
        "go": r"\b(\w+)\s*,\s*\w+\s*:?=\s*os\.(?:Create|OpenFile|Open)\s*\(",
        "rust": r"\blet\s+(?:mut\s+)?(\w+)\s*=\s*(?:std::fs::)?(?:File::create|File::open|OpenOptions::new\(\)[^;]*\.open)\s*\(",
    }[lang]
    for m in re.finditer(decl, src):
        name = m.group(1)
        fn = ctx.index.function(m.start())
        body = src[m.end():(fn.end if fn else len(src))]
        if lang == "java" and re.search(r"new\s+Buffered\w+\s*\(\s*$", src[max(0, m.start() - 40):m.start()]):
            continue
        wrapped = {"java": r"new\s+Buffered\w+\s*\(\s*" + re.escape(name) + r"\b",
                   "go": r"bufio\.New(?:Writer|Reader|Scanner)\w*\s*\(\s*" + re.escape(name) + r"\b",
                   "rust": r"Buf(?:Writer|Reader)::(?:new|with_capacity)\s*\([^;]*\b" + re.escape(name) + r"\b"}[lang]
        if re.search(wrapped, body):
            continue
        use = {"java": r"(?<![\w.])" + re.escape(name) + r"\s*\.\s*(?:write|read)\s*\(",
               "go": r"(?<![\w.])" + re.escape(name) + r"\s*\.\s*(?:Write|WriteString|Read)\s*\(|"
                     r"\bfmt\.Fprint\w*\s*\(\s*" + re.escape(name) + r"\b",
               "rust": r"(?<![\w.])" + re.escape(name) + r"\s*\.\s*(?:write_all|write|read)\s*\(|"
                       r"\bwrite(?:ln)?!\s*\(\s*" + re.escape(name) + r"\b"}[lang]
        for um in re.finditer(use, body):
            off = m.end() + um.start()
            if ctx.in_loop(off):
                ctx.report("GS302", off, conf="high", op="écriture/lecture non bufferisée par élément")
                break


# ---------------------------------------------------------------------------------------------------------
# GS303 - blocking synchronous call in async context / request handler
# ---------------------------------------------------------------------------------------------------------
call_rule("GS303", JS, r"\b(?:fs\.)?(?:readFileSync|writeFileSync|appendFileSync|existsSync|readdirSync|statSync|"
                       r"mkdirSync|copyFileSync|unlinkSync|execSync|spawnSync|execFileSync|pbkdf2Sync|scryptSync|"
                       r"gzipSync|gunzipSync|deflateSync|inflateSync|brotliCompressSync)\s*\(",
          where="async", needles=("Sync",),
          guard=lambda ctx, m: "high" if ctx.in_handler(m.start()) else (_awaiting_fn(ctx, m.start()) and "medium"))


def _awaiting_fn(ctx: FileContext, off: int) -> bool:
    """The enclosing async function really awaits something (otherwise ``async`` is decorative)."""
    fn = ctx.index.function(off)
    return fn is None or bool(re.search(r"\bawait\b|\.then\s*\(", ctx.index.body(fn)))

call_rule("GS303", ("csharp",), r"\.\s*(?:GetAwaiter\s*\(\s*\)\s*\.\s*GetResult\s*\(\s*\)|Wait\s*\(\s*\))|"
                                r"\.\s*Result\b(?!\s*=)|\bThread\.Sleep\s*\(", where="async",
          needles=("GetResult", "Wait", "Result", "Thread.Sleep"),
          guard=lambda ctx, m: "high" if (ctx.index.in_async(m.start()) or ctx.in_handler(m.start())) else False)
call_rule("GS303", ("csharp",), r"\bFile\.(?:ReadAllText|ReadAllLines|ReadAllBytes|WriteAllText|WriteAllBytes)\s*\(",
          where="async", conf="medium", needles=("File.",))
call_rule("GS303", ("rust",), r"\b(?:std::)?thread::sleep\s*\(|\bstd::fs::\w+\s*\(|\breqwest::blocking\b",
          where="async", needles=("thread::sleep", "std::fs", "blocking"))


@detector("GS303", ("python",))
def gs303_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    blocking = {"time.sleep": "high", "sleep": "medium", "requests.get": "high", "requests.post": "high",
                "requests.put": "high", "requests.delete": "high", "requests.request": "high",
                "requests.patch": "high", "urllib.request.urlopen": "high", "urlopen": "high",
                "subprocess.run": "high", "subprocess.call": "high", "subprocess.check_output": "high",
                "open": "medium", "sqlite3.connect": "medium", "socket.create_connection": "high"}
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.AsyncFunctionDef):
            continue
        for node in ast.walk(fn):
            if isinstance(node, (ast.FunctionDef, ast.Lambda)) and node is not fn:
                continue
            if isinstance(node, ast.Call):
                name = dotted(node.func)
                conf = blocking.get(name)
                if conf:
                    ctx.report("GS303", idx.off(node), conf=conf, op=name + "()")  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------------------------------------
# GS304 - logs/prints in hot loops, eager formatting
# ---------------------------------------------------------------------------------------------------------
_LOG_CALL = {
    "python": r"\b(?:logger|logging|log|_log|_logger|LOG|LOGGER)\.(debug|info|warning|warn|error|trace|exception)\s*\(|"
              r"(?<![\w.])(print)\s*\(",
    "javascript": r"\bconsole\.(log|debug|info|warn|trace)\s*\(|\b(?:logger|log|_logger)\.(debug|info|trace|verbose|"
                  r"warn)\s*\(",
    "java": r"\bSystem\.(?:out|err)\.(print(?:ln|f)?)\s*\(|\b(?:logger|log|LOG|LOGGER)\.(debug|info|trace|warn)\s*\(",
    "csharp": r"\bConsole\.(Write(?:Line)?)\s*\(|\b(?:_?logger|_log|Log)\.(Log(?:Debug|Information|Trace|Warning)?)\s*\(|"
              r"\bDebug\.(WriteLine)\s*\(",
    "go": r"\bfmt\.(Print(?:ln|f)?)\s*\(|\blog\.(Print(?:ln|f)?)\s*\(|\b(?:logger|log|slog)\.(Debug|Info)\s*\(",
    "rust": r"\b(println|eprintln|print|debug|info|trace)!\s*\(",
    "php": r"\b(error_log|syslog)\s*\(|\b(?:\$logger|\$this->logger|Log::)\s*(?:->)?(debug|info)\s*\(",
}
_LOG_CALL["typescript"] = _LOG_CALL["javascript"]
_EAGER = {
    "python": r"^\s*(?:f[\"']|[rb]?f[\"']|[\"'][^\"']*[\"']\s*%|[\"'][^\"']*[\"']\s*\.\s*format\s*\(|[\"'][^\"']*[\"']\s*\+)",
    "javascript": r"^\s*`[^`]*\$\{|^\s*[\"'][^\"']*[\"']\s*\+|JSON\.stringify",
    "java": r"^\s*\"[^\"]*\"\s*\+|String\.format\s*\(",
    "csharp": r"^\s*\$@?\"|^\s*\"[^\"]*\"\s*\+|string\.Format\s*\(",
    "go": r"fmt\.Sprintf\s*\(",
    "rust": r"format!\s*\(",
    "php": r"^\s*sprintf\s*\(|^\s*[\"'][^\"']*[\"']\s*\.|^\s*\"[^\"]*\{?\$",
}
_EAGER["typescript"] = _EAGER["javascript"]


_GUARD = re.compile(r"(?i)\bif\b.*(?:isEnabledFor|is_?debug_?enabled|debugEnabled|IsEnabled|isLoggable|"
                    r"isTraceEnabled|isInfoEnabled|\bDEBUG\b|\bverbose\b)")


def _python_cli_prints(ctx: FileContext) -> set[int]:
    tree = ctx.tree
    if not isinstance(tree, ast.Module):
        return set()
    idx = ctx.index
    guards: set[ast.stmt] = set()
    entry_names: set[str] = set()
    for stmt in tree.body:
        if not isinstance(stmt, ast.If) or not isinstance(stmt.test, ast.Compare):
            continue
        test = stmt.test
        if len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq):
            continue
        left, right = test.left, test.comparators[0]
        if isinstance(left, ast.Constant):
            left, right = right, left
        if not (isinstance(left, ast.Name) and left.id == "__name__" and
                isinstance(right, ast.Constant) and right.value == "__main__"):
            continue
        guards.update(stmt.body)
        for action in stmt.body:
            call = action.value if isinstance(action, ast.Expr) else action.exc if isinstance(action, ast.Raise) else None
            if not isinstance(call, ast.Call):
                continue
            if dotted(call.func) in ("sys.exit", "SystemExit") and len(call.args) == 1:
                call = call.args[0]
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name):
                entry_names.add(call.func.id)

    entry_points = {stmt for stmt in tree.body if isinstance(stmt, ast.FunctionDef) and stmt.name in entry_names}
    if not guards:
        return set()
    prints: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or node.func.id != "print":
            continue
        off = idx.off(node)
        loops = ctx.loops(off)
        if len(loops) != 1 or not isinstance(loops[0].extra.get("node"), ast.For):
            continue
        for parent in idx.enclosing_nodes(node):
            if parent in guards or parent in entry_points:
                prints.add(off)
                break
            if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                break
    return prints


@detector("GS304", ALL_CODE)
def gs304(ctx: FileContext) -> None:
    lang = ctx.lang
    pat = re.compile(_LOG_CALL[lang])
    eager = re.compile(_EAGER[lang])
    src = ctx.masked
    cli_prints = _python_cli_prints(ctx) if lang == "python" else set()
    for m in pat.finditer(src):
        off = m.start()
        if off in cli_prints:
            continue
        level = next((g for g in m.groups() if g), "").lower()
        paren = src.find("(", m.end() - 1)
        raw_args = ctx.call_args(paren, masked=False)
        is_eager = bool(eager.search(raw_args))
        in_loop = ctx.in_loop(off)
        ln = ctx.line_of(off)
        guard_zone = "\n".join(ctx.index.line_text(i) for i in range(max(1, ln - 2), ln))
        if _GUARD.search(guard_zone):
            continue
        is_print = level in ("print", "println", "printf", "write", "writeline", "log") and \
            not re.search(r"(?i)logger|log\.|_log", m.group(0)) or lang == "javascript" and "console" in m.group(0)
        debugish = level in ("debug", "trace", "logdebug", "logtrace", "verbose", "info", "loginformation") or \
            lang == "php" and level in ("error_log", "syslog")
        if in_loop:
            if is_eager and (debugish or not is_print):
                ctx.report("GS304", off, conf="high", op="log formaté à chaque itération")
            elif debugish and not is_print:
                lazy = lang == "python" and "%" in raw_args or lang in ("java", "csharp") and "{" in raw_args
                ctx.report("GS304", off, conf="low" if lazy else "medium", op="log à chaque itération")
            elif is_print:
                ctx.report("GS304", off, conf="low", op="affichage à chaque itération")
        elif is_eager and level in ("debug", "trace", "logdebug", "logtrace"):
            ctx.report("GS304", off, conf="low", op="formatage eager d'un log debug")
