"""Optional Claude extractor. Off unless ANTHROPIC_API_KEY is set; any failure falls back to the rule parser."""
import asyncio
import json
import logging
import os
from datetime import date

import anthropic

from .schemas import DANGER_SIGNS_ANC, VISIT_TYPES

log = logging.getLogger("boloregister.llm")
MODEL = "claude-opus-5-5"
# Per uvicorn worker. Beyond this, requests wait briefly, then fall back to rules instead of queueing.
_slots = asyncio.Semaphore(int(os.getenv("LLM_MAX_CONCURRENCY", "16")))
_client: anthropic.AsyncAnthropic | None = None

SYSTEM = """You fill one row of an Indian community-health register from a frontline health worker's spoken note.
The note can be in any Indian language (Hindi, Bengali, Marathi, Gujarati, Punjabi, Tamil, Telugu, Kannada,
Malayalam), in English, or a mix with English loanwords. It was transcribed by speech recognition, so expect
missing punctuation and some misheard words.

Rules:
- Extract only what was said. Use null for anything not said. Never guess or infer clinical values.
- Convert number words in any language to digits (अट्ठावन -> 58, साढ़े नौ -> 9.5, डेढ़ साल -> 18 months, ஏழு -> 7).
- If the speaker corrects a value ("58 नहीं 56"), use the corrected value.
- Blood pressure "120/80", "120 by 80" or "120 बटा 80" means systolic 120, diastolic 80.
- Dates: resolve relative dates against the given date and return YYYY-MM-DD.
- Keep names in the script they were spoken in. Do not translate names.
- danger_signs: include a sign only if the worker says it is present, not if they say it is absent."""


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
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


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


async def extract(visit_type: str, transcript: str, today: date | None = None) -> dict | None:
    """Returns raw field dict, or None if the LLM is off, busy, or failed (caller then uses rules)."""
    if not enabled():
        return None
    try:
        await asyncio.wait_for(_slots.acquire(), timeout=3)
    except TimeoutError:
        log.warning("LLM busy, falling back to rules")
        return None
    try:
        spec = VISIT_TYPES[visit_type]
        resp = await _client_once().beta.messages.create(
            model=MODEL,
            max_tokens=8000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": _json_schema(visit_type)}},
            system=SYSTEM,
            messages=[{"role": "user", "content": (
                f"Today's date: {(today or date.today()).isoformat()}\n"
                f"Register: {spec['label_en']}\nFields:\n{_field_guide(visit_type)}\n\n"
                f"Spoken note:\n{transcript}")}],
        )
        if resp.stop_reason in ("refusal", "max_tokens"):
            log.warning("LLM stop_reason=%s, falling back to rules", resp.stop_reason)
            return None
        text = next(b.text for b in resp.content if b.type == "text")
        return {k: v for k, v in json.loads(text).items() if v not in (None, [])}
    except anthropic.RateLimitError:
        log.warning("LLM rate limited, falling back to rules")
    except anthropic.APIStatusError as e:
        log.warning("LLM API error %s, falling back to rules", e.status_code)
    except anthropic.APIConnectionError:
        log.warning("LLM unreachable, falling back to rules")
    except (StopIteration, json.JSONDecodeError):
        log.warning("LLM returned no parsable JSON, falling back to rules")
    finally:
        _slots.release()
    return None
