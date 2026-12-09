"""End-to-end browser tests for AIOOMS (Playwright, uses the installed Microsoft Edge).

Needs the backend on :8000 and the frontend on :3000. Use a throwaway database: start the backend with
DATABASE_URL=sqlite:///<path>/test.db so your real data is not touched.
Run:  backend\\venv\\Scripts\\python.exe testing\\e2e_test.py <path to the test aiooms.db>
Writes screenshots to testing/screenshots and results to testing/e2e_results.json.
"""
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

WEB, API = "http://localhost:3000", "http://127.0.0.1:8000"
OUT = Path(__file__).parent
SHOTS = OUT / "screenshots"
DB = sys.argv[1] if len(sys.argv) > 1 else None  # path to the test aiooms.db, needed for the admin test
RUN = str(int(time.time()))[-6:]
VENDOR = {"name": "Naqeeb Tester", "email": f"vendor{RUN}@test.com", "password": "secret123", "shop": f"Naqeeb Store {RUN}"}
SLUG = VENDOR["shop"].lower().replace(" ", "-")
ADMIN = {"email": f"admin{RUN}@test.com", "password": "admin12345"}
results = []


def case(tc, title, steps, expected):
    def wrap(fn):
        def run(page):
            shot = SHOTS / f"{tc}.png"
            try:
                actual = fn(page) or "As expected"
                status = "Pass"
            except Exception as e:  # record the failure and keep going
                actual, status = f"{type(e).__name__}: {str(e).splitlines()[0]}", "Fail"
            page.mouse.move(1360, 760)  # keep hover styles out of the screenshot
            page.wait_for_timeout(700)  # let fade-in animations finish
            page.screenshot(path=str(shot))
            results.append({"id": tc, "title": title, "steps": steps, "expected": expected,
                            "actual": actual, "status": status, "shot": str(shot.relative_to(OUT))})
            print(f"{tc} {status}: {title}" + ("" if status == "Pass" else f"  -> {actual}"))
        return run
    return wrap


def login(page, email, password):
    page.goto(f"{WEB}/login")
    page.locator("#le").fill(email)
    page.locator("#lp").fill(password)
    page.get_by_role("button", name="Log in").click()


def fill_register(page, email, password):
    page.goto(f"{WEB}/register")
    page.locator("#rn").fill(VENDOR["name"])
    page.locator("#re").fill(email)
    page.locator("#rp").fill(password)
    page.locator("#rs").fill(VENDOR["shop"])


def open_chat(page, name):
    page.goto(f"{WEB}/inbox")
    page.get_by_role("region", name="Conversations").get_by_role("button", name=re.compile(name)).first.click()


@case("E2E-01", "Landing page loads", "Open http://localhost:3000", "Home page shows Log in and Open your shop links")
def t01(page):
    page.goto(WEB)
    expect(page.get_by_role("link", name="Log in").first).to_be_visible()
    expect(page.get_by_role("link", name="Open your shop").first).to_be_visible()


@case("E2E-02", "Protected page redirects to login", "Open /dashboard without logging in", "User is sent to /login")
def t02(page):
    page.goto(f"{WEB}/dashboard")
    page.wait_for_url("**/login")


@case("E2E-03", "Register rejects bad input with a clear message",
      "1) Enter a 7-character password and submit. 2) Use a valid password but the email 'user@shop' "
      "(accepted by the browser, rejected by the server) and submit",
      "1) The browser blocks the form (at least 8 characters). 2) A readable server error is shown, not '[object Object]'")
def t03(page):
    fill_register(page, f"short{RUN}@test.com", "abc1234")
    page.get_by_role("button", name="Create my shop").click()
    assert page.locator("#rp").evaluate("e => !e.validity.valid"), "7-character password was not blocked"
    assert page.url.endswith("/register")
    page.locator("#rp").fill("secret123")
    page.locator("#re").fill("user@shop")
    page.get_by_role("button", name="Create my shop").click()
    err = page.locator("p[role=alert]")
    expect(err).to_be_visible()
    text = err.inner_text()
    assert "object" not in text.lower(), f"error box shows '{text}' instead of a readable message"
    return f"Short password blocked by the browser; server error shown: {text}"


@case("E2E-04", "Vendor registers a new shop", "Fill name, email, password (8+ chars) and shop name, click Create my shop",
      "Account is created and the seller goes straight to their dashboard")
def t04(page):
    fill_register(page, VENDOR["email"], VENDOR["password"])
    expect(page.get_by_text(f"aiooms/business/{SLUG}")).to_be_visible()  # live preview of the shop link
    page.get_by_role("button", name="Create my shop").click()
    page.wait_for_url("**/dashboard")


@case("E2E-05", "Login with a wrong password is refused", "Enter the vendor email with a wrong password",
      "Error 'Wrong email or password' is shown, user stays on /login")
def t05(page):
    login(page, VENDOR["email"], "wrongpass1")
    expect(page.locator("p[role=alert]")).to_have_text("Wrong email or password")


@case("E2E-06", "Vendor logs in", "Enter the correct email and password, click Log in",
      "Dashboard opens with today's numbers and the shop link")
def t06(page):
    login(page, VENDOR["email"], VENDOR["password"])
    page.wait_for_url("**/dashboard")
    expect(page.get_by_role("heading", name=re.compile("Good (morning|afternoon|evening)"))).to_be_visible()
    expect(page.get_by_text(f"/business/{SLUG}").first).to_be_visible()


@case("E2E-07", "Vendor adds a product with size, colour and stock",
      "Products > Add: title 'Lawn Suit', price 2500, size M, colour Blue, stock 10, warn at 3, click Save product",
      "Product 'Lawn Suit' is listed on the Products page")
def t07(page):
    page.goto(f"{WEB}/products/edit")
    page.locator("#t").fill("Lawn Suit")
    page.locator("#p").fill("2500")
    page.locator("#sz0").select_option("M")
    page.locator("#co0").fill("Blue")
    page.locator("#st0").fill("10")
    page.locator("#th").fill("3")
    page.get_by_role("button", name="Save product").click()
    page.wait_for_url("**/products")
    expect(page.get_by_text("Lawn Suit").first).to_be_visible()


@case("E2E-08", "Customer messages the seller from the public shop page",
      "Open /business/<shop>, click Ask about this on 'Lawn Suit', enter name 'Sara', phone and question, click Send message",
      "Confirmation 'Message sent' is shown")
def t08(page):
    page.goto(f"{WEB}/business/{SLUG}")
    expect(page.get_by_text("Lawn Suit").first).to_be_visible()
    page.get_by_role("link", name="Ask about this").first.click()
    page.locator("#cn").fill("Sara")
    page.locator("#cp").fill("03001234567")
    page.locator("#cm").fill("Is medium available in blue?")
    page.get_by_role("button", name="Send message").click()
    expect(page.get_by_text("Message sent").first).to_be_visible()


@case("E2E-09", "Customer message appears in the vendor inbox and vendor replies",
      "Log in as vendor, open Inbox, open Sara's chat, type a reply and click Send",
      "Sara's message and the reply are shown in the same chat")
def t09(page):
    open_chat(page, "Sara")
    expect(page.get_by_text("Is medium available in blue?").first).to_be_visible()
    page.locator("#msg").fill("Yes, medium blue is available. Price PKR 2500.")
    page.get_by_role("button", name="Send", exact=True).click()
    expect(page.get_by_text("Yes, medium blue is available").first).to_be_visible()


@case("E2E-10", "Simulated Facebook message lands in the unified inbox",
      "Click Simulate, name 'Ali', channel Facebook, product Lawn Suit, text, click Add message",
      "A new Facebook chat from Ali appears in the inbox")
def t10(page):
    page.goto(f"{WEB}/inbox")
    page.get_by_role("button", name="Simulate").click()
    page.locator("#sn").fill("Ali")
    page.locator("#sc").select_option("facebook")
    page.locator("#sp").select_option(label="Lawn Suit")
    page.locator("#sm").fill("medium available hai? kitne ka?")
    page.get_by_role("button", name="Add message").click()
    expect(page.get_by_text("medium available hai? kitne ka?").first).to_be_visible()


@case("E2E-17", "Vendor closes a chat and reopens another",
      "Open Sara's chat, click Close chat, then click Ali in the chat list",
      "After closing, no chat is open ('Select a chat to start replying'); clicking Ali opens Ali's chat")
def t17(page):
    open_chat(page, "Sara")
    page.get_by_role("button", name="Close chat").click()
    expect(page.get_by_text("Select a chat to start replying")).to_be_visible()
    expect(page.locator("#msg")).to_have_count(0)
    page.get_by_role("region", name="Conversations").get_by_role("button", name=re.compile("Ali")).first.click()
    expect(page.get_by_role("region", name="Conversation with Ali")).to_be_visible()


@case("E2E-11", "Vendor turns a chat into an order (chat-to-order)",
      "Open Sara's chat; in the New order panel set quantity 2 and an address, click Create order",
      "The Orders page lists Sara's order: Lawn Suit M / Blue x 2, PKR 5,000, Pending")
def t11(page):
    open_chat(page, "Sara")
    panel = page.get_by_role("complementary", name="New order")
    expect(panel.locator("#oc")).to_have_value("Sara")
    panel.locator("#oq").fill("2")
    panel.locator("#oa").fill("House 12, Street 4, Rawalpindi")
    expect(panel.get_by_text("stock goes from 10 to 8")).to_be_visible()
    panel.get_by_role("button", name="Create order").click()
    page.wait_for_url("**/orders")
    row = page.get_by_role("row", name=re.compile("Sara"))
    expect(row).to_contain_text("PKR 5,000")
    expect(row).to_contain_text("Pending")


@case("E2E-12", "Vendor moves the order to Confirmed", "On the Orders page choose Confirmed in the Change status list",
      "Order status changes to Confirmed")
def t12(page):
    page.goto(f"{WEB}/orders")
    page.get_by_label(re.compile("Status of order")).first.select_option("Confirmed")
    expect(page.get_by_role("row", name=re.compile("Sara"))).to_contain_text("Confirmed")


@case("E2E-13", "Dashboard shows the order and reduced stock",
      "Open the dashboard after the order", "Orders today = 1, cash to collect PKR 5,000, M/Blue stock reduced from 10 to 8")
def t13(page):
    page.goto(f"{WEB}/dashboard")
    expect(page.get_by_text("PKR 5,000").first).to_be_visible()
    token = page.evaluate("localStorage.getItem('token')")
    stock = page.request.get(f"{API}/products", headers={"Authorization": "Bearer " + token}).json()
    left = stock[0]["variants"][0]["stock"]
    assert left == 8, f"stock is {left}, expected 8"
    return "Dashboard shows PKR 5,000 to collect; stock is 8"


@case("E2E-14", "Admin suspends a vendor from the admin panel",
      "Log in as platform admin, search the vendor's shop, click Suspend and confirm",
      "Admin panel opens; the vendor's status changes to Suspended")
def t14(page):
    page.evaluate("localStorage.clear()")
    login(page, ADMIN["email"], ADMIN["password"])
    page.wait_for_url("**/admin")
    page.locator("#vs").fill(VENDOR["shop"])
    page.get_by_role("button", name="Search").click()
    page.once("dialog", lambda d: d.accept())
    page.get_by_role("button", name="Suspend").first.click()
    expect(page.get_by_role("row", name=re.compile(VENDOR["shop"]))).to_contain_text("Suspended")


@case("E2E-15", "Suspended vendor cannot log in", "Log out, try to log in as the suspended vendor",
      "Error 'This account has been suspended' is shown")
def t15(page):
    page.evaluate("localStorage.clear()")
    login(page, VENDOR["email"], VENDOR["password"])
    expect(page.locator("p[role=alert]")).to_contain_text("suspended")


@case("E2E-16", "Suspended vendor's public shop is hidden", "Open the suspended vendor's /business/<shop> page",
      "Page says 'Shop not found'")
def t16(page):
    page.goto(f"{WEB}/business/{SLUG}")
    expect(page.get_by_text("Shop not found")).to_be_visible()


def make_admin(p):
    r = p.request.post(f"{API}/auth/register", data={"name": "Admin", "email": ADMIN["email"],
                                                     "password": ADMIN["password"], "shop_name": f"Admin {RUN}"})
    assert r.ok, r.text()
    with sqlite3.connect(DB) as c:  # same step create_admin.py does
        c.execute("UPDATE vendors SET role='admin' WHERE email=?", (ADMIN["email"],))


if __name__ == "__main__":
    SHOTS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.set_default_timeout(15000)
        for t in (t01, t02, t03, t04, t05, t06, t07, t08, t09, t10, t17, t11, t12, t13):
            t(page)
        make_admin(page)
        for t in (t14, t15, t16):
            t(page)
        try:  # Swagger UI loads its scripts from a CDN, so it can be slow
            page.goto(f"{API}/docs", wait_until="domcontentloaded", timeout=60000)
            page.get_by_text("AIOOMS API").first.wait_for(timeout=60000)
            page.screenshot(path=str(SHOTS / "API-swagger.png"))
        except Exception as e:
            print("Swagger screenshot skipped:", e)
        browser.close()
    (OUT / "e2e_results.json").write_text(json.dumps(results, indent=2))
    print(f"{sum(r['status'] == 'Pass' for r in results)}/{len(results)} passed")
