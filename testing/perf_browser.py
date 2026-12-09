"""Times what a user waits for in the browser: register, login, and opening each main page.

Needs the backend (demo database) and the frontend on :3000.
Run:  backend\\venv\\Scripts\\python.exe testing\\perf_browser.py
"""
import time

from playwright.sync_api import expect, sync_playwright

WEB = "http://localhost:3000"
results = []


def timed(name, action, ready):
    t = time.perf_counter()
    action()
    ready()
    ms = (time.perf_counter() - t) * 1000
    results.append((name, ms))
    print(f"{name:40} {ms:7.0f} ms")


with sync_playwright() as p:
    page = p.chromium.launch(channel="msedge").new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(30000)
    page.goto(f"{WEB}/register")
    stamp = str(int(time.time()))
    page.locator("#rn").fill("Speed Test")
    page.locator("#re").fill(f"speed{stamp}@demo.pk")
    page.locator("#rp").fill("demo12345")
    page.locator("#rs").fill(f"Speed Shop {stamp}")
    timed("register: click > dashboard", lambda: page.get_by_role("button", name="Create my shop").click(),
          lambda: page.wait_for_url("**/dashboard"))
    page.evaluate("localStorage.clear()")
    page.goto(f"{WEB}/login")
    page.locator("#le").fill("sara@demo.pk")
    page.locator("#lp").fill("demo12345")
    timed("login: click > dashboard numbers", lambda: page.get_by_role("button", name="Log in").click(),
          lambda: expect(page.get_by_text("Orders today", exact=True)).to_be_visible())
    for name, url, ready in [("open Products", "/products", "Lawn Suit"), ("open Inbox", "/inbox", "Hira"),
                             ("open Orders", "/orders", "Cash on delivery to collect"), ("open Settings", "/settings", "Import products"),
                             ("open Dashboard", "/dashboard", "Top products"), ("open public shop page", "/business/sara-collection", "Lawn Suit")]:
        timed(name, lambda: page.goto(f"{WEB}{url}"), lambda: expect(page.get_by_text(ready).first).to_be_visible())
