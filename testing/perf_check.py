"""Measures API response times against a running backend (use the demo database).

Run:  backend\\venv\\Scripts\\python.exe testing\\perf_check.py [API_URL]
Prints the median and slowest time of each call over several runs.
"""
import statistics
import sys
import time

import httpx

API = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
RUNS = 7
c = httpx.Client(base_url=API, timeout=60)
stamp = str(int(time.time()))


def timed(fn):
    t = time.perf_counter()
    r = fn()
    return (time.perf_counter() - t) * 1000, r


def measure(name, fn, runs=RUNS):
    times = []
    for _ in range(runs):
        ms, r = timed(fn)
        assert r.status_code < 400 or name.startswith("wrong"), (name, r.status_code, r.text[:200])
        times.append(ms)
    print(f"{name:34} median {statistics.median(times):7.1f} ms   slowest {max(times):7.1f} ms")
    return r


measure("register (new shop)", lambda: c.post("/auth/register", json={
    "name": "Perf", "email": f"perf{stamp}{time.perf_counter_ns()}@t.pk", "password": "demo12345", "shop_name": "Perf Shop"}))
r = measure("login", lambda: c.post("/auth/login", data={"username": "sara@demo.pk", "password": "demo12345"}))
h = {"Authorization": "Bearer " + r.json()["access_token"]}
measure("wrong password", lambda: c.post("/auth/login", data={"username": "sara@demo.pk", "password": "nope12345"}))
measure("GET /auth/me", lambda: c.get("/auth/me", headers=h))
measure("GET /products", lambda: c.get("/products", headers=h))
measure("GET /messages (inbox, every 5 s)", lambda: c.get("/messages", headers=h))
measure("GET /orders", lambda: c.get("/orders", headers=h))
measure("GET /dashboard/summary", lambda: c.get("/dashboard/summary", headers=h))
measure("GET /shops/{slug} (public)", lambda: c.get("/shops/sara-collection"))
