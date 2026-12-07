import csv
import io
import json
import logging
import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db, llm, parser
from .risk import clean_fields, missing_required, risk_flags
from .schemas import DANGER_SIGNS_ANC, VISIT_TYPES, public_schemas

VisitType = Literal["anc", "child"]
log = logging.getLogger("boloregister")
STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")


@asynccontextmanager
async def lifespan(_app):
    db.init(seed_demo=os.getenv("SEED_DEMO", "1") == "1")
    yield


app = FastAPI(title="BoloRegister", lifespan=lifespan)


def current_worker(authorization: str = Header(default="")) -> dict:
    token = authorization.removeprefix("Bearer ").strip()
    worker = db.worker_for_token(token) if token else None
    if worker is None:
        raise HTTPException(401, "Please log in again")
    return worker


class LoginIn(BaseModel):
    worker_id: str = Field(max_length=20)
    pin: str = Field(min_length=4, max_length=8)


class ExtractIn(BaseModel):
    visit_type: VisitType
    transcript: str = Field(min_length=1, max_length=2000)


class CheckIn(BaseModel):
    visit_type: VisitType
    fields: dict


class VisitIn(BaseModel):
    id: str = Field(min_length=8, max_length=64)
    visit_type: VisitType
    transcript: str = Field(default="", max_length=2000)
    fields: dict
    engine: Literal["rules", "llm", "manual"] = "manual"
    recorded_at: str = Field(max_length=40)


def _review(visit_type: str, raw: dict) -> dict:
    fields, problems = clean_fields(visit_type, raw)
    return {"fields": fields, "problems": problems, "missing": missing_required(visit_type, fields),
            "flags": risk_flags(visit_type, fields)}


@app.api_route("/api/health", methods=["GET", "HEAD"])  # UptimeRobot's free plan sends HEAD
def health():
    try:
        with db.connect() as con:
            con.execute("SELECT 1 FROM workers LIMIT 1")
    except Exception:
        log.exception("health check: database unavailable")
        raise HTTPException(503, "Database unavailable")
    return {"ok": True, "llm": llm.enabled()}


@app.post("/api/login")
def login(body: LoginIn):
    # shortcut: no lockout after failed PINs; add per-worker rate limiting before a real pilot
    result = db.login(body.worker_id, body.pin)
    if result is None:
        raise HTTPException(401, "Wrong worker ID or PIN")
    token, worker = result
    return {"token": token, "worker": worker}


@app.get("/api/me")
def me(worker: dict = Depends(current_worker)):
    return worker


@app.get("/api/schemas")
def schemas():
    return public_schemas()


@app.post("/api/extract")
async def extract(body: ExtractIn, worker: dict = Depends(current_worker)):
    try:  # the rules run first: they are free, and the LLM router checks its answer against them
        parsed = parser.extract(body.visit_type, body.transcript)
    except Exception:  # a sentence the parser can't handle must not block the visit: she fills the form by hand
        log.exception("parser failed")
        parsed = {"fields": {}, "unplaced": []}
    rules, _ = clean_fields(body.visit_type, parsed["fields"])
    got = await llm.extract(body.visit_type, body.transcript, rules)
    if got:
        return {**_review(body.visit_type, got["fields"]), "engine": "llm", "model": got["model"], "unplaced": []}
    return {**_review(body.visit_type, parsed["fields"]), "engine": "rules", "model": None,
            "unplaced": parsed["unplaced"]}


@app.post("/api/check")
def check(body: CheckIn, worker: dict = Depends(current_worker)):
    return _review(body.visit_type, body.fields)


@app.post("/api/visits")
def save_visit(body: VisitIn, worker: dict = Depends(current_worker)):
    review = _review(body.visit_type, body.fields)  # never trust client-side values or flags
    with db.connect() as con:
        con.execute(
            "INSERT OR IGNORE INTO visits (id, worker_id, visit_type, transcript, fields_json, flags_json, engine,"
            " recorded_at) VALUES (?,?,?,?,?,?,?,?)",
            (body.id, worker["id"], body.visit_type, body.transcript, json.dumps(review["fields"], ensure_ascii=False),
             json.dumps(review["flags"], ensure_ascii=False), body.engine, body.recorded_at))
        row = con.execute("SELECT * FROM visits WHERE id = ? AND worker_id = ?", (body.id, worker["id"])).fetchone()
    if row is None:  # id taken by another worker's record
        raise HTTPException(409, "Duplicate record id")
    return _row(row)


def _row(r) -> dict:
    return {"id": r["id"], "visit_type": r["visit_type"], "transcript": r["transcript"],
            "fields": json.loads(r["fields_json"]), "flags": json.loads(r["flags_json"]), "engine": r["engine"],
            "recorded_at": r["recorded_at"], "synced_at": r["synced_at"]}


def _visits(worker_id: str, visit_type: str | None, limit: int) -> list[dict]:
    sql, args = "SELECT * FROM visits WHERE worker_id = ?", [worker_id]
    if visit_type:
        sql, args = sql + " AND visit_type = ?", args + [visit_type]
    with db.connect() as con:
        rows = con.execute(sql + " ORDER BY recorded_at DESC LIMIT ?", args + [limit]).fetchall()
    return [_row(r) for r in rows]


@app.get("/api/visits")
def list_visits(visit_type: VisitType | None = None, limit: int = Query(100, le=1000),
                worker: dict = Depends(current_worker)):
    return _visits(worker["id"], visit_type, limit)


@app.get("/api/visits.csv")
def export_csv(visit_type: VisitType, worker: dict = Depends(current_worker)):
    spec = VISIT_TYPES[visit_type]["fields"]
    buf = io.StringIO()
    buf.write("﻿")  # BOM so Excel shows Devanagari correctly
    w = csv.writer(buf)
    w.writerow(["तारीख / Date"] + [f"{f['hi']} / {f['en']}" for f in spec] + ["जोखिम / Risk flags"])
    for v in reversed(_visits(worker["id"], visit_type, 1000)):
        cells = []
        for f in spec:
            val = v["fields"].get(f["key"], "")
            if f["key"] == "danger_signs":
                val = ", ".join(DANGER_SIGNS_ANC[k]["en"] for k in val)
            elif isinstance(val, bool):
                val = "Yes" if val else ""
            cells.append(val)
        w.writerow([v["recorded_at"][:10]] + cells + ["; ".join(fl["en"] for fl in v["flags"])])
    name = f"register-{visit_type}-{worker['id']}.csv"
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="{name}"'})


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
