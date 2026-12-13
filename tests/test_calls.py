"""Phone callback: the voice agent's tools. Bolna is faked: no key, no network, no call is placed."""
import json
import os
import tempfile

import httpx
import pytest

os.environ.setdefault("DB_PATH", os.path.join(tempfile.mkdtemp(), "test.db"))

from fastapi.testclient import TestClient  # noqa: E402

from app import calls, db  # noqa: E402
from app.main import app  # noqa: E402

SECRET = {"X-Api-Secret": "s3cret"}


@pytest.fixture
def c(monkeypatch):
    monkeypatch.setenv("BOLNA_API_KEY", "bn-test")
    monkeypatch.setenv("BOLNA_AGENT_ID", "agent-1")
    monkeypatch.setenv("BOLNA_TOOL_SECRET", "s3cret")
    calls.CALLS.clear()
    calls._last.clear()
    calls._rung.clear()
    sent = []

    async def fake_bolna(path, body):
        sent.append(body)
        return httpx.Response(200, json={"status": "queued", "execution_id": "ex-1"})

    monkeypatch.setattr(calls, "_bolna", fake_bolna)
    with TestClient(app) as client:
        r = client.post("/api/demo-login", json={"role": "asha"})
        client.headers["Authorization"] = f"Bearer {r.json()['token']}"
        client.sent = sent
        yield client


def start(c, phone="98765 43210"):
    r = c.post("/api/call", json={"phone": phone})
    assert r.status_code == 200, r.text
    return c.sent[-1]["user_data"]["call_id"]


def tool(c, path, **body):
    r = c.post(f"/api/call/{path}", json=body, headers=SECRET)
    assert r.status_code == 200, r.text
    return r.json()


def test_call_me_rings_the_number_once_a_minute(c):
    call_id = start(c)
    assert c.sent[0]["recipient_phone_number"] == "+919876543210" and len(call_id) == 6
    assert c.post("/api/call", json={"phone": "9876543210"}).status_code == 429
    assert c.post("/api/call", json={"phone": "12345"}).status_code == 422


def test_call_is_off_without_keys(c, monkeypatch):
    monkeypatch.delenv("BOLNA_AGENT_ID")
    assert c.post("/api/call", json={"phone": "9876543210"}).status_code == 503
    assert c.get("/api/health").json()["call"] is False


def test_tools_need_the_secret(c):
    call_id = start(c)
    assert c.post("/api/call/listen", json={"call_id": call_id, "said": "x"}).status_code == 401
    assert c.post("/api/call/listen", json={"call_id": call_id, "said": "x"}, headers={"X-Api-Secret": "no"}).status_code == 401


def test_a_whole_visit_by_voice_with_a_correction(c):
    call_id = start(c)
    r = tool(c, "listen", call_id=call_id, said="नहीं, एंथी का नहीं")  # "नई एंट्री" as the phone heard it
    assert r["say"].startswith("ठीक है, नई एंट्री।") and r["fields"] == {}
    r = tool(c, "listen", call_id=call_id, said="Reena saat mahine ki hai, BP 150 by 100")
    assert r["say"].startswith("ठीक है, ") and "बीपी 150 बटा 100" in r["say"] and "लिख लिया" in r["say"]
    assert r["say"].endswith("अब हीमोग्लोबिन बताइए।") and not r["complete"]
    r = tool(c, "listen", call_id=call_id, said="saade chhe")  # a bare number answers the question asked
    assert r["fields"]["hb_g_dl"] == 6.5 and r["say"] == "ठीक है, हीमोग्लोबिन साढ़े 6, लिख लिया। अब वजन बताइए।"
    r = tool(c, "listen", call_id=call_id, said="pata nahi")  # no scale today: move on, don't loop
    assert r["complete"] and "बीपी 150 बटा 100" in r["say"] and "हीमोग्लोबिन साढ़े 6" in r["say"]
    assert r["say"].endswith("क्या सब सही है?")
    assert tool(c, "save", call_id=call_id, confirmed="False")["saved"] is False  # never without her yes
    r = tool(c, "listen", call_id=call_id, said="naam Rina hai")
    assert r["fields"]["name"] == "Rina"
    assert tool(c, "save", call_id=call_id, confirmed="True", her_words="नहीं, गलत है")["saved"] is False
    assert tool(c, "save", call_id=call_id, confirmed="True", her_words="")["saved"] is False  # the model's word alone
    r = tool(c, "save", call_id=call_id, confirmed="True", her_words="हाँ सही है")
    assert r["saved"] and "बीपी ज़्यादा" in r["say"] and "(≥" not in r["say"]
    v = next(v for v in c.get("/api/visits").json() if v["engine"] == "call")
    assert v["fields"]["name"] == "Rina" and v["fields"]["hb_g_dl"] == 6.5
    assert {f["code"] for f in v["flags"]} >= {"high_bp", "severe_anaemia"}
    assert {"field": "name", "heard": "reena", "fixed": "Rina"} in c.get("/api/dictionary").json()  # spoken fix learned


def test_she_can_correct_anything_any_time_even_after_small_talk(c):
    call_id = start(c)
    tool(c, "listen", call_id=call_id, said="Sunita, BP 150 by 100, Hb 6.5")
    tool(c, "listen", call_id=call_id, said="aaj baarish bahut ho rahi hai")  # small talk must not rename her
    r = tool(c, "listen", call_id=call_id, said="bp 150 nahi 100 hai")  # "not 150, it's 100"
    assert r["fields"]["name"] == "Sunita" and r["fields"]["bp_systolic"] == 100
    assert r["say"].startswith("ठीक है, बीपी 100 बटा 100, बदल दिया।")
    for hb in ("Hb 7 nahi 8 hai", "nahi nahi Hb 9 hai"):  # as many times as she needs
        r = tool(c, "listen", call_id=call_id, said=hb)
    assert r["fields"]["hb_g_dl"] == 9
    assert tool(c, "listen", call_id=call_id, said="Sunita nahi Sunitha hai")["fields"]["name"] == "Sunitha"


def test_an_impossible_value_is_explained_not_ignored(c, monkeypatch):
    monkeypatch.setattr(calls, "ASK", {**calls.ASK, "anc": ["name", "hb_g_dl"]})
    call_id = start(c)
    tool(c, "listen", call_id=call_id, said="Kamla")
    r = tool(c, "listen", call_id=call_id, said="48")  # Hb can't be 48: say why and ask again, don't loop on "samjha nahi"
    assert "48" in r["problem"] and "नहीं हो सकता" in r["say"] and r["still_needed"] == ["हीमोग्लोबिन"]
    r = tool(c, "listen", call_id=call_id, said="9")
    assert r["fields"]["hb_g_dl"] == 9 and r["noted"] == "हीमोग्लोबिन 9" and r["problem"] == ""
    r = tool(c, "listen", call_id=call_id, said="Hb 48 hai")
    assert r["fields"]["hb_g_dl"] == 9 and r["problem"]  # the good value stays


def test_a_number_for_another_field_never_fills_the_question(c, monkeypatch):
    monkeypatch.setattr(calls, "ASK", {**calls.ASK, "anc": ["name", "age_years", "hb_g_dl"]})
    call_id = start(c)
    tool(c, "listen", call_id=call_id, said="Kamla")
    r = tool(c, "listen", call_id=call_id, said="Hb 48")  # asked her age; 48 belongs to Hb (and is impossible)
    assert "age_years" not in r["fields"] and r["problem"]


def test_a_unit_answer_goes_to_the_question_asked(c):
    c.headers["Authorization"] = "Bearer " + c.post("/api/demo-login", json={"role": "aww"}).json()["token"]
    call_id = start(c)
    tool(c, "listen", call_id=call_id, said="बच्चे का नाम ऋत्विक")
    r = tool(c, "listen", call_id=call_id, said="उसकी उम्र 5 साल है")
    assert r["fields"]["age_months"] == 60 and r["noted"] == "उम्र 5 साल"
    tool(c, "listen", call_id=call_id, said="18 किलो है")
    r = tool(c, "listen", call_id=call_id, said="15 सेंटीमीटर")  # asked MUAC; "cm" alone parses as height
    assert r["fields"]["muac_cm"] == 15 and "height_cm" not in r["fields"] and r["problem"] == ""


def test_her_yes_through_listen_saves_once(c):
    call_id = start(c)
    r = tool(c, "listen", call_id=call_id, said="Reena, 6 mahine, BP 120 by 80, HB saade nau, wajan 48")
    assert r["complete"]
    r = tool(c, "listen", call_id=call_id, said="हाँ सही है, ये डैशबोर्ड पे दिखेगा ना?")
    assert r["saved"] and r["say"].startswith("सेव हो गया")
    assert tool(c, "save", call_id=call_id, confirmed="true", her_words="haan")["saved"]  # the agent saves again: no-op
    assert sum(v["engine"] == "call" and v["fields"]["name"] == "Reena" for v in c.get("/api/visits").json()) == 1


def test_a_spoken_swap_does_not_also_answer_the_question(c):
    c.headers["Authorization"] = "Bearer " + c.post("/api/demo-login", json={"role": "aww"}).json()["token"]
    call_id = start(c)
    tool(c, "listen", call_id=call_id, said="नाम सोनू, उम्र 2 साल")
    tool(c, "listen", call_id=call_id, said="वजन 12 किलो")
    r = tool(c, "listen", call_id=call_id, said="12 नहीं 11")  # asked MUAC next
    assert r["fields"]["name"] == "सोनू" and r["fields"]["weight_kg"] == 11 and "muac_cm" not in r["fields"]


def test_change_an_old_entry_keeps_history(c):
    call_id = start(c)
    r = tool(c, "find", call_id=call_id, name="कमला")  # seeded demo visit: age 17, Hb 7.6
    assert r["found"] and r["say"].startswith("कमला की पिछली एंट्री") and r["say"].endswith("क्या बदलना है?")
    tool(c, "listen", call_id=call_id, said="Hb saade nau")
    assert tool(c, "save", call_id=call_id, confirmed="true", her_words="haan")["saved"]
    rows = [v for v in c.get("/api/visits").json() if v["fields"].get("name") == "कमला"]
    assert len(rows) == 1 and rows[0]["fields"]["hb_g_dl"] == 9.5  # changed in place, not a second row
    with db.connect() as con:
        before, after = con.execute("SELECT before_json, after_json FROM visit_edits WHERE visit_id = ?",
                                    (rows[0]["id"],)).fetchone()
    assert json.loads(before)["hb_g_dl"] == 7.6 and json.loads(after)["hb_g_dl"] == 9.5
    assert tool(c, "find", call_id=call_id, name="Nobody")["found"] is False


def test_unknown_call_gets_a_spoken_answer(c):
    assert "दोबारा कॉल" in tool(c, "listen", call_id="ffffff", said="hello")["say"]


def test_review_findings_stay_fixed(c):
    call_id = start(c)
    r = tool(c, "listen", call_id=call_id, said="हाँ जी नमस्ते")  # a greeting is not her name
    assert "name" not in r.get("fields", {})
    tool(c, "listen", call_id=call_id, said="Sunita, 7 mahine, BP 120 by 80, Hb 11, wajan 80")
    assert tool(c, "listen", call_id=call_id, said="BP 80 nahi 90 hai")["fields"]["weight_kg"] == 80  # never the wrong field
    for no in ["सेव मत करो", "जी नही", "roko", "no ji"]:  # refusals never save
        assert not tool(c, "save", call_id=call_id, confirmed="true", her_words=no)["saved"], no
    r = tool(c, "find", call_id=call_id, name="कमला")  # an unsaved entry is never dropped or overwritten
    assert not r["found"] and "Sunita" in r["say"]
    assert tool(c, "save", call_id=call_id, confirmed="true", her_words="हाँ सही है")["saved"]
    tool(c, "listen", call_id=call_id, said="Pooja")
    r = tool(c, "listen", call_id=call_id, said="2 minute rukiye, card dekhti hoon abhi")  # chat is not a value
    assert set(r["fields"]) == {"name"}
