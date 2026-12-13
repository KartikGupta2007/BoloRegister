"""Simulate N health workers using the app at once.

Each virtual worker logs in with a seeded demo account, then loops: speak a visit (POST /api/extract),
save it (POST /api/visits), refresh the home list (GET /api/visits). --think is the average pause between
loops; 0 = stress test with no pauses. Users are spread over several client processes because a single
asyncio+httpx process becomes the bottleneck long before the server does.

  python scripts/loadtest.py --base http://localhost:8000 --users 200 --duration 60 --think 3
"""
import argparse
import asyncio
import os
import random
from datetime import datetime, timedelta
import statistics
import time
import uuid
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import httpx

UTTERANCES = {
    "anc": ["सुनीता, पति मोहन, 7 महीने, बीपी 120/80, वजन 58, टीटी 2 लग गया",
            "रीना पति का नाम मनोज उम्र 32 साल छह महीने वजन अट्ठावन किलो खून की कमी 8 आयरन की 30 गोली दी अगली विज़िट 5 दिसंबर",
            "Pooja pati ka naam Ramesh 17 saal 8 mahine bp 150 by 100 hb saadhe nau sujan hai"],
    "child": ["राहुल 2 साल का लड़का माँ का नाम पूजा वजन 9.5 किलो लंबाई 82 सेमी MUAC 12 टीएचआर दिया",
              "bachchi Anjali maa ka naam Kavita dedh saal ki weight 7 kilo muac 11 ration diya next visit 10 din baad"],
}


def account(idx):
    return (f"asha{idx:03d}", "anc") if idx <= 150 else (f"aww{idx - 150:03d}", "child")


def spread():  # a visit some time in the last two weeks, during working hours, so the register looks lived-in
    d = datetime.now() - timedelta(days=random.randint(0, 13))
    return d.replace(hour=random.randint(8, 17), minute=random.randint(0, 59), second=0, microsecond=0).isoformat()


async def run_slice(ids, base, duration, think):
    lat, errors = defaultdict(list), defaultdict(int)

    async def timed(name, coro):
        t0 = time.perf_counter()
        try:
            r = await coro
            r.raise_for_status()
            return r
        except Exception as e:  # count every failure, keep the user going
            errors[f"{name}: {type(e).__name__}"] += 1
            return None
        finally:
            lat[name].append((time.perf_counter() - t0) * 1000)

    async def login(client, idx):
        r = await timed("login", client.post("/api/login", json={"worker_id": account(idx)[0], "pin": "1234"}))
        return r.json()["token"] if r is not None else None

    async def user(client, idx, token, deadline):
        if token is None:
            return
        vt, h = account(idx)[1], {"Authorization": f"Bearer {token}"}
        await asyncio.sleep(random.random() * max(think, 0.5))  # stagger start
        while time.perf_counter() < deadline:
            ex = await timed("extract", client.post("/api/extract", headers=h, json={
                "visit_type": vt, "transcript": random.choice(UTTERANCES[vt])}))
            if ex is not None:
                await timed("save", client.post("/api/visits", headers=h, json={
                    "id": str(uuid.uuid4()), "visit_type": vt, "transcript": "load test", "engine": "rules",
                    "fields": ex.json()["fields"], "recorded_at": spread()}))
            await timed("list", client.get("/api/visits?limit=15", headers=h))
            if think:
                await asyncio.sleep(min(random.expovariate(1 / think), deadline - time.perf_counter()) if
                                    deadline > time.perf_counter() else 0)

    limits = httpx.Limits(max_connections=len(ids), max_keepalive_connections=len(ids))
    async with httpx.AsyncClient(base_url=base, timeout=30, limits=limits) as client:
        # Phase 1: everyone logs in at the same moment (worst case; real sessions last 30 days)
        tokens = await asyncio.gather(*(login(client, i) for i in ids))
        # Phase 2: steady use
        deadline = time.perf_counter() + duration
        await asyncio.gather(*(user(client, i, t, deadline) for i, t in zip(ids, tokens)))
    return dict(lat), dict(errors)


def slice_entry(job):
    return asyncio.run(run_slice(*job))


def pct(xs, p):
    return statistics.quantiles(xs, n=100)[p - 1] if len(xs) > 1 else (xs[0] if xs else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--users", type=int, default=200)
    ap.add_argument("--duration", type=float, default=60)
    ap.add_argument("--think", type=float, default=3.0)
    ap.add_argument("--procs", type=int, default=min(8, os.cpu_count() or 4))
    a = ap.parse_args()
    assert 1 <= a.users <= 200, "seeded demo accounts: asha001-150, aww001-050"
    procs = min(a.procs, a.users)
    jobs = [(list(range(p + 1, a.users + 1, procs)), a.base, a.duration, a.think) for p in range(procs)]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(procs) as ex:
        results = list(ex.map(slice_entry, jobs))
    elapsed = time.perf_counter() - t0
    lat, errors = defaultdict(list), defaultdict(int)
    for l, e in results:
        for k, v in l.items():
            lat[k] += v
        for k, v in e.items():
            errors[k] += v
    steady = sum(len(lat[k]) for k in ("extract", "save", "list"))
    print(f"\n{a.users} users over {procs} client processes, {a.duration:.0f}s steady phase, think={a.think}s")
    print(f"steady throughput: {steady / a.duration:.1f} req/s   (wall time incl. login phase {elapsed:.0f}s)")
    print(f"{'endpoint':<9}{'count':>8}{'p50 ms':>9}{'p95 ms':>9}{'p99 ms':>9}{'max ms':>9}")
    for name in ("login", "extract", "save", "list"):
        xs = lat[name]
        if xs:
            print(f"{name:<9}{len(xs):>8}{pct(xs, 50):>9.1f}{pct(xs, 95):>9.1f}{pct(xs, 99):>9.1f}{max(xs):>9.0f}")
    print("errors:", dict(errors) or "none")


if __name__ == "__main__":
    main()
