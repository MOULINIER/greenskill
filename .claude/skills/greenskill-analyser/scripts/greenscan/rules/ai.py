"""AI rules: GS901 (LLM calls multiplied / unbounded generation), GS902 (stable AI results recomputed)."""
from __future__ import annotations

import re

from ..registry import FileContext, detector
from .common import LLM_HINT, args_with_holes, depends_on, local_calls, loop_names, summaries

_LLM_LANGS = ("python", "javascript", "typescript")
_DIRECT = re.compile(r"\b(?:chat\.completions|messages|responses|completions|embeddings)\.create\s*\(|"
                     r"\bgenerate_content\s*\(|\bollama\.(?:chat|generate|embeddings?)\s*\(|\blitellm\.completion\s*\(|"
                     r"\bChatCompletion\.create\s*\(|\bcreateChatCompletion\s*\(|\bembed_(?:query|documents)\s*\(|"
                     r"\.invoke\s*\(\s*(?=[\w\"'`\[{])")


def _llm_calls(ctx: FileContext) -> list[tuple[int, int, str]]:
    """``(offset, open_paren, label)`` of LLM call sites (direct SDK calls and local LLM helpers)."""
    out = []
    has_hint = bool(LLM_HINT.search(ctx.text)) or bool(re.search(r"\b(?:openai|anthropic|langchain|ollama|"
                                                                  r"google\.generativeai|mistralai)\b", ctx.text))
    if has_hint:
        for m in _DIRECT.finditer(ctx.masked):
            if ".invoke" in m.group(0) and not re.search(r"(?i)llm|chain|model|chat", ctx.masked[max(0, m.start() - 30):
                                                                                                   m.start()]):
                continue
            out.append((m.start(), ctx.masked.find("(", m.start()), m.group(0).split("(")[0].strip(". ") + "()"))
    for m, name in local_calls(ctx, "llm"):
        fn = ctx.index.named_function(m.start())
        if fn is not None and fn.name == name:
            continue
        out.append((m.start(), m.end() - 1, f"{name}()"))
    return out


@detector(("GS901", "GS902"), _LLM_LANGS)
def gs901(ctx: FileContext) -> None:
    summaries(ctx)
    calls = _llm_calls(ctx)
    if not calls:
        return
    seen: set[int] = set()
    for off, paren, label in calls:
        line = ctx.line_of(off)
        if line in seen:
            continue
        loops = ctx.loops(off)
        if loops:
            lp = loops[0]
            iter_names = " ".join(lp.loop_vars) + " " + lp.iterable
            if re.search(r"(?i)chunk|batch|page", iter_names) or lp.infinite:
                continue
            args = args_with_holes(ctx, paren) if paren >= 0 else ""
            if depends_on(args, loop_names(ctx, loops, off)):
                seen.add(line)
                ctx.report("GS901", off, conf="high", op=f"{label} par élément dans une boucle (regrouper en un lot)")
                continue
        if paren >= 0 and re.search(r"\bcreate\s*\($|generate_content", ctx.masked[off:paren + 1]):
            args = ctx.call_args(paren, masked=False)
            if "embeddings" not in label and not re.search(r"max_tokens|max_output_tokens|maxTokens|max_completion_tokens|"
                                                           r"maxOutputTokens|num_predict", args) and "**" not in args:
                seen.add(line)
                ctx.report("GS901", off, conf="medium", op=f"{label} sans max_tokens (génération non bornée)")
                continue
        # GS902 — deterministic call without cache
        if re.search(r"(?i)lru_cache|@cache\b|\bcache\b|memo|redis|Map\(\)", ctx.text):
            continue
        if paren >= 0:
            args = ctx.call_args(paren, masked=False)
            if "embedding" in label.lower() or re.search(r"temperature\s*[:=]\s*0(?:\.0)?\b", args):
                seen.add(line)
                ctx.report("GS902", off, conf="medium", detection="heuristic",
                           op=label + (" (embeddings)" if "embedding" in label.lower() else " (temperature 0)"))
