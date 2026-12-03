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
        type_decl = rf"\b(?:struct|enum|type|trait|union)\s+{name}\b"
        shadowed = bool(re.search(type_decl, ctx.masked))
        for imp in re.finditer(r"\buse\s+([^;]+);", ctx.masked):
            path = imp[1].strip()
            if re.search(rf"(?:\bas\s+|::|[{{,])\s*{name}\s*(?:[,}}]|$)", path) and not re.fullmatch(
                rf"(?:::)?(?:std|alloc)::(?:string|vec|sync)::(?:{name}|\{{[^}}]*\b{name}\b[^}}]*\}})", path
            ):
                shadowed = True
        ctx.cache[key] = shadowed
    return ctx.cache[key]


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
        decl = binding[1]
        prefix = rf"(?:let\s+)?{re.escape(name)}\s*"
        if view == "as_str":
            string = re.match(prefix + rf"(?::\s*&?\s*{_STRING}\b|=\s*{_STRING_CTOR})", decl)
            str_slice = copy in ("to_owned", "to_string") and re.match(prefix + r":\s*&\s*str\b", decl)
            if copy == "to_vec" or not (str_slice or string and not _std_name_shadowed(ctx, "String")):
                continue
            borrow = name if str_slice else f"{name}.as_str()"
        else:
            # Clone on an arbitrary element type can have observable side effects.
            vec = re.match(prefix + rf":\s*&?\s*{_VEC}\s*<\s*{_PRIMITIVE}\s*>", decl)
            slice_type = copy == "to_vec" and re.match(prefix + rf":\s*&\s*\[\s*{_PRIMITIVE}\s*\]", decl)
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
        if not re.match(rf"(?:let\s+)?(?:mut\s+)?{name}\s*(?::\s*(?:&\s*mut\s+)?{_STRING}\b|"
                        rf"=\s*{_STRING_CTOR})", binding[1]):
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


_ARC_VIEW = re.compile(rf"(?<![\w.])(?P<path>(?:(?:::)?std::sync::)?Arc)::clone\s*\(\s*&\s*"
                       rf"(?P<name>{_IDENT})\s*\)\s*\.\s*as_ref\s*\(\s*\)")


@detector("GS122", ("rust",))
def arc_clone_for_borrow(ctx: FileContext) -> None:
    for call in _ARC_VIEW.finditer(ctx.masked):
        if _direct_for(ctx, call.start()) is None:
            continue
        if ctx.masked[max(0, call.start() - 2):call.start()] == "::":
            continue
        if call["path"] == "Arc" and (
            not re.search(r"\buse\s+(?:::)?std::sync::Arc\s*;", ctx.masked) or _std_name_shadowed(ctx, "Arc")
        ):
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
        mutex = re.match(rf"(?:mut\s+)?{name}\s*:\s*&\s*mut\s+(?P<param>{_MUTEX})\s*<|"
                         rf"let\s+mut\s+{name}\s*=\s*(?P<local>{_MUTEX})::new\s*\(", decl)
        if mutex is None:
            continue
        if (mutex["param"] or mutex["local"]) == "Mutex" and (
            not re.search(r"\buse\s+(?:::)?std::sync::Mutex\s*;", ctx.masked) or _std_name_shadowed(ctx, "Mutex")
        ):
            continue
        if mutex["local"]:
            args = ctx.call_args(binding[0] + mutex.end() - 1)
            if decl[mutex.end() + len(args):].strip() != ")":
                continue
        ctx.report("GS123", call.start("name"), conf="high",
                   message="Le mutex est accessible exclusivement mais lock() prend le verrou à chaque tour.",
                   fix="Utiliser get_mut().unwrap() pour emprunter la valeur sans verrouillage.")
