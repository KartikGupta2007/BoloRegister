import os
import tempfile
import uuid

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_end_to_end_flow():
    with TestClient(app) as c:
        assert c.post("/api/login", json={"worker_id": "asha001", "pin": "0000"}).status_code == 401
        token = c.post("/api/login", json={"worker_id": "ASHA001", "pin": "1234"}).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        assert c.get("/api/visits", headers={"Authorization": "Bearer nope"}).status_code == 401

        ex = c.post("/api/extract", headers=h, json={
            "visit_type": "anc", "transcript": "सुनीता 7 महीने बीपी 150/100 वजन 58"}).json()
        assert ex["engine"] == "rules"
        assert ex["fields"]["bp_systolic"] == 150
        assert "high_bp" in {f["code"] for f in ex["flags"]}

        visit = {"id": str(uuid.uuid4()), "visit_type": "anc", "transcript": "x", "engine": "rules",
                 "fields": {**ex["fields"], "weight_kg": 999}, "recorded_at": "2026-11-28T10:00:00"}
        saved = c.post("/api/visits", headers=h, json=visit).json()
        assert "weight_kg" not in saved["fields"]  # server re-validates
        assert c.post("/api/visits", headers=h, json=visit).status_code == 200  # offline retry is idempotent
        assert len(c.get("/api/visits?visit_type=anc", headers=h).json()) == 1

        # another worker cannot see or overwrite it
        t2 = c.post("/api/login", json={"worker_id": "aww001", "pin": "1234"}).json()["token"]
        h2 = {"Authorization": f"Bearer {t2}"}
        assert c.get("/api/visits", headers=h2).json() == []
        assert c.post("/api/visits", headers=h2, json=visit).status_code == 409

        csv = c.get("/api/visits.csv?visit_type=anc", headers=h)
        assert csv.status_code == 200 and "सुनीता" in csv.text


def test_health_for_uptime_monitors():
    with TestClient(app) as c:
        assert c.get("/api/health").json()["ok"] is True
        assert c.head("/api/health").status_code == 200  # UptimeRobot free plan uses HEAD
