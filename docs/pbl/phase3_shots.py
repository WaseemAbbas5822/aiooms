"""Screenshots of every feature for the PBL Phase 3 report, taken on the demo data (sample_data/demo.db).

Needs: backend started with DATABASE_URL pointing at sample_data/demo.db (seeded), frontend on :3000.
Run:  backend\\venv\\Scripts\\python.exe docs\\pbl\\phase3_shots.py
"""
import re
import sqlite3
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

WEB, API = "http://localhost:3000", "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent / "screens"
DEMO_DB = ROOT / "sample_data" / "demo.db"
SELLER, ADMIN, PW = "sara@demo.pk", "admin@demo.pk", "demo12345"  # demo-only accounts


def shot(page, name, full=False):
    page.mouse.move(1430, 890)
    page.wait_for_timeout(900)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full)
    print("saved", name)


def login(page, email):
    page.evaluate("localStorage.clear()")
    page.goto(f"{WEB}/login")
    page.locator("#le").fill(email)
    page.locator("#lp").fill(PW)
    page.get_by_role("button", name="Log in").click()


OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    page = p.chromium.launch(channel="msedge").new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(20000)

    page.goto(WEB)
    shot(page, "01_home")
    page.goto(f"{WEB}/register")
    shot(page, "02_register")
    page.goto(f"{WEB}/login")
    page.locator("#le").fill(SELLER)
    page.locator("#lp").fill("wrong-password")
    page.get_by_role("button", name="Log in").click()
    expect(page.locator("p[role=alert]")).to_be_visible()
    shot(page, "03_login_error")

    login(page, SELLER)
    page.wait_for_url("**/dashboard")
    expect(page.get_by_text("Orders today", exact=True)).to_be_visible()
    shot(page, "04_dashboard")
    shot(page, "04b_dashboard_full", full=True)

    page.goto(f"{WEB}/products")
    expect(page.get_by_text("Lawn Suit").first).to_be_visible()
    shot(page, "05_products")
    page.goto(f"{WEB}/products/edit")
    page.locator("#t").fill("Lawn Suit")
    page.locator("#p").fill("4500")
    page.get_by_role("button", name="Save product").click()
    expect(page.locator("p[role=alert]")).to_be_visible()
    shot(page, "06_product_duplicate_caution")

    page.goto(f"{WEB}/inbox")
    page.get_by_role("region", name="Conversations").get_by_role("button", name=re.compile("Hira")).first.click()
    expect(page.get_by_role("complementary", name="New order")).to_be_visible()
    shot(page, "07_inbox_chat_and_order")
    page.get_by_role("group", name="Filter chats").get_by_role("button", name=re.compile("Needs reply")).click()
    shot(page, "08_inbox_needs_reply")

    page.goto(f"{WEB}/orders")
    expect(page.get_by_text("Cash on delivery to collect")).to_be_visible()
    shot(page, "09_orders")

    page.goto(f"{WEB}/settings")
    page.locator("#csv").set_input_files(str(ROOT / "sample_data" / "products_with_duplicates.csv"))
    box = page.get_by_role("status").filter(has_text="Please check")
    expect(box).to_be_visible()
    box.scroll_into_view_if_needed()
    shot(page, "10_settings_csv_cautions")
    page.evaluate("window.scrollTo(0, 0)")
    shot(page, "10b_settings_top")

    page.goto(f"{WEB}/business/sara-collection")
    expect(page.get_by_text("Lawn Suit").first).to_be_visible()
    shot(page, "11_public_shop")
    page.get_by_role("link", name="Ask about this").first.click()
    page.locator("#cn").fill("Nimra")
    page.locator("#cp").fill("03001239876")
    page.locator("#cm").fill("Is the blue lawn suit available in medium?")
    page.get_by_role("button", name="Send message").click()
    expect(page.get_by_text("Message sent").first).to_be_visible()
    shot(page, "12_public_shop_message_sent")

    # platform admin (created the same way create_admin.py does, in the demo database only)
    page.request.post(f"{API}/auth/register", data={"name": "Platform Admin", "email": ADMIN, "password": PW,
                                                    "shop_name": "AIOOMS Admin"})
    with sqlite3.connect(DEMO_DB) as c:
        c.execute("UPDATE vendors SET role='admin' WHERE email=?", (ADMIN,))
    login(page, ADMIN)
    page.wait_for_url("**/admin")
    expect(page.get_by_text("Platform overview")).to_be_visible()
    shot(page, "13_admin_overview")
    page.get_by_role("heading", name=re.compile("Shops and sellers")).scroll_into_view_if_needed()
    shot(page, "14_admin_shops")
