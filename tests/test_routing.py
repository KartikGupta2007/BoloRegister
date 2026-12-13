"""Model routing in app/llm.py, with a fake Anthropic client: no key, no network."""
import asyncio
import json
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

os.environ.setdefault("DB_PATH", os.path.join(tempfile.mkdtemp(), "test.db"))

from fastapi.testclient import TestClient  # noqa: E402

from app import llm  # noqa: E402
from app.main import app  # noqa: E402
from app.risk import clean_fields  # noqa: E402
from app.schemas import VISIT_TYPES  # noqa: E402

ROW = {"name": "Sunita", "months_pregnant": 7, "weight_kg": 58, "unclear": []}


def fake_client(answers: dict) -> tuple[SimpleNamespace, list]:
    """answers: model -> tool input, None for a reply with no tool call, or an exception to raise."""
    calls = []

    async def create(**kw):
        calls.append(kw["model"])
        answer = answers[kw["model"]]
        if isinstance(answer, Exception):
            raise answer
        block = (SimpleNamespace(type="tool_use", name=llm.TOOL, input=answer) if answer is not None
                 else SimpleNamespace(type="text", text="Sunita is 7 months pregnant."))
        return SimpleNamespace(content=[block], stop_reason="tool_use" if answer is not None else "end_turn",
                               usage=SimpleNamespace(input_tokens=1500, output_tokens=200))

    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create))), calls


@pytest.fixture
def client(monkeypatch):
    def install(answers):
        fake, calls = fake_client(answers)
        monkeypatch.setattr(llm, "_client_once", lambda: fake)
        return calls
    return install


@pytest.mark.parametrize("visit_type", list(VISIT_TYPES))
def test_tool_schema_is_strict(visit_type):
    t = llm.tool(visit_type)
    schema = t["input_schema"]
    assert t["strict"] and schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"])
    assert "unclear" in schema["properties"]


def test_clear_note_stays_on_small_model(client):
    calls = client({llm.SMALL: ROW})
    attempts, why = asyncio.run(llm.route("anc", "Sunita 7 mahine wajan 58", {"name": "sunita", "weight_kg": 58.0}))
    assert calls == [llm.SMALL] and why == []
    assert llm.pick(attempts).fields == {"name": "Sunita", "months_pregnant": 7, "weight_kg": 58.0}


@pytest.mark.parametrize("small, reason", [
    ({**ROW, "weight_kg": 52}, "disagrees: weight_kg"),     # rules heard 58
    ({**ROW, "unclear": ["chehre pe kuch"]}, "unclear"),
    ({**ROW, "weight_kg": 580}, "out of range: weight_kg"),
    (None, "no tool call"),
])
def test_low_confidence_escalates_to_strong_model(client, small, reason):
    calls = client({llm.SMALL: small, llm.STRONG: ROW})
    attempts, why = asyncio.run(llm.route("anc", "Sunita 7 mahine wajan 58", {"weight_kg": 58.0}))
    assert calls == [llm.SMALL, llm.STRONG] and reason in why
    assert llm.pick(attempts).model == llm.STRONG


def test_fields_only_the_model_found_are_not_doubts():
    att = llm.Attempt(llm.SMALL, fields={"name": "Meena", "bp_systolic": 140})
    assert llm.doubts(att, {"name": "Meena"}) == []


def test_extract_endpoint_reports_the_model(client, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("LLM_ESCALATE", "1")
    client({llm.SMALL: {**ROW, "weight_kg": 52}, llm.STRONG: ROW})
    with TestClient(app) as c:
        token = c.post("/api/login", json={"worker_id": "asha001", "pin": "1234"}).json()["token"]
        ex = c.post("/api/extract", headers={"Authorization": f"Bearer {token}"},
                    json={"visit_type": "anc", "transcript": "Sunita 7 mahine wajan 58 kilo"}).json()
    assert (ex["engine"], ex["model"], ex["fields"]["weight_kg"]) == ("llm", llm.STRONG, 58.0)


def test_escalation_is_off_by_default(client, monkeypatch):
    monkeypatch.delenv("LLM_ESCALATE", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    calls = client({llm.SMALL: {**ROW, "weight_kg": 52}, llm.STRONG: ROW})
    got = asyncio.run(llm.extract("anc", "Sunita 7 mahine wajan 58", {"weight_kg": 58.0}))
    assert calls == [llm.SMALL] and got["model"] == llm.SMALL


def test_api_failure_falls_back_to_rules(client, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    client({llm.SMALL: anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com"))})
    got = asyncio.run(llm.extract("anc", "Sunita 7 mahine", {"name": "Sunita"}))
    assert got is None


def test_hinglish_benchmark_labels_are_valid_register_values():
    cases = json.loads((Path(__file__).parents[1] / "scripts" / "hinglish_cases.json").read_text(encoding="utf-8"))
    assert len({c["id"] for c in cases}) == len(cases) == 32
    for c in cases:
        clean, problems = clean_fields(c["visit_type"], c["expect"])
        assert problems == [] and set(clean) == set(c["expect"]), c["id"]
