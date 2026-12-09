"""Screenshots of the similar-name cautions in the real UI, using the seeded demo shops.

Needs: backend on the demo database (see sample_data/seed_demo.py) and the frontend on :3000.
Run:  backend\\venv\\Scripts\\python.exe testing\\caution_shots.py
"""
import re
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

WEB = "http://localhost:3000"
ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "testing" / "screenshots"
RUN = str(int(time.time()))[-5:]

with sync_playwright() as p:
    page = p.chromium.launch(channel="msedge").new_page(viewport={"width": 1100, "height": 400})
    page.set_default_timeout(20000)

    # 0. the seed output (saved by: python sample_data\seed_demo.py > testing\seed_output.txt)
    seed = ROOT / "testing" / "seed_output.txt"
    if seed.exists():
        from backend_shots import terminal_html
        page.set_content(terminal_html("python sample_data\\seed_demo.py", seed.read_text(encoding="utf-8").strip())
                         .replace(str(ROOT / "backend"), str(ROOT)))
        page.locator("#t").screenshot(path=str(SHOTS / "CAUTION-0-seed-output.png"))
        print("0 seed output screenshot saved")
    page.set_viewport_size({"width": 1366, "height": 900})

    # 1. a shop name that looks like an existing one
    page.goto(f"{WEB}/register")
    page.locator("#rn").fill("Hina Test")
    page.locator("#re").fill(f"hina{RUN}@demo.pk")
    page.locator("#rp").fill("demo12345")
    page.locator("#rs").fill("Hina Baker")
    page.get_by_role("button", name="Create my shop").click()
    expect(page.get_by_role("status")).to_contain_text("'Hina Bakers' already exists")
    expect(page.get_by_role("link", name="Continue to my dashboard")).to_be_visible()
    page.screenshot(path=str(SHOTS / "CAUTION-1-similar-shop.png"))
    print("1 similar shop name: caution shown")

    # 2. adding a product whose name already exists
    page.goto(f"{WEB}/login")
    page.locator("#le").fill("sara@demo.pk")
    page.locator("#lp").fill("demo12345")
    page.get_by_role("button", name="Log in").click()
    page.wait_for_url("**/dashboard")
    page.goto(f"{WEB}/products/edit")
    page.locator("#t").fill("LAWN suit")
    page.locator("#p").fill("4500")
    page.locator("#sz0").select_option("M")
    page.get_by_role("button", name="Save product").click()
    expect(page.locator("p[role=alert]")).to_contain_text("already have a product called 'Lawn Suit'")
    page.screenshot(path=str(SHOTS / "CAUTION-2-duplicate-product.png"))
    print("2 duplicate product: refused with guidance")

    # 3. importing the messy sample CSV into a shop that already has some of those products
    page.goto(f"{WEB}/settings")
    page.locator("#csv").set_input_files(str(ROOT / "sample_data" / "products_with_duplicates.csv"))
    box = page.get_by_role("status").filter(has_text="Please check")
    expect(box).to_be_visible()
    box.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    page.screenshot(path=str(SHOTS / "CAUTION-3-csv-import.png"))
    print("3 CSV import cautions:", re.sub(r"\s+", " ", box.inner_text())[:400])
