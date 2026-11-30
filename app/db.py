"""SQLite storage (WAL mode). Enough for a few hundred workers on one box; see architecture.md for the Postgres path."""
import hashlib
import hmac
import os
import secrets
import sqlite3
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


def login(worker_id: str, pin: str) -> tuple[str, dict] | None:
    with connect() as con:
        row = con.execute("SELECT * FROM workers WHERE id = ?", (worker_id.strip().lower(),)).fetchone()
        if row is None or not hmac.compare_digest(hash_pin(pin, row["pin_salt"]), row["pin_hash"]):
            return None
        token = secrets.token_urlsafe(32)
        con.execute("INSERT INTO sessions (token_hash, worker_id) VALUES (?, ?)", (_token_hash(token), row["id"]))
    return token, {k: row[k] for k in ("id", "name", "role", "village")}


def worker_for_token(token: str) -> dict | None:
    with connect() as con:
        row = con.execute(
            "SELECT w.id, w.name, w.role, w.village FROM sessions s JOIN workers w ON w.id = s.worker_id "
            f"WHERE s.token_hash = ? AND s.created_at > datetime('now', '-{SESSION_DAYS} days')",
            (_token_hash(token),)).fetchone()
    return dict(row) if row else None
