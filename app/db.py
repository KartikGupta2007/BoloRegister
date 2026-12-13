"""SQLite storage (WAL mode). Enough for a few hundred workers on one box; see architecture.md for the Postgres path."""
import hashlib
import hmac
import os
import secrets
import sqlite3
from difflib import SequenceMatcher
import time

DB_PATH = os.getenv("DB_PATH", "data/boloregister.db")
SESSION_DAYS = 30
_PBKDF2_ROUNDS = 100_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS workers (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL, village TEXT NOT NULL,
    pin_salt TEXT NOT NULL, pin_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY, worker_id TEXT NOT NULL REFERENCES workers(id),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS visits (
    id TEXT PRIMARY KEY,               -- client-generated UUID: makes offline re-sync idempotent
    worker_id TEXT NOT NULL REFERENCES workers(id),
    visit_type TEXT NOT NULL,
    transcript TEXT NOT NULL,
    fields_json TEXT NOT NULL,
    flags_json TEXT NOT NULL,
    engine TEXT NOT NULL,
    recorded_at TEXT NOT NULL,         -- when the worker spoke it (device clock)
    synced_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS visits_by_worker ON visits(worker_id, visit_type, recorded_at DESC);
CREATE TABLE IF NOT EXISTS visit_edits (  -- a saved row changed later (by phone call): who, when, before and after
    visit_id TEXT NOT NULL,
    worker_id TEXT NOT NULL,
    before_json TEXT NOT NULL,
    after_json TEXT NOT NULL,
    via TEXT NOT NULL,
    at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS corrections (  -- the worker's own dictionary: what speech heard, what she corrected it to
    worker_id TEXT NOT NULL REFERENCES workers(id),
    field TEXT NOT NULL,
    heard TEXT NOT NULL,                -- casefolded, whitespace-collapsed
    fixed TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (worker_id, field, heard)
);
"""

_FIRST = ["सुनीता", "रेखा", "गीता", "कमला", "सरोज", "मीना", "पूनम", "अनीता", "संगीता", "ललिता"]
_LAST = ["देवी", "कुमारी", "यादव", "वर्मा", "पटेल"]
_VILLAGES = ["रामपुर", "सोनपुर", "बेलाडीह", "चंदनपुर", "कोटरा", "सिरसा", "मधुबन", "धरमपुर"]


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout = 15000")
    con.execute("PRAGMA foreign_keys = ON")
    return con


def hash_pin(pin: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), _PBKDF2_ROUNDS).hex()


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def init(seed_demo: bool = True) -> None:
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    # Every uvicorn worker runs init at boot; switching to WAL ignores busy_timeout, so retry on lock.
    for attempt in range(50):
        try:
            return _init(seed_demo)
        except sqlite3.OperationalError as e:
            if "locked" not in str(e) or attempt == 49:
                raise
            time.sleep(0.1)


def _init(seed_demo: bool) -> None:
    with connect() as con:
        con.execute("PRAGMA journal_mode = WAL")
        con.executescript(SCHEMA)
        if seed_demo and con.execute("SELECT COUNT(*) FROM workers").fetchone()[0] == 0:
            # shortcut: all demo accounts share PIN 1234 and one salt; real onboarding gives each worker its own
            salt = secrets.token_hex(16)
            pin_hash = hash_pin("1234", salt)
            rows = []
            for i in range(1, 201):
                role, n = ("asha", i) if i <= 150 else ("aww", i - 150)
                rows.append((f"{role}{n:03d}", f"{_FIRST[i % 10]} {_LAST[i % 5]}", role, _VILLAGES[i % 8], salt, pin_hash))
            # OR IGNORE: several uvicorn workers may run init at the same moment
            con.executemany("INSERT OR IGNORE INTO workers VALUES (?,?,?,?,?,?)", rows)
        if seed_demo and con.execute("SELECT 1 FROM workers WHERE id = 'anm001'").fetchone() is None:
            salt = secrets.token_hex(16)  # an ANM supervises the ASHAs and Anganwadi workers of her village
            pin_hash = hash_pin("1234", salt)
            con.executemany("INSERT OR IGNORE INTO workers VALUES (?,?,?,?,?,?)",
                            [(f"anm{i + 1:03d}", f"{_FIRST[(i + 3) % 10]} {_LAST[i % 5]}", "anm", v, salt, pin_hash)
                             for i, v in enumerate(_VILLAGES)])


def login(worker_id: str, pin: str) -> tuple[str, dict] | None:
    with connect() as con:
        row = con.execute("SELECT * FROM workers WHERE id = ?", (worker_id.strip().lower(),)).fetchone()
        if row is None or not hmac.compare_digest(hash_pin(pin, row["pin_salt"]), row["pin_hash"]):
            return None
        token = secrets.token_urlsafe(32)
        con.execute("INSERT INTO sessions (token_hash, worker_id) VALUES (?, ?)", (_token_hash(token), row["id"]))
    return token, {k: row[k] for k in ("id", "name", "role", "village")}


def demo_login(role: str) -> tuple[str, dict] | None:
    """Session for a random demo worker of this role, so testers skip the PIN. Seeds a few visits the first time."""
    with connect() as con:
        row = con.execute("SELECT * FROM workers WHERE role = ? AND id GLOB ? ORDER BY random() LIMIT 1",
                          (role, f"{role}[0-9][0-9][0-9]")).fetchone()
        if row is None:
            return None
        token = secrets.token_urlsafe(32)
        con.execute("INSERT INTO sessions (token_hash, worker_id) VALUES (?, ?)", (_token_hash(token), row["id"]))
    return token, {k: row[k] for k in ("id", "name", "role", "village")}


LEARN_FIELDS = ("name", "husband_name", "mother_name")


def _norm(v) -> str:
    return " ".join(str(v).casefold().split())


def learn(worker_id: str, heard: dict, final: dict) -> None:
    """Remember names she corrected after speech filled them in, so the same mishearing is fixed next time."""
    rows = [(worker_id, f, _norm(heard[f])[:80], str(final[f]).strip()) for f in LEARN_FIELDS
            if heard.get(f) and final.get(f) and _norm(heard[f]) != _norm(final[f])
            and SequenceMatcher(None, _norm(heard[f]), _norm(final[f])).ratio() >= 0.5]  # a mishearing, not another woman
    with connect() as con:
        for f in LEARN_FIELDS:  # she typed or said this name herself: any rule that rewrites it is wrong
            if final.get(f):
                con.execute("DELETE FROM corrections WHERE worker_id = ? AND field = ? AND heard = ?",
                            (worker_id, f, _norm(final[f])))
        if rows:
            con.executemany("INSERT INTO corrections (worker_id, field, heard, fixed) VALUES (?,?,?,?) "
                            "ON CONFLICT (worker_id, field, heard) DO UPDATE SET fixed = excluded.fixed, count = count + 1",
                            rows)


def apply_learned(worker_id: str, fields: dict) -> tuple[dict, list[dict]]:
    """Exact matches only: Sunita and Sunaina are different women, so no fuzzy matching."""
    asked = [(f, _norm(fields[f])) for f in LEARN_FIELDS if fields.get(f)]
    if not asked:
        return fields, []
    with connect() as con:
        hits = {(r["field"], r["heard"]): r["fixed"] for r in con.execute(
            f"SELECT field, heard, fixed FROM corrections WHERE worker_id = ? AND ({' OR '.join(['(field = ? AND heard = ?)'] * len(asked))})",
            [worker_id] + [x for pair in asked for x in pair])}
    out, learned = dict(fields), []
    for f, h in asked:
        if (f, h) in hits:
            learned.append({"field": f, "heard": fields[f], "fixed": hits[(f, h)]})
            out[f] = hits[(f, h)]
    return out, learned


def corrections(worker_id: str) -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute(
            "SELECT field, heard, fixed FROM corrections WHERE worker_id = ? ORDER BY count DESC LIMIT 500", (worker_id,))]


def known_names(worker_id: str, limit: int = 35) -> list[str]:
    """Names from her own corrections and visits, most used first: speech recognition is biased toward them."""
    with connect() as con:
        fixed = [r[0] for r in con.execute(
            "SELECT fixed FROM corrections WHERE worker_id = ? ORDER BY count DESC LIMIT ?", (worker_id, limit))]
        seen = [r[0] for r in con.execute(
            "SELECT json_extract(fields_json, '$.name') AS n FROM visits WHERE worker_id = ? AND n IS NOT NULL "
            "GROUP BY n ORDER BY MAX(recorded_at) DESC LIMIT ?", (worker_id, limit))]
    return list(dict.fromkeys(fixed + seen))[:limit]


def worker_for_token(token: str) -> dict | None:
    with connect() as con:
        row = con.execute(
            "SELECT w.id, w.name, w.role, w.village FROM sessions s JOIN workers w ON w.id = s.worker_id "
            f"WHERE s.token_hash = ? AND s.created_at > datetime('now', '-{SESSION_DAYS} days')",
            (_token_hash(token),)).fetchone()
    return dict(row) if row else None
