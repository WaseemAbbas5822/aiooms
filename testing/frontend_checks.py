"""Runs ESLint and the production build of the frontend and screenshots both outputs.

Run from the project root:  backend\\venv\\Scripts\\python.exe testing\\frontend_checks.py
"""
import json
import re
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

from backend_shots import OUT, ROOT, SHOTS, terminal_html

FRONT = ROOT / "frontend"
CHECKS = [("FE-01", "ESLint code quality check", "npx eslint", "No lint errors"),
          ("FE-02", "Production build (TypeScript type check + compile)", "npm run build", "Build completes, all pages compile")]


def run(cmd):
    r = subprocess.run(cmd, cwd=FRONT, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr).strip()


results = []
with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 1100, "height": 400})
    for tc, title, cmd, expected in CHECKS:
        code, out = run(cmd)
        # eslint output has very long padded lines; squeeze the spaces so it fits the screenshot
        out = re.sub(r" {3,}", "  ", out)
        page.set_content(terminal_html(cmd, out).replace(str(ROOT / "backend"), str(FRONT)))
        page.locator("#t").screenshot(path=str(SHOTS / f"{tc}.png"))
        summary = next((l for l in out.splitlines() if "problem" in l), "") if tc == "FE-01" else "Build finished"
        results.append({"id": tc, "title": title, "steps": f"Run `{cmd}` in the frontend folder",
                        "expected": expected, "status": "Pass" if code == 0 and "error" not in summary else "Fail",
                        "actual": summary or ("No problems found" if code == 0 else "exit code %d" % code), "shot": f"screenshots/{tc}.png"})
        print(tc, results[-1]["status"], results[-1]["actual"])
    browser.close()
(OUT / "frontend_results.json").write_text(json.dumps(results, indent=2))
