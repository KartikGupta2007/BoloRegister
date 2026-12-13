"""Optional Claude extractor with model routing. Off unless ANTHROPIC_API_KEY is set; any failure falls back to the rule parser.

Routing: the small model fills the row through a tool call. Its row is used when it agrees with the keyless rule
parser on every field the parser found, marks nothing unclear, and stays in range. Otherwise the strong model
fills the row again. scripts/bench_models.py measures accuracy, latency and cost for each choice.
"""
import asyncio
import logging
import os
import time
from dataclasses import dataclass, field
from datetime import date

import anthropic

from .risk import clean_fields
from .schemas import DANGER_SIGNS_ANC, VISIT_TYPES

log = logging.getLogger("boloregister.llm")
SMALL = "claude-haiku-5-5"
STRONG = "claude-opus-5-5"
_HAS_FALLBACK = {"claude-opus-5-5", "claude-sonnet-5-5"}  # server-side refusal fallback; Haiku has none
TOOL = "fill_register_row"
# Per uvicorn worker. Beyond this, requests wait briefly, then fall back to rules instead of queueing.
_slots = asyncio.Semaphore(int(os.getenv("LLM_MAX_CONCURRENCY", "16")))
_client: anthropic.AsyncAnthropic | None = None

SYSTEM = f"""You fill one row of an Indian community-health register from a frontline health worker's spoken note.
The note can be in any Indian language (Hindi, Bengali, Marathi, Gujarati, Punjabi, Tamil, Telugu, Kannada,
Malayalam), in English, in Hinglish (Hindi written in Latin letters), or a mix with English loanwords. It was
transcribed by speech recognition, so expect missing punctuation and some misheard words.

Always answer by calling {TOOL} once.

Rules:
- Extract only what was said. Use null for anything not said. Never guess or infer clinical values.
- Convert number words in any language to digits (अट्ठावन -> 58, saade nau -> 9.5, ek sau chalis -> 140,
  dedh saal -> 18 months, ஏழு -> 7).
- If the speaker corrects a value ("58 नहीं 56", "52 nahi 54"), use the corrected value.
- Blood pressure "120/80", "120 by 80" or "120 बटा 80" means systolic 120, diastolic 80.
- Dates: resolve relative dates against the given date and return YYYY-MM-DD.
- Keep names in the script they were spoken in. Do not translate names.
- danger_signs: include a sign only if the worker says it is present, not if they say it is absent.
- unclear: quote each part of the note that you could not place in a field or are unsure you heard right.
  Leave it empty when everything is clear."""


def enabled() -> bool:
    # Explicit opt-in: the public repo must run with no keys, so we do not pick up other credential sources.
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def _client_once() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(timeout=20.0, max_retries=1)
    return _client


def _json_schema(visit_type: str) -> dict:
    props = {}
    for f in VISIT_TYPES[visit_type]["fields"]:
        desc = f"{f['en']}" + (f" in {f['unit']}" if f.get("unit") else "")
        t = f["type"]
        if t == "multi":
            props[f["key"]] = {"type": "array", "items": {"type": "string", "enum": f["options"]}, "description": desc}
            continue
        base = {"text": {"type": "string"}, "int": {"type": "number"}, "float": {"type": "number"},
                "bool": {"type": "boolean"}, "date": {"type": "string", "description": "YYYY-MM-DD"},
                "enum": {"type": "string", "enum": f.get("options", [])}}[t]
        props[f["key"]] = {"anyOf": [base, {"type": "null"}], "description": desc}
    props["unclear"] = {"type": "array", "items": {"type": "string"},
                        "description": "Parts of the note you could not place or are unsure of, quoted as spoken"}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def tool(visit_type: str) -> dict:
    return {"name": TOOL, "description": f"Write one row of the {VISIT_TYPES[visit_type]['label_en']} register.",
            "strict": True, "input_schema": _json_schema(visit_type)}


def _field_guide(visit_type: str) -> str:
    lines = []
    for f in VISIT_TYPES[visit_type]["fields"]:
        line = f"- {f['key']}: {f['en']} ({f['hi']})"
        if f.get("unit"):
            line += f", unit {f['unit']}"
        if f["key"] == "danger_signs":
            line += "; options: " + ", ".join(f"{k} = {v['en']}" for k, v in DANGER_SIGNS_ANC.items())
        elif f.get("options"):
            line += "; options: " + ", ".join(f["options"])
        lines.append(line)
    return "\n".join(lines)


@dataclass
class Attempt:
    model: str
    fields: dict | None = None  # cleaned row; None when the model gave no usable tool call
    unclear: list = field(default_factory=list)
    problems: list = field(default_factory=list)  # values clean_fields rejected, e.g. out of range
    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0


async def ask(model: str, visit_type: str, transcript: str, today: date | None = None) -> Attempt:
    """One extraction through the tool. Raises anthropic.APIError on API failure."""
    # The tool call is the answer: we read its input and never send a tool_result back.
    extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"} if model in _HAS_FALLBACK else {}
    start = time.perf_counter()
    resp = await _client_once().beta.messages.create(
        model=model,
        max_tokens=8000,
        output_config={"effort": "low"},
        system=SYSTEM,
        tools=[tool(visit_type)],  # tool_choice stays auto: Opus 5.5 rejects forced tool use; the prompt asks for it
        messages=[{"role": "user", "content": (
            f"Today's date: {(today or date.today()).isoformat()}\n"
            f"Register: {VISIT_TYPES[visit_type]['label_en']}\nFields:\n{_field_guide(visit_type)}\n\n"
            f"Spoken note:\n{transcript}")}],
        **extra,
    )
    att = Attempt(model, input_tokens=resp.usage.input_tokens, output_tokens=resp.usage.output_tokens,
                  seconds=time.perf_counter() - start)
    call = next((b for b in resp.content if b.type == "tool_use" and b.name == TOOL), None)
    if resp.stop_reason in ("refusal", "max_tokens") or call is None:
        log.warning("%s gave no usable tool call (stop_reason=%s)", model, resp.stop_reason)
        return att
    raw = dict(call.input)
    att.unclear = raw.pop("unclear", None) or []
    att.fields, att.problems = clean_fields(visit_type, raw)
    return att


def _empty(v) -> bool:
    return v is None or v is False or v == []  # an unticked box and an unsaid field are the same on paper


def same_value(a, b) -> bool:
    if _empty(a) or _empty(b):
        return _empty(a) and _empty(b)
    if isinstance(a, list) and isinstance(b, list):
        return sorted(a) == sorted(b)
    if isinstance(a, str) and isinstance(b, str):
        return a.strip().casefold() == b.strip().casefold()
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return abs(a - b) < 0.051
    return a == b


def doubts(att: Attempt, rules: dict) -> list[str]:
    """Reasons not to trust a row; empty means use it. Names fields only, never values, so it is safe to log."""
    if att.fields is None:
        return ["no tool call"]
    out = ["unclear"] if att.unclear else []
    out += [f"out of range: {p.split(':')[0]}" for p in att.problems]
    # Two independent extractors agreeing is the confidence signal. Fields only the model found are not doubts:
    # free word order and names mid-sentence are where it beats the rules.
    out += [f"disagrees: {k}" for k, v in rules.items() if not same_value(att.fields.get(k), v)]
    return out


async def route(visit_type: str, transcript: str, rules: dict, today: date | None = None,
                escalate: bool = True) -> tuple[list[Attempt], list[str]]:
    """Small model first; strong model only when doubts() finds a reason and escalate is on. Returns (attempts, reasons)."""
    first = await ask(SMALL, visit_type, transcript, today)
    why = doubts(first, rules)
    if not why or not escalate:
        return [first], why
    return [first, await ask(STRONG, visit_type, transcript, today)], why


def pick(attempts: list[Attempt]) -> Attempt | None:
    """The strong model's row when it gave one, else the small model's."""
    return next((a for a in reversed(attempts) if a.fields is not None), None)


async def extract(visit_type: str, transcript: str, rules: dict, today: date | None = None) -> dict | None:
    """{"fields", "model"}, or None if the LLM is off, busy or failed (caller then uses the rules).

    rules: the rule parser's cleaned fields for the same note, used as the cross-check.
    """
    if not enabled():
        return None
    try:
        await asyncio.wait_for(_slots.acquire(), timeout=3)
    except TimeoutError:
        log.warning("LLM busy, falling back to rules")
        return None
    try:
        # Off by default: on the Hinglish benchmark escalation changed no answer at 12x the cost (scripts/bench_models.py)
        escalate = os.getenv("LLM_ESCALATE") == "1"
        attempts, why = await route(visit_type, transcript, rules, today, escalate)
        if why and escalate:
            log.info("escalated %s -> %s: %s", SMALL, STRONG, ", ".join(why))
        best = pick(attempts)
        return {"fields": best.fields, "model": best.model} if best else None
    except anthropic.RateLimitError:
        log.warning("LLM rate limited, falling back to rules")
    except anthropic.APIStatusError as e:
        log.warning("LLM API error %s, falling back to rules", e.status_code)
    except anthropic.APIConnectionError:
        log.warning("LLM unreachable, falling back to rules")
    finally:
        _slots.release()
    return None
