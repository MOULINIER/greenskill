"""Rust rules for temporary ownership, formatting and synchronization in loops."""
from __future__ import annotations

import re

from ..lexer import Region
from ..registry import FileContext, detector

_IDENT = r"[A-Za-z_]\w*"
_RECEIVER = rf"(?<![\w.:])(?P<name>{_IDENT})\s*\.\s*"
_STRING = r"(?:(?:::)?(?:std|alloc)::string::)?String"
_STRING_CTOR = _STRING + r"::(?:new|from|with_capacity)\s*\("
_VEC = r"(?:(?:::)?(?:std|alloc)::vec::)?Vec"
_RUST_REF = r"&\s*(?:'[A-Za-z_]\w*\s+)?"
_PRIMITIVE = r"(?:[iu](?:8|16|32|64|128|size)|f(?:32|64)|bool|char)"
_LET = re.compile(r"\blet\s+([^;=]+?)\s*=(?!=|>)")
_MACRO_BODY = re.compile(r"(?:\bmacro_rules!\s*\w+|\w+\s*!)\s*$")


def _direct_for(ctx: FileContext, off: int) -> Region | None:
    """Only match the statements of an explicit for loop, away from deferred code."""
    loops = ctx.loops(off)
    if not loops or not loops[0].head.startswith("for "):
        return None
    loop = loops[0]
    chain = ctx.index.chain(off)
    if chain[0] is not loop or any(_MACRO_BODY.search(r.head) for r in chain):
        return None
    # A closure with an expression body does not get its own brace region.
    start = ctx.masked.rfind(";", loop.start, off)
    if "|" in ctx.masked[max(start, loop.start) + 1:off]:
        return None
    return loop


def _binding(ctx: FileContext, off: int, name: str) -> tuple[int, str] | None:
    """Find a simple binding, abandoning its type if a later pattern shadows it."""
    fn = ctx.index.named_function(off)
    if fn is None or any(name in loop.loop_vars for loop in ctx.index.loops(off, include_small=True)):
        return None
    src = ctx.masked
    scope = ctx.index.chain(off)
    key = ("rust_native_lets", fn.start)
    if key not in ctx.cache:
        ctx.cache[key] = list(_LET.finditer(src, fn.start, fn.end))
    for declaration in reversed(ctx.cache[key]):
        if declaration.start() >= off:
            continue
        pattern = re.split(r"(?<!:):(?!:)", declaration.group(1), maxsplit=1)[0]
        if not re.search(rf"\b{re.escape(name)}\b", pattern):
            continue
        declaration_scope = ctx.index.chain(declaration.start())
        if not declaration_scope or not any(r is declaration_scope[0] for r in scope):
            continue
        if re.fullmatch(rf"(?:mut\s+)?{re.escape(name)}", pattern.strip()):
            # Include enough of the initializer to recognize a standard constructor.
            end = src.find(";", declaration.end(), off)
            if end != -1:
                return declaration.start(), src[declaration.start():end]
        return None
    header = src[fn.head_start:fn.start]
    parameter = re.search(rf"[(,]\s*((?:mut\s+)?{re.escape(name)}\s*:[^=]+)", header)
    if parameter is not None:
        return fn.head_start, parameter.group(1)
    return None


def _std_name_shadowed(ctx: FileContext, name: str) -> bool:
    # Rust prelude names can be replaced by a local type or an import.
    key = ("rust_native_shadowed", name)
    if key not in ctx.cache:
        type_decl = rf"\b(?:struct|enum|type|trait|union)\s+{name}\b|\bfn\s+\w+\s*<[^>]*\b{name}\b"
        shadowed = bool(re.search(type_decl, ctx.masked))
        for imp in re.finditer(r"\buse\s+([^;]+);", ctx.masked):
            path = imp[1].strip()
            if re.search(rf"(?:\bas\s+|::|[{{,])\s*{name}\s*(?:[,}}]|$)", path) and not re.fullmatch(
                rf"(?:::)?(?:std|alloc)::(?:string|vec|sync)::(?:{name}|\{{[^}}]*\b{name}\b[^}}]*\}})", path
            ):
                shadowed = True
        ctx.cache[key] = shadowed
    return ctx.cache[key]


def _stdlib_sync_type(ctx: FileContext, name: str, path: str) -> bool:
    if path != name:
        return True
    return not _std_name_shadowed(ctx, name) and bool(re.search(
        rf"\buse\s+(?:::)?std::sync::(?:{name}|\{{[^}}]*\b{name}\b\s*(?:,|\}})[^;]*)\s*;",
        ctx.masked,
    ))


def _plain_constructor(ctx: FileContext, offset: int, decl: str, open_paren: int) -> bool:
    after_args = open_paren + 1 + len(ctx.call_args(offset + open_paren))
    return decl[after_args:].strip() == ")"


_COPY_VIEW = re.compile(
    _RECEIVER + r"(?P<copy>clone|to_owned|to_string|to_vec)\s*\(\s*\)\s*\.\s*(?P<view>as_str|as_slice)\s*\(\s*\)"
    r"(?!\s*\.\s*(?:as_ptr|as_ptr_range)\s*\()"
)


@detector("GS120", ("rust",))
def invariant_copy_for_borrow(ctx: FileContext) -> None:
    for call in _COPY_VIEW.finditer(ctx.masked):
        off = call.start()
        loop = _direct_for(ctx, off)
        if loop is None:
            continue
        name, copy, view = call.group("name", "copy", "view")
        binding = _binding(ctx, off, name)
        if binding is None or binding[0] >= loop.head_start:
            continue
        start, decl = binding
        prefix = rf"(?:let\s+)?{re.escape(name)}\s*"
        if view == "as_str":
            typed = re.match(prefix + rf":\s*(?:{_RUST_REF})?{_STRING}\b", decl)
            ctor = re.match(prefix + rf"=\s*{_STRING_CTOR}", decl)
            string = typed or ctor and _plain_constructor(ctx, start, decl, ctor.end() - 1)
            str_slice = copy in ("to_owned", "to_string") and re.match(prefix + rf":\s*{_RUST_REF}str\b", decl)
            if copy == "to_vec" or not (str_slice or string and not _std_name_shadowed(ctx, "String")):
                continue
            borrow = name if str_slice else f"{name}.as_str()"
        else:
            # Clone on an arbitrary element type can have observable side effects.
            vec = re.match(prefix + rf":\s*(?:{_RUST_REF})?{_VEC}\s*<\s*{_PRIMITIVE}\s*>", decl)
            slice_type = copy == "to_vec" and re.match(prefix + rf":\s*{_RUST_REF}\[\s*{_PRIMITIVE}\s*\]", decl)
            if copy == "to_string" or not (slice_type or vec and not _std_name_shadowed(ctx, "Vec")):
                continue
            borrow = name if slice_type else f"{name}.as_slice()"
        ctx.report("GS120", off, conf="high", message=f".{copy}() recopie une valeur stable pour un simple emprunt.",
                   fix=f"Emprunter directement avec `{borrow}`.")


_PUSH_FORMAT = re.compile(_RECEIVER + r"push_str\s*\(\s*&\s*(?P<qualifier>(?:(?:::)?std::)?)format!\s*\(")


@detector("GS121", ("rust",))
def append_formatted_string(ctx: FileContext) -> None:
    for call in _PUSH_FORMAT.finditer(ctx.masked):
        off = call.start()
        if _direct_for(ctx, off) is None:
            continue
        if not call["qualifier"] and re.search(r"\bmacro_rules!\s*format\b|\buse\b[^;]*\bformat\b", ctx.masked):
            continue
        name = call["name"]
        binding = _binding(ctx, off, name)
        if binding is None or _std_name_shadowed(ctx, "String"):
            continue
        offset, decl = binding
        prefix = rf"(?:let\s+)?(?:mut\s+)?{name}\s*"
        typed = re.match(prefix + rf":\s*(?:{_RUST_REF}mut\s+)?{_STRING}\b", decl)
        ctor = re.match(prefix + rf"=\s*{_STRING_CTOR}", decl)
        if not (typed or ctor and _plain_constructor(ctx, offset, decl, ctor.end() - 1)):
            continue
        start = call.end() - 1
        args = ctx.call_args(start)
        end = call.end() + len(args)
        if not re.match(r"\)\s*\)\s*;", ctx.masked[end:]):
            continue
        # The formatter must not read or mutate the destination, including implicit captures.
        if re.search(rf"\b{name}\b", ctx.text[call.end():end]):
            continue
        ctx.report("GS121", off, conf="high", message="format! crée une chaîne temporaire copiée par push_str.",
                   fix="Importer std::fmt::Write et formater directement dans la chaîne avec write!.")


_ARC_VIEW = re.compile(rf"(?<![\w.])(?P<path>(?:(?:::)?std::sync::)?Arc)::clone\s*\(\s*&?\s*"
                       rf"(?P<name>{_IDENT})\s*\)\s*\.\s*as_ref\s*\(\s*\)")


@detector("GS122", ("rust",))
def arc_clone_for_borrow(ctx: FileContext) -> None:
    for call in _ARC_VIEW.finditer(ctx.masked):
        if _direct_for(ctx, call.start()) is None:
            continue
        if ctx.masked[max(0, call.start() - 2):call.start()] == "::":
            continue
        if not _stdlib_sync_type(ctx, "Arc", call["path"]):
            continue
        ctx.report("GS122", call.start(), conf="high",
                   message="Ce clone d’Arc modifie le compteur atomique pour un simple emprunt.",
                   fix=f"Emprunter la valeur avec `{call['name']}.as_ref()`.")


_MUTEX_LOCK = re.compile(r"\*\s*" + _RECEIVER + r"lock\s*\(\s*\)\s*\.\s*unwrap\s*\(\s*\)")
_MUTEX = r"(?:(?:::)?std::sync::)?Mutex"


@detector("GS123", ("rust",))
def exclusive_mutex_in_loop(ctx: FileContext) -> None:
    for call in _MUTEX_LOCK.finditer(ctx.masked):
        off = call.start()
        loop = _direct_for(ctx, off)
        if loop is None:
            continue
        name = call["name"]
        binding = _binding(ctx, off, name)
        if binding is None or binding[0] >= loop.head_start:
            continue
        decl = binding[1]
        mutex = re.match(rf"(?:mut\s+)?{name}\s*:\s*{_RUST_REF}mut\s+(?P<param>{_MUTEX})\s*<|"
                         rf"let\s+mut\s+{name}\s*=\s*(?P<local>{_MUTEX})::new\s*\(", decl)
        if mutex is None:
            continue
        if not _stdlib_sync_type(ctx, "Mutex", mutex["param"] or mutex["local"]):
            continue
        if mutex["local"] and not _plain_constructor(ctx, binding[0], decl, mutex.end() - 1):
            continue
        ctx.report("GS123", call.start("name"), conf="high",
                   message="Le mutex est accessible exclusivement mais lock() prend le verrou à chaque tour.",
                   fix="Utiliser get_mut().unwrap() pour emprunter la valeur sans verrouillage.")


_RUST_CONCAT = re.compile(
    rf"(?<![\w.:])(?P<target>{_IDENT})\s*=\s*(?:(?:std::)?format!\s*\(|"
    rf"(?P=target)\s*\.\s*clone\s*\(\s*\)\s*\+\s*)"
)


@detector("GS101", ("rust",))
def concat_copies_prefix(ctx: FileContext) -> None:
    for call in _RUST_CONCAT.finditer(ctx.masked):
        loops = ctx.loops(call.start())
        if not loops:
            continue
        target = call["target"]
        loop = loops[0]
        if target in loop.loop_vars or re.search(rf"\blet\s+(?:mut\s+)?{target}\b", ctx.masked[loop.start:call.start()]):
            continue
        if call.group().endswith("("):
            literal = ctx.index.first_literal_after(call.end())
            if literal is None or ctx.masked[call.end():literal.start].strip():
                continue
            captured = re.search(rf"(?<!{{){{{target}(?=[:}}])", literal.value)
            first_arg = re.match(rf"\s*,\s*{target}\s*[,)]", ctx.masked[literal.end:])
            if not (captured or first_arg and re.search(r"(?<!\{)\{(?:0)?[}:]", literal.value)):
                continue
        ctx.report("GS101", call.start(), message="L'ajout reconstruit toute la chaîne accumulée à chaque tour.")


_RUST_CONTAINS = re.compile(_RECEIVER + r"contains\s*\(")


@detector("GS102", ("rust",))
def linear_collection_membership(ctx: FileContext) -> None:
    for call in _RUST_CONTAINS.finditer(ctx.masked):
        off = call.start()
        loops = ctx.loops(off)
        if not loops:
            continue
        name = call["name"]
        binding = _binding(ctx, off, name)
        if binding is None or binding[0] >= loops[0].head_start:
            continue
        decl = binding[1]
        slice_type = re.match(rf"(?:let\s+)?{name}\s*:\s*{_RUST_REF}\s*\[", decl)
        vector_type = re.match(rf"(?:let\s+)?{name}\s*:\s*(?:{_RUST_REF})?{_VEC}\s*<", decl)
        if slice_type or vector_type and not _std_name_shadowed(ctx, "Vec"):
            ctx.report("GS102", off, conf="high", op=".contains()")


_READ_TO_STRING = re.compile(r"(?<![\w.])(?:(?:::)?std::)?fs::read_to_string\s*\(")
_READ_AS_LINES = re.compile(r"\s*\.\s*lines\s*\(\s*\)")
_READ_RESULT = re.compile(r"\s*(?:\?|\.\s*unwrap\s*\(\s*\)|\.\s*expect\s*\(\s*\"\s*\"\s*\))")


@detector("GS201", ("rust",))
def read_to_string_for_lines(ctx: FileContext) -> None:
    src = ctx.masked
    for call in _READ_TO_STRING.finditer(src):
        start = call.start()
        end = call.end() + len(ctx.call_args(call.end() - 1)) + 1
        result = _READ_RESULT.match(src, end)
        if result is None:
            continue
        if _READ_AS_LINES.match(src, result.end()):
            ctx.report("GS201", start, conf="medium", op="read_to_string + lines()")
            continue
        if not re.match(r"\s*;", src[result.end():]):
            continue
        fn = ctx.index.named_function(start)
        if fn is None:
            continue
        stmt = max(src.rfind(token, fn.start, start) for token in (";", "{", "}")) + 1
        declaration = re.fullmatch(rf"\s*let\s+({_IDENT})\s*(?::\s*{_STRING}\s*)?=\s*", src[stmt:start])
        if declaration is None:
            continue
        uses = list(re.finditer(rf"\b{declaration[1]}\b", src[result.end():fn.end]))
        if len(uses) == 1 and _READ_AS_LINES.match(src, result.end() + uses[0].end()):
            ctx.report("GS201", start, conf="medium", op="read_to_string + lines()")


_REQWEST_BUILDER = re.compile(_RECEIVER + r"(?P<verb>get|post|put|patch|delete|head)\s*\(")
_REQWEST_MODIFIER = re.compile(r"\s*\.\s*(?:body|form|json|query|header|headers|bearer_auth|basic_auth|timeout)\s*\(")
_REQWEST_CLIENT = r"(?P<client>(?:(?:::)?reqwest::(?:blocking::)?)?Client)"


def rust_http_calls(ctx: FileContext) -> list[tuple[int, int, str, str]]:
    from .common import HTTP_CALL, rx

    key = "rust_native_http"
    if key not in ctx.cache:
        calls = rx(HTTP_CALL, "rust").finditer(ctx.masked)
        ctx.cache[key] = [request for call in calls if (request := _request_parts(ctx, call)) is not None]
    return ctx.cache[key]


def _request_parts(ctx: FileContext, call: re.Match[str]) -> tuple[int, int, str, str] | None:
    """Identify reqwest builder inputs so send() is not mistaken for a fixed URL."""
    from .common import args_with_holes

    off = call.start()
    paren = ctx.masked.index("(", off, call.end())
    end = paren + len(ctx.call_args(paren)) + 2
    if not call.group().startswith("."):
        args = args_with_holes(ctx, paren)
        label = call.group().split("(")[0].strip() + "()"
        return off, end, args, label

    src = ctx.masked
    floor = max(0, off - 2000)
    stmt = max(floor, max(src.rfind(token, floor, off) for token in (";", "{", "}")) + 1)
    for builder in _REQWEST_BUILDER.finditer(src, stmt, off):
        binding = _binding(ctx, builder.start(), builder["name"])
        if binding is None:
            continue
        name = builder["name"]
        client = re.match(rf"(?:let\s+)?(?:mut\s+)?{name}\s*(?::\s*(?:{_RUST_REF})?|=\s*)"
                          + _REQWEST_CLIENT + r"\b", binding[1])
        if client is None or client["client"] == "Client" and (
            not re.search(r"\buse\s+(?:::)?reqwest::(?:blocking::)?Client\s*;", src)
            or re.search(r"\b(?:struct|type|enum)\s+Client\b", src)
        ):
            continue
        start = builder.end() - 1
        args = [args_with_holes(ctx, start)]
        cursor = builder.end() + len(ctx.call_args(start)) + 1
        while modifier := _REQWEST_MODIFIER.match(src, cursor, off):
            start = modifier.end() - 1
            args.append(args_with_holes(ctx, start))
            cursor = modifier.end() + len(ctx.call_args(start)) + 1
        if cursor <= off and not src[cursor:off].strip():
            return builder.start(), end, " ".join(args), f"reqwest::Client.{builder['verb']}()"
    return None


_SQLX_QUERY = re.compile(r"\bsqlx::query(?:_as|_scalar)?(?:\s*::\s*<[^;()]*>)?\s*\(")
_SQLX_BIND = re.compile(r"\s*\.\s*bind\s*\(")


@detector("GS505", ("rust",))
def sqlx_unbounded_result_list(ctx: FileContext) -> None:
    for call in _SQLX_QUERY.finditer(ctx.masked):
        start = call.end() - 1
        cursor = call.end() + len(ctx.call_args(start)) + 1
        literals = ctx.index.literals_in(start, cursor)
        if len(literals) != 1:
            continue
        sql = literals[0].value
        if not re.match(r"\s*select\b", sql, re.I) or not re.search(r"\border\s+by\b", sql, re.I):
            continue
        if re.search(r"\b(?:where|limit|top|offset|fetch|rownum|count|avg|sum|min|max)\b", sql, re.I):
            continue
        while bind := _SQLX_BIND.match(ctx.masked, cursor):
            cursor = bind.end() + len(ctx.call_args(bind.end() - 1)) + 1
        if re.match(r"\s*\.\s*fetch_all\s*\(", ctx.masked[cursor:]):
            ctx.report("GS505", call.start(), conf="medium")


_RUST_PRINT = re.compile(r"(?<![\w.:])(?P<std>(?:std::)?)(?P<macro>e?print(?:ln)?)!\s*[([{]")


@detector("GS304", ("rust",))
def print_each_item(ctx: FileContext) -> None:
    for call in _RUST_PRINT.finditer(ctx.masked):
        if _direct_for(ctx, call.start()) is None:
            continue
        name = call["macro"]
        if not call["std"] and re.search(rf"\bmacro_rules!\s*{name}\b|\buse\b[^;]*\b{name}\b", ctx.masked):
            continue
        stream = "stderr" if name.startswith("e") else "stdout"
        macro = "writeln!" if name.endswith("ln") else "write!"
        ctx.report("GS304", call.start(), conf="low", op=f"{name}! par élément",
                   fix=f"Si la sortie peut être différée, verrouiller {stream} une fois, utiliser BufWriter "
                       f"avec {macro}, puis appeler flush() en fin de lot.")
