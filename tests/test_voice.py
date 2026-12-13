"""Server speech, voice patches, the per-worker dictionary and demo login. Speech engines are faked: no keys, no network."""
import os
import tempfile

import httpx
import pytest

os.environ.setdefault("DB_PATH", os.path.join(tempfile.mkdtemp(), "test.db"))
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

from app import db, main, speech  # noqa: E402
from app.main import app  # noqa: E402

AUDIO = ("visit.webm", b"\x1aE\xdf\xa3" + b"\0" * 2000, "audio/webm;codecs=opus")


@pytest.fixture
def c():
    with TestClient(app) as client:
        r = client.post("/api/demo-login", json={"role": "asha"})
        assert r.status_code == 200
        client.headers["Authorization"] = f"Bearer {r.json()['token']}"
        yield client


def test_demo_login_seeds_visits_once(c):
    visits = c.get("/api/visits").json()
    seeded = [v for v in visits if v["fields"].get("name") in ("रीना", "पूजा", "कमला") and not v["transcript"]]
    assert len(seeded) == 3 and {v["visit_type"] for v in visits} == {"anc"}  # tests share a DB: others may add visits
    assert any(f["code"] == "high_bp" for v in visits for f in v["flags"])


def test_stt_falls_back_to_elevenlabs_and_biases_to_known_names(c, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "y")
    seen = {}

    async def sarvam(audio, mime, lang, keyterms):
        seen["keyterms"] = keyterms
        raise httpx.ReadTimeout("slow")

    async def eleven(audio, mime, lang):
        return {"text": "Sunita saat mahina BP 150 by 100", "language": "hi-IN", "engine": "elevenlabs"}

    monkeypatch.setattr(speech, "_sarvam_stt", sarvam)
    monkeypatch.setattr(speech, "_elevenlabs_stt", eleven)
    r = c.post("/api/stt", files={"audio": AUDIO}, data={"lang": "auto"}).json()
    assert r["engine"] == "elevenlabs" and r["text"].startswith("Sunita")
    assert "IFA" in seen["keyterms"] and "रीना" in seen["keyterms"]  # her seeded visit's name


def test_stt_reports_when_every_engine_fails(c, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)

    async def sarvam(*a):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(speech, "_sarvam_stt", sarvam)
    assert c.post("/api/stt", files={"audio": AUDIO}).status_code == 502


def test_stt_rejects_empty_audio_and_is_off_without_keys(c, monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    assert c.post("/api/stt", files={"audio": AUDIO}).status_code == 503
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    assert c.post("/api/stt", files={"audio": ("a.webm", b"x" * 10, "audio/webm")}).status_code == 422


def test_tts_returns_mp3_and_caches(c, monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "x")
    calls = []

    class Fake:
        async def post(self, url, **kw):
            calls.append(kw["json"])
            return httpx.Response(200, json={"audios": ["SUQz"]}, request=httpx.Request("POST", url))

    monkeypatch.setattr(speech, "_http", lambda: Fake())
    speech._tts_cache.clear()
    for _ in range(2):
        r = c.post("/api/tts", json={"text": "सुनीता। Hb बताइए।", "lang": "hi-IN"})
        assert r.status_code == 200 and r.headers["content-type"] == "audio/mpeg" and r.content == b"ID3"
    assert len(calls) == 1 and calls[0]["language_code"] == "hi-IN"


def test_bare_number_answers_the_question_the_app_asked(c):
    r = c.post("/api/extract", json={"visit_type": "anc", "transcript": "साढ़े छह", "fast": True, "expect": "hb_g_dl"}).json()
    assert r["fields"] == {"hb_g_dl": 6.5}
    assert "severe_anaemia" in {f["code"] for f in r["flags"]}
    # a full sentence is parsed normally, and expect never overrides what was said
    r = c.post("/api/extract", json={"visit_type": "anc", "transcript": "Hb 9", "fast": True, "expect": "weight_kg"}).json()
    assert r["fields"] == {"hb_g_dl": 9.0}


def test_dictionary_learns_a_corrected_name_and_applies_it_next_time(c):
    first = c.post("/api/extract", json={"visit_type": "anc", "transcript": "Sunitha 7 mahine", "fast": True}).json()
    assert first["fields"]["name"] == "Sunitha" and first["learned"] == []
    visit = {"id": "11111111-aaaa", "visit_type": "anc", "transcript": "Sunitha 7 mahine", "engine": "rules",
             "fields": {**first["fields"], "name": "Sunita"}, "heard": first["fields"], "recorded_at": "2026-12-12T10:00:00"}
    assert c.post("/api/visits", json=visit).status_code == 200
    assert c.post("/api/visits", json=visit).status_code == 200  # a sync retry: stored once, learned once
    with db.connect() as con:
        assert con.execute("SELECT count FROM corrections WHERE heard = 'sunitha'").fetchone()[0] == 1
    assert {"field": "name", "heard": "sunitha", "fixed": "Sunita"} in c.get("/api/dictionary").json()  # the phone's copy
    again = c.post("/api/extract", json={"visit_type": "anc", "transcript": "sunitha 8 mahine", "fast": True}).json()
    assert again["fields"]["name"] == "Sunita"
    assert again["learned"] == [{"field": "name", "heard": "Sunitha", "fixed": "Sunita"}]
    other = c.post("/api/extract", json={"visit_type": "anc", "transcript": "Sunaina 8 mahine", "fast": True}).json()
    assert other["fields"]["name"] == "Sunaina"  # exact matches only


def test_health_reports_speech(monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with TestClient(app) as client:
        h = client.get("/api/health").json()
    assert h["stt"] is False and h["tts"] is False and main.STT_PER_MINUTE == 20


def test_offline_copies_are_served(c):
    rules = c.get("/rules.json")
    assert rules.status_code == 200 and "anc" in rules.json()["visit_types"]
    assert c.get("/api/dictionary").status_code == 200
