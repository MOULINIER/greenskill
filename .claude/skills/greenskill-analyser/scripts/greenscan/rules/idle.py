"""Idle-time rules: GS701 (busy waiting), GS703 (thread per task), GS704 (continuous sensors).
GS702 (aggressive timers / polling) lives in ``network.polling``."""
from __future__ import annotations

import ast
import re

from ..pyctx import dotted
from ..registry import FileContext, detector
from .common import BRACE, JS

# side-effect-free calls that may appear in a spin condition
_PURE_CALL = re.compile(r"(?i)^(?:now|time|monotonic|perf_counter\w*|currentTimeMillis|nanoTime|is_set|isSet|isDone|"
                        r"is_done|done|ready|is_alive|isAlive|IsAlive|get|load|Load|Elapsed\w*|elapsed\w*|"
                        r"isCancelled|is_cancelled|IsCompleted|isEmpty|is_empty|empty|size|len|count|Count|"
                        r"TickCount\w*|getCount|getTime|valueOf|peek)$")


# ---------------------------------------------------------------------------------------------------------
# GS701 - busy waiting
# ---------------------------------------------------------------------------------------------------------
@detector("GS701", ("python",))
def gs701_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    for node in ast.walk(tree):
        if not isinstance(node, ast.While):
            continue
        body = [s for s in node.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
        test_calls = [c for c in ast.walk(node.test) if isinstance(c, ast.Call)]
        pure = all(_PURE_CALL.match((dotted(c.func) or "").split(".")[-1]) for c in test_calls) and \
            not any(isinstance(n, ast.NamedExpr) for n in ast.walk(node.test))
        if isinstance(node.test, ast.Constant):
            pure = False  # while True: … handled by polling rules
        if pure and all(isinstance(s, (ast.Pass, ast.Continue)) for s in body):
            ctx.report("GS701", idx.off(node), conf="high",  # type: ignore[attr-defined]
                       op="boucle vide qui teste une condition")
            continue
        if pure and len(body) == 1 and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Call):
            call = body[0].value
            name = dotted(call.func) or ""
            if name.split(".")[-1] == "sleep" and call.args and isinstance(call.args[0], ast.Constant) and \
                    isinstance(call.args[0].value, (int, float)) and call.args[0].value < 0.05:
                ctx.report("GS701", idx.off(node), conf="medium",  # type: ignore[attr-defined]
                           op=f"attente par sleep({call.args[0].value}) en boucle")
            elif name.split(".")[-1] in ("yield_", "sched_yield", "yield"):
                ctx.report("GS701", idx.off(node), conf="high", op="boucle de yield")  # type: ignore[attr-defined]


_SPIN_BRACE = re.compile(r"\bwhile\s*\(")
_THREAD_SPIN = re.compile(r"\s*Thread\.(?:onSpinWait|SpinWait|Yield)\s*\([^)]*\)\s*;")


@detector("GS701", BRACE)
def gs701_brace(ctx: FileContext) -> None:
    src = ctx.masked
    lang = ctx.lang
    for m in _SPIN_BRACE.finditer(src):
        paren = m.end() - 1
        cond = ctx.call_args(paren)
        after_i = paren + len(cond) + 2
        after = src[after_i:after_i + 200]
        em = re.match(r"\s*(?:;|\{\s*\}|\{\s*(?:continue\s*;|Thread\.(?:onSpinWait|SpinWait|Yield)\s*\([^)]*\)\s*;|"
                      r"std::hint::spin_loop\s*\(\s*\)\s*;|runtime\.Gosched\s*\(\s*\)\s*;?)\s*\})", after)
        if not em and lang in ("java", "csharp"):
            em = _THREAD_SPIN.match(after)
        if not em:
            sm = re.match(r"\s*\{\s*(?:Thread\.sleep|Thread\.Sleep|usleep|time\.Sleep|std::thread::sleep)\s*\(\s*(\d+)"
                          r"\s*\)\s*;?\s*\}", after)
            if sm and int(sm.group(1)) <= (1000 if "usleep" in sm.group(0) else 10) and _pure_cond(cond):
                ctx.report("GS701", m.start(), conf="medium", op=f"attente par sleep({sm.group(1)}) en boucle")
            continue
        # do { … } while (cond);  is not a spin
        before = src[max(0, m.start() - 3):m.start()]
        if before.rstrip().endswith("}") and em.group(0).strip() == ";":
            continue
        if not _pure_cond(cond) or not cond.strip():
            continue
        if lang in JS and not re.search(r"Date\.now|performance\.now|getTime|\.done|ready|flag|Atomics", cond):
            continue
        ctx.report("GS701", m.start(), conf="high", op="boucle vide qui teste une condition")
    if lang == "go":
        for m in re.finditer(r"\bfor\s+([^{};]+?)\s*\{\s*(?:runtime\.Gosched\(\)\s*)?\}", src):
            cond = m.group(1)
            if ":=" in cond or " range " in f" {cond} ":
                continue
            if _pure_cond(cond):
                ctx.report("GS701", m.start(), conf="high", op="boucle for vide qui teste une condition")
    elif lang == "rust":
        for loop in ctx.index.iter_regions(("loop",)):
            if loop.head.startswith("while ") and re.fullmatch(
                r"\s*\{?\s*(?:std|core)::hint::spin_loop\s*\(\s*\)\s*;?\s*\}?",
                ctx.index.body(loop)
            ) and _pure_cond(loop.head[6:]):
                ctx.report("GS701", loop.head_start, conf="high", op="spin_loop()")


def _pure_cond(cond: str) -> bool:
    if re.search(r"(?<![=!<>])=(?!=)|\+\+|--|\.(?:next|read\w*|poll|take|pop|shift|recv|Read\w*|Next|TryDequeue|"
                 r"TryTake|MoveNext|compareAndSet|CompareExchange|tryLock|TryEnter)\s*\(", cond):
        return False
    for c in re.finditer(r"([\w$]+)\s*\(", cond):
        if not _PURE_CALL.match(c.group(1)):
            return False
    return True


# ---------------------------------------------------------------------------------------------------------
# GS703 - one thread per task
# ---------------------------------------------------------------------------------------------------------
_WORKERS = re.compile(r"(?i)worker|thread|pool|cpu|core|concurren|parallel|n_jobs|jobs")


@detector("GS703", ("python",))
def gs703_python(ctx: FileContext) -> None:
    tree = ctx.tree
    if tree is None:
        return
    idx = ctx.index
    for loop in ast.walk(tree):
        if not isinstance(loop, (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)):
            continue
        if isinstance(loop, ast.For):
            it = ast.unparse(loop.iter) if hasattr(ast, "unparse") else ""
            if re.match(r"range\(\s*(?:\d|[\w.]*(?:worker|thread|pool|cpu|core|concurren|parallel|jobs))", it, re.I):
                continue  # fixed-size worker pool
        elif isinstance(loop, (ast.ListComp, ast.GeneratorExp)):
            it = ast.unparse(loop.generators[0].iter) if hasattr(ast, "unparse") else ""
            if re.match(r"range\(\s*(?:\d|[\w.]*(?:worker|thread|pool|cpu|core|concurren|parallel|jobs))", it, re.I):
                continue
        for node in ast.walk(loop):
            if isinstance(node, ast.Call) and (dotted(node.func) or "") in ("threading.Thread", "Thread",
                                                                            "multiprocessing.Process", "Process"):
                ctx.report("GS703", idx.off(node), conf="high",  # type: ignore[attr-defined]
                           op=f"{dotted(node.func)}() par élément")
                break


@detector("GS703", ("java", "csharp"))
def gs703_brace(ctx: FileContext) -> None:
    src = ctx.masked
    for m in re.finditer(r"\bnew\s+Thread\s*\(", src):
        loops = ctx.loops(m.start())
        if loops:
            lp = loops[0]
            if re.search(r"(?i)\b(?:i|t|w)\s*<\s*[\w.]*(?:worker|thread|pool|cpu|core|processorCount|"
                         r"availableProcessors|parallel)|<\s*\d\s*;", lp.head):
                continue
            ctx.report("GS703", m.start(), conf="high", op="new Thread() par élément")
        elif ctx.in_handler(m.start()):
            ctx.report("GS703", m.start(), conf="medium", op="new Thread() par requête")


# ---------------------------------------------------------------------------------------------------------
# GS704 - sensors kept on / high accuracy
# ---------------------------------------------------------------------------------------------------------
@detector("GS704", JS)
def gs704(ctx: FileContext) -> None:
    src = ctx.masked
    if not re.search(r"geolocation|devicemotion|deviceorientation|Accelerometer|Gyroscope|Magnetometer|"
                     r"enableHighAccuracy", src):
        return
    for m in re.finditer(r"\bgeolocation\s*\.\s*watchPosition\s*\(", src):
        conf = "medium" if "clearWatch" in src else "high"
        ctx.report("GS704", m.start(), conf=conf, op="watchPosition (GPS suivi en continu)")
    for m in re.finditer(r"\benableHighAccuracy\s*:\s*true\b", src):
        ctx.report("GS704", m.start(), conf="high", op="enableHighAccuracy: true (GPS au lieu du réseau)")
    for m in re.finditer(r"\baddEventListener\s*\(\s*[\"'](devicemotion|deviceorientation)[\"']", ctx.text):
        if "removeEventListener" not in src:
            ctx.report("GS704", m.start(), conf="medium", op=f"écoute {m.group(1)} jamais retirée")
    for m in re.finditer(r"\bnew\s+(Accelerometer|Gyroscope|Magnetometer|LinearAccelerationSensor|"
                         r"AbsoluteOrientationSensor)\s*\(\s*\{[^}]*frequency\s*:\s*(\d+)", src):
        if int(m.group(2)) >= 30:
            ctx.report("GS704", m.start(), conf="medium", op=f"{m.group(1)} à {m.group(2)} Hz")
