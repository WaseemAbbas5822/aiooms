"""Feeds the sample data with similar names into the app (in-memory database) and prints what happens.

Run from the project root:  backend\\venv\\Scripts\\python.exe testing\\sample_data_check.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend" / "tests")]

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
import models  # noqa: E402
from database import get_db  # noqa: E402
from test_dashboard import TestingSession, engine  # noqa: E402

models.Base.metadata.drop_all(engine)
models.Base.metadata.create_all(engine)


def db():
    s = TestingSession()
    try:
        yield s
    finally:
        s.close()


main.app.dependency_overrides[get_db] = db
c = TestClient(main.app)

print("== Shops with similar names")
for i, shop in enumerate(["Rehan Autos", "rehan autos", "Rehan-Autos!"]):
    r = c.post("/auth/register", json={"name": "Seller", "email": f"s{i}@test.com", "password": "secret123", "shop_name": shop})
    print(f"  register '{shop}' -> {r.status_code} {r.json()}")

tok = c.post("/auth/login", data={"username": "s0@test.com", "password": "secret123"}).json()["access_token"]
h = {"Authorization": f"Bearer {tok}"}

print("== Product added by hand, then the same name again")
kurta = {"title": "Cotton Kurta", "price": 2500, "variants": [{"size": "M", "colour": "White", "stock": 3}]}
for title in ("Cotton Kurta", "cotton  kurta"):
    r = c.post("/products", headers=h, json={**kurta, "title": title})
    print(f"  add '{title}' -> {r.status_code} {r.json().get('detail', 'created')}")

print("== CSV import with similar names")
csv = (ROOT / "sample_data" / "products_with_duplicates.csv").read_bytes()
r = c.post("/products/import", headers=h, files={"file": ("products.csv", csv, "text/csv")})
print(f"  import -> {r.status_code} imported={r.json().get('imported')}")
for w in r.json().get("warnings", []):
    print(f"   caution: {w}")

print("== Products now in the shop")
for p in c.get("/products", headers=h).json():
    print(f"  {p['title']!r:18} PKR {p['price']:>6}  " + ", ".join(f"{v['size'] or '-'}/{v['colour'] or '-'}:{v['stock']}" for v in p["variants"]))
