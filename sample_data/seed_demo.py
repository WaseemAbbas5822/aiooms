"""Loads the sample shops, products and customer messages through the AIOOMS API and prints every caution.

1. Start the backend on a separate demo database (keeps your real data clean):
     cd backend
     $env:DATABASE_URL = "sqlite:///D:/aiooms/sample_data/demo.db"; .\\venv\\Scripts\\python.exe -m uvicorn main:app
2. In another terminal, from the project root:
     backend\\venv\\Scripts\\python.exe sample_data\\seed_demo.py
All demo sellers use the password below. Running it twice is safe: existing shops are reused.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import httpx

API = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
PASSWORD = "demo12345"  # demo-only password for the sample sellers
HERE = Path(__file__).parent
STEPS = {"Pending": [], "Confirmed": ["Confirmed"], "Dispatched": ["Confirmed", "Dispatched"],
         "Delivered": ["Confirmed", "Dispatched", "Delivered"], "Cancelled": ["Cancelled"],
         "Returned": ["Confirmed", "Dispatched", "Delivered", "Returned"]}
api = httpx.Client(base_url=API, timeout=30)
rows = lambda name: list(csv.DictReader(open(HERE / name, encoding="utf-8")))  # noqa: E731
same = lambda s: " ".join(s.split()).casefold()  # noqa: E731
cautions = []


def caution(shop, text):
    cautions.append((shop, text))
    print(f"   ! {text}")


heads = {}
for s in rows("shops.csv"):
    print(f"\n== {s['shop_name']} ({s['email']})")
    r = api.post("/auth/register", json={"name": s["name"], "email": s["email"], "password": PASSWORD, "shop_name": s["shop_name"]})
    if r.status_code == 201:
        print(f"   shop link /business/{r.json()['shop_slug']}")
        if "warning" in r.json():
            caution(s["shop_name"], r.json()["warning"])
    else:
        print(f"   register: {r.json().get('detail')} (reusing it)")
    tok = api.post("/auth/login", data={"username": s["email"], "password": PASSWORD}).json()["access_token"]
    heads[s["email"]] = ({"Authorization": f"Bearer {tok}"}, s["shop_name"])

products = defaultdict(list)
for p in rows("products.csv"):
    products[p["shop_email"]].append(p)
for email, items in products.items():
    h, shop = heads[email]
    print(f"\n== Importing {len(items)} product rows for {shop}")
    lines = ["title,price,size,colour,stock"] + [",".join(p[k] for k in ("title", "price", "size", "colour", "stock")) for p in items]
    r = api.post("/products/import", headers=h, files={"file": ("products.csv", "\n".join(lines).encode(), "text/csv")})
    print(f"   imported {r.json().get('imported')} product(s)")
    for w in r.json().get("warnings", []):
        caution(shop, w)

catalog = {e: {same(p["title"]): p for p in api.get("/products", headers=h).json()} for e, (h, _) in heads.items()}
print("\n== Customer messages and orders")
for m in rows("messages.csv"):
    h, shop = heads[m["shop_email"]]
    prod = catalog[m["shop_email"]].get(same(m["product_title"])) if m["product_title"] else None
    msg = api.post("/messages/simulate", headers=h, json={"customer_name": m["customer_name"], "channel": m["channel"],
                                                          "text": m["text"], "product_id": prod["id"] if prod else None}).json()
    if not m["order_qty"] or not prod:
        continue
    qty = int(m["order_qty"])
    variant = next((v for v in prod["variants"] if v["stock"] >= qty), prod["variants"][0])
    r = api.post("/orders", headers=h, json={"message_id": msg["id"], "variant_id": variant["id"], "quantity": qty})
    if r.status_code != 201:
        caution(shop, f"Order for {m['customer_name']} ({prod['title']} x{qty}) refused: {r.json().get('detail')}")
        continue
    variant["stock"] -= qty
    for st in STEPS[m["order_status"] or "Pending"]:
        api.patch(f"/orders/{r.json()['id']}/status", headers=h, json={"status": st})

print("\n== Result per shop")
print(f"   {'shop':20} {'products':>8} {'messages':>8} {'orders':>6}  low stock")
for email, (h, shop) in heads.items():
    d = api.get("/dashboard/summary", headers=h).json()
    t = d["totals"]
    print(f"   {shop:20} {t['products']:>8} {t['messages']:>8} {t['orders']:>6}  {len(d['low_stock_items'])}")
print(f"\n{len(cautions)} caution(s) shown to sellers. Demo login: any email in shops.csv, password {PASSWORD}")
