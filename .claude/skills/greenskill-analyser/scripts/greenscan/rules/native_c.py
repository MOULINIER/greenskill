"""C and C++ rules based on visible types and local loop structure."""
from __future__ import annotations

import re

from ..registry import FileContext, detector
from .common import C_FAMILY, NATIVE_SLEEP, native_declaration, native_sleep_ms


_LENGTH_BOUND = re.compile(
    r"(?P<index>[A-Za-z_]\w*)\s*<\s*(?P<call>(?:(?:std\s*)?::\s*)?"
    r"(?P<api>strlen|wcslen)\s*\(\s*(?P<string>[A-Za-z_]\w*)\s*\))"
)


@detector("GS104", C_FAMILY)
def invariant_length(ctx: FileContext) -> None:
    if "strlen" not in ctx.masked and "wcslen" not in ctx.masked:
        return
    for loop in ctx.index.iter_regions(("loop",)):
        header = re.match(r"(for|while)\s*\(", ctx.masked[loop.head_start:loop.start])
        if not header:
            continue
        start = loop.head_start + header.end()
        parts = ctx.call_args(start - 1).split(";")
        if header[1] == "for":
            if len(parts) != 3:
                continue
            start += len(parts[0]) + 1
            condition, advance = parts[1:]
        else:
            condition, advance = parts[0], ctx.index.body(loop)

        match = _LENGTH_BOUND.fullmatch(condition.strip())
        if not match:
            continue
        string, index = match["string"], match["index"]
        if not re.search(rf"(?:\+\+\s*\b{index}\b|\b{index}\s*\+\+)", advance):
            continue

        char_type = "char" if match["api"] == "strlen" else "wchar_t"
        decl = native_declaration(ctx, string, rf"\b(?:const\s+{char_type}|{char_type}\s+const)", loop.head_start)
        if decl is None or decl[0].count("*") != 1 or "&" in decl[0]:
            continue
        # A previous use could create an alias. Within the loop, accept only scalar reads.
        if re.search(rf"\b{string}\b", ctx.masked[decl.end():loop.head_start]):
            continue
        tail = ctx.masked[loop.start:loop.end + 1]
        if header[1] == "for":
            tail += parts[0] + ";" + advance
        if re.search(rf"(?:&|\+\+|--)\s*\b{string}\b", tail):
            continue
        reads = rf"(?<![&.\w])\b{string}\s*\[\s*{index}\s*\](?!\s*(?:[+*/%&|^-]?=(?!=)|\+\+|--))"
        read_only = re.sub(reads, " ", tail)
        if re.search(rf"\b{string}\b", read_only):
            continue
        offset = start + len(condition) - len(condition.lstrip()) + match.start("call")
        ctx.report("GS104", offset, conf="medium", op=match["api"] + "()", ctx_off=loop.start,
                   message=f"{match['api']} parcourt la même chaîne à chaque test de boucle",
                   fix="Calculer la longueur avant la boucle si la chaîne reste inchangée, puis mesurer en release.")


_REALLOC = re.compile(
    r"(?<![.>:\w])(?P<dest>[A-Za-z_]\w*)\s*=\s*(?:std\s*::\s*)?realloc\s*\(\s*"
    r"(?P<buffer>[A-Za-z_]\w*)\s*,\s*\(\s*(?P<count>[A-Za-z_]\w*)\s*\+\s*[1-9]\d*[uUlL]*\s*\)"
    r"\s*\*\s*sizeof\s*(?:\*\s*(?P=buffer)|\(\s*\*\s*(?P=buffer)\s*\))\s*\)\s*;"
)


@detector("GS206", ("c",))
def linear_realloc(ctx: FileContext) -> None:
    for match in _REALLOC.finditer(ctx.masked):
        loops = ctx.loops(match.start())
        if not loops:
            continue
        loop = loops[0]
        count, buffer, dest = match["count"], match["buffer"], match["dest"]
        loop_source = ctx.masked[loop.head_start:loop.end + 1]
        advance = rf"(?:\+\+\s*\b{count}\b|\b{count}\s*(?:\+\+|\+=\s*[1-9]\d*[uUlL]*\b))"
        if not re.search(advance, loop_source):
            continue
        body = ctx.index.body(loop)
        if re.search(rf"(?:--\s*\b{count}\b|\b{count}\s*(?:--|[-*/%]=|=(?!=)))", body):
            continue
        if dest != buffer and not re.search(rf"\b{buffer}\s*=\s*{dest}\s*;", ctx.masked[match.end():loop.end]):
            continue
        ctx.report("GS206", match.start(), conf="medium")


_CPP_OWNING = (
    r"std\s*::\s*(?:(?:w|u(?:8|16|32))?string\b|"
    r"(?:vector|map|unordered_map)\s*<[^;{}()]+?>)"
)
_CPP_READ = r"\s*\.\s*(?:size|empty|length)\s*\(\s*\)"


def _observes_value(body: str, name: str) -> bool:
    """Only recognize member calls with scalar results. Other uses may depend on the copy."""
    reads = rf"(?<![.>:\w]){name}\b" + _CPP_READ
    remainder, count = re.subn(reads, " ", body)
    return bool(count) and not re.search(rf"\b{name}\b", remainder)


@detector("GS117", ("cpp",))
def const_value_parameter(ctx: FileContext) -> None:
    if "std" not in ctx.masked:
        return
    for fn in ctx.index.iter_regions(("func",)):
        header = ctx.masked[fn.head_start:fn.start]
        signature = re.search(r"\b" + re.escape(fn.name) + r"\s*\(", header)
        if not signature or re.search(r"\b(?:virtual|override)\b", header):
            continue
        offset = fn.head_start + signature.end()
        params = ctx.call_args(offset - 1)
        for param in re.finditer(r"(?:^|,)\s*(const\s+" + _CPP_OWNING + r"|"
                                 + _CPP_OWNING + r"\s+const)\s+(\w+)\s*(?=,|$)", params):
            if _observes_value(ctx.index.body(fn), param[2]):
                ctx.report("GS117", offset + param.start(1), conf="high", ctx_off=fn.start)


@detector("GS118", ("cpp",))
def range_value_copy(ctx: FileContext) -> None:
    if "std" not in ctx.masked:
        return
    for loop in ctx.index.iter_regions(("loop",)):
        if not re.fullmatch(r"[A-Za-z_]\w*", loop.iterable) or loop.small:
            continue
        header = re.fullmatch(r"for\s*\(\s*(?:const\s+)?(auto|" + _CPP_OWNING + r")\s+"
                              r"([A-Za-z_]\w*)\s*:\s*" + loop.iterable + r"\s*\)", loop.head)
        if not header:
            continue
        container = native_declaration(ctx, loop.iterable, r"\bstd\s*::\s*"
                                       r"(?:vector|array|deque|list)\s*<\s*(" + _CPP_OWNING +
                                       r")(?:\s*,[^;{}()]+)?\s*>", loop.head_start)
        if not container or re.search(r"\*\s*" + loop.iterable + r"\s*$", container[0]):
            continue
        if header[1] != "auto" and re.sub(r"\s+", "", header[1]) != re.sub(r"\s+", "", container[1]):
            continue
        body = ctx.index.body(loop)
        if re.search(r"\b" + loop.iterable + r"\b", body):
            continue
        if _observes_value(body, header[2]):
            ctx.report("GS118", loop.head_start, conf="high", ctx_off=loop.start)


_ENDL = re.compile(r"<<\s*(std\s*::\s*endl)\b")


@detector("GS305", ("cpp",))
def flush_per_line(ctx: FileContext) -> None:
    for match in _ENDL.finditer(ctx.masked):
        loops = ctx.loops(match.start())
        if not loops:
            continue
        loop = loops[0]
        if re.search(r"\b(?:cin|wcin|getline|flush|unitbuf)\b", ctx.index.body(loop)):
            continue
        prefix = ctx.statement(match.start()).split("<<", 1)[0].strip()
        if not re.fullmatch(r"(?:std\s*::\s*(?:cout|clog)|[A-Za-z_]\w*)", prefix):
            # A continued insertion may span lines; find the statement start before the loop-local call.
            start = max(loop.start - 1, *(ctx.masked.rfind(c, loop.start, match.start()) for c in ";{}"))
            prefix = ctx.masked[start + 1:match.start()].split("<<", 1)[0].strip()
        if re.fullmatch(r"std\s*::\s*(?:cout|clog)", prefix) or (
                re.fullmatch(r"[A-Za-z_]\w*", prefix)
                and native_declaration(ctx, prefix, r"\bstd\s*::\s*ofstream", match.start())):
            ctx.report("GS305", match.start(1), conf="medium")


_GPU_WAIT = re.compile(r"\b(vkQueueWaitIdle|vkDeviceWaitIdle|glFinish|vkWaitForFences)\s*\(")
_FRAME_ENTRY = re.compile(r"^(?:(?:draw|render|update|tick)(?:_?[Ff]rame)?|(?:begin|end)_?[Ff]rame|frame)$")
_GPU_LIFECYCLE = re.compile(r"\b\w*(?:resize|recreate|shutdown|out_of_date|suboptimal)\w*\b", re.I)


@detector("GS705", C_FAMILY)
def synchronous_gpu_wait(ctx: FileContext) -> None:
    for match in _GPU_WAIT.finditer(ctx.masked):
        fn = ctx.index.function(match.start())
        loops = ctx.loops(match.start())
        if fn is None or fn.kind != "func" or _GPU_LIFECYCLE.search(fn.name):
            continue
        if not loops and not _FRAME_ENTRY.fullmatch(fn.name):
            continue
        if any(_GPU_LIFECYCLE.search(region.head)
               for region in ctx.index.chain(match.start()) if region.kind == "block"):
            continue
        prefix = ctx.statement(match.start()).split(match[1], 1)[0]
        if re.search(r"\bif\s*\(", prefix) and _GPU_LIFECYCLE.search(prefix):
            continue
        if match[1] == "vkWaitForFences":
            args = ctx.call_args(match.end() - 1)
            fence = re.fullmatch(r"\s*\w+\s*,\s*1\s*,\s*&\s*(\w+)\s*,\s*(?:VK_TRUE|true)\s*,\s*UINT64_MAX\s*", args)
            start = loops[0].start if loops else fn.start
            # Waiting for the previous frame before reusing its resources is normal.
            if not fence or not re.search(r"\bvkQueueSubmit(?:2|2KHR)?\s*\([^;]+,\s*" + fence[1] +
                                         r"\s*\)\s*\)?\s*;", ctx.masked[start:match.start()]):
                continue
        ctx.report("GS705", match.start(), conf="medium",
                   message=f"{match[1]} peut sérialiser le CPU et le GPU dans le rendu répété")


@detector("GS701", C_FAMILY)
def poll_atomic_flag(ctx: FileContext) -> None:
    for loop in ctx.index.iter_regions(("loop",)):
        condition = re.fullmatch(r"while\s*\(\s*!\s*(.*?)\s*\)", loop.head)
        if not condition:
            continue
        if ctx.lang == "cpp":
            flag = re.fullmatch(r"(\w+)(?:\s*\.\s*load\s*\(\s*(?:std\s*::\s*memory_order_\w+)?\s*\))?", condition[1])
            atomic = r"\bstd\s*::\s*(?:atomic_bool\b|atomic\s*<\s*bool\s*>)"
        else:
            flag = re.fullmatch(r"(\w+)", condition[1]) or re.fullmatch(
                r"atomic_load\s*\(\s*&\s*(\w+)\s*\)|"
                r"atomic_load_explicit\s*\(\s*&\s*(\w+)\s*,\s*memory_order_\w+\s*\)", condition[1])
            atomic = r"\b(?:atomic_bool\b|atomic_int\b|_Atomic\s*(?:\(\s*(?:bool|int)\s*\)|\b(?:bool|int)\b))"
        if not flag:
            continue
        name = next(group for group in flag.groups() if group)
        decl = native_declaration(ctx, name, atomic, loop.head_start)
        if not decl or "*" in decl[0]:
            continue
        body = ctx.index.body(loop).strip().removeprefix("{").removesuffix("}").strip()
        if re.fullmatch(r"(?:continue\s*)?;?", body):
            ctx.report("GS701", loop.head_start, conf="high", op="lecture active d'un drapeau atomique",
                       ctx_off=loop.start)
            continue
        sleep = NATIVE_SLEEP.match(body)
        if sleep and re.fullmatch(r"[);\s]+", body[sleep.end():]) and native_sleep_ms(sleep) <= 1:
            ctx.report("GS701", loop.head_start, conf="medium", op="sondage d'un drapeau atomique à 1 ms ou moins",
                       ctx_off=loop.start)
