"""Benchmark the extractors on 32 Hinglish visit notes: rule parser, Haiku 5.5, Sonnet 5.5, Opus 5.5, and the router.

For each engine: field accuracy, rows with every field right, invented fields, latency and cost per 1,000 visits.
Each note costs one API call per model. The router rows are worked out from those same calls (the small model's
row, plus the strong model's where app/llm.py would escalate), so they cost nothing extra.

  python scripts/bench_models.py           # rule parser only, no key needed
  ANTHROPIC_API_KEY=... python scripts/bench_models.py [-v]     # all engines, under $1 per run

The notes in hinglish_cases.json were written for this benchmark: typed, not real speech-recognition output.
"""
import asyncio
import json
import statistics
import sys
import time
from datetime import date
from pathlib import Path

import anthropic

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import llm, parser  # noqa: E402
from app.risk import clean_fields  # noqa: E402

TODAY = date(2026, 12, 7)  # the notes' relative dates ("agle hafte", "15 tareekh") resolve against this
MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
# USD per 1M input / output tokens, Anthropic list prices in November 2026, prompts under 100K tokens.
PRICE = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00), "claude-opus-5-5": (4.00, 20.00)}
SHORT = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5"}
CASES = json.loads(Path(__file__).with_name("hinglish_cases.json").read_text(encoding="utf-8"))


def score(expect: dict, got: dict | None) -> tuple[int, list[str], list[str]]:
    """(fields right, missed or wrong fields, invented fields)."""
    got = got or {}
    wrong = [k for k, v in expect.items() if not llm.same_value(got.get(k), v)]
    invented = [k for k, v in got.items() if k not in expect and not llm.same_value(v, None)]  # False == unsaid
    return len(expect) - len(wrong), wrong, invented


def cost(att: llm.Attempt) -> float:
    pin, pout = PRICE[att.model]
    return (att.input_tokens * pin + att.output_tokens * pout) / 1e6


def rules_rows() -> list[dict]:
    rows = []
    for c in CASES:
        start = time.perf_counter()
        fields, _ = clean_fields(c["visit_type"], parser.extract(c["visit_type"], c["text"], TODAY)["fields"])
        rows.append({"fields": fields, "seconds": time.perf_counter() - start, "cost": 0.0})
    return rows


async def model_rows(model: str, gate: asyncio.Semaphore) -> list[llm.Attempt]:
    async def one(c):
        async with gate:
            try:
                return await llm.ask(model, c["visit_type"], c["text"], TODAY)
            except anthropic.APIError as e:  # counts as an empty row: every field missed
                print(f"  {model} {c['id']}: {type(e).__name__}", file=sys.stderr)
                return llm.Attempt(model)
    return await asyncio.gather(*(one(c) for c in CASES))


def router_rows(small: list[llm.Attempt], strong: list[llm.Attempt], rules: list[dict]) -> tuple[list[dict], dict]:
    rows, escalated = [], {"clear": 0, "hard": 0}
    for c, a, b, r in zip(CASES, small, strong, rules):
        if not llm.doubts(a, r["fields"]):
            rows.append({"fields": a.fields, "seconds": a.seconds, "cost": cost(a)})
            continue
        escalated[c["tag"]] += 1
        best = llm.pick([a, b])
        rows.append({"fields": best.fields if best else None, "seconds": a.seconds + b.seconds,
                     "cost": cost(a) + cost(b)})
    return rows, escalated


def _secs(s: float) -> str:
    return f"{s * 1000:.0f} ms" if s < 1 else f"{s:.2f} s"


def table_row(name: str, rows: list[dict], verbose: bool) -> str:
    right = total = full = invented = 0
    for c, r in zip(CASES, rows):
        ok, wrong, extra = score(c["expect"], r["fields"])
        right, total, invented = right + ok, total + len(c["expect"]), invented + len(extra)
        full += not wrong and not extra
        if verbose and (wrong or extra):
            print(f"  {name} {c['id']}: wrong {wrong} invented {extra}   | {c['text']}")
    secs = [r["seconds"] for r in rows]
    p90 = statistics.quantiles(secs, n=10)[8]
    per_k = sum(r["cost"] for r in rows) / len(rows) * 1000
    return (f"| {name} | {100 * right / total:.1f}% | {full}/{len(rows)} | {invented} | {_secs(statistics.median(secs))}"
            f" | {_secs(p90)} | ${per_k:.2f} |")


async def main():
    verbose = "-v" in sys.argv
    rules = rules_rows()
    lines = ["| Engine | Field accuracy | Rows fully right | Invented fields | Median latency | p90 latency"
             " | Cost per 1,000 visits |", "|---|---|---|---|---|---|---|",
             table_row("Rule parser (no key)", rules, verbose)]
    notes = []
    if llm.enabled():
        gate = asyncio.Semaphore(4)
        runs = {m: await model_rows(m, gate) for m in MODELS}
        for m in MODELS:
            rows = [{"fields": a.fields, "seconds": a.seconds, "cost": cost(a)} for a in runs[m]]
            lines.append(table_row(SHORT[m], rows, verbose))
        for strong in ("claude-sonnet-5-5", "claude-opus-5-5"):
            rows, esc = router_rows(runs[llm.SMALL], runs[strong], rules)
            name = f"Router: {SHORT[llm.SMALL]}, {SHORT[strong]} when unsure"
            lines.append(table_row(name, rows, verbose))
            n_clear = sum(c["tag"] == "clear" for c in CASES)
            notes.append(f"{name}: escalated {esc['clear']}/{n_clear} clear notes"
                         f" and {esc['hard']}/{len(CASES) - n_clear} hard ones.")
    else:
        notes.append("Set ANTHROPIC_API_KEY to add the Claude models and the router.")
    n_fields = sum(len(c["expect"]) for c in CASES)
    print(f"\n{len(CASES)} Hinglish notes, {n_fields} expected fields, today = {TODAY}.\n")
    print("\n".join(lines) + "\n\n" + "\n".join(notes))


if __name__ == "__main__":
    asyncio.run(main())
