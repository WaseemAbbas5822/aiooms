"""Runs the backend pytest suite, then each test on its own, and saves a screenshot of every run.

Run from the project root:  backend\\venv\\Scripts\\python.exe testing\\backend_shots.py
Outputs: testing/screenshots/UT-*.png, coverage_html/, pytest_report.html, backend_results.json
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BACKEND, OUT = ROOT / "backend", ROOT / "testing"
SHOTS = OUT / "screenshots"
PY = sys.executable
COV = ["--cov=main", "--cov=analytics", "--cov=admin", "--cov=meta", "--cov=models", "--cov=database"]
FEATURE = {"test_features.py": "Features 1-4", "test_dashboard.py": "Feature 5: Dashboard",
           "test_admin.py": "Platform admin", "test_fixes.py": "Regression"}


def pytest(*args):
    cmd = [PY, "-m", "pytest", *args, "-p", "no:warnings", "-p", "no:cacheprovider"]
    r = subprocess.run(cmd, cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


def terminal_html(command, output):
    body = html.escape(output)
    body = re.sub(r"\b(PASSED|passed)\b", r'<span class="ok">\1</span>', body)
    body = re.sub(r"\b(FAILED|failed|ERROR)\b", r'<span class="bad">\1</span>', body)
    return f"""<html><body style="margin:0;background:#0c0c0c">
<div id="t" style="width:1100px;font:14px Consolas,monospace;color:#cccccc;background:#0c0c0c">
<div style="background:#1f1f1f;color:#fff;padding:8px 14px;font-family:Segoe UI">Windows PowerShell</div>
<pre style="margin:0;padding:12px 14px;white-space:pre-wrap">PS {BACKEND}&gt; <span style="color:#f9f1a5">{html.escape(command)}</span>
{body}</pre></div>
<style>.ok{{color:#16c60c}}.bad{{color:#e74856}}</style></body></html>"""


def tc_ids():
    """Map test function name -> the '# TC-..' label written above it, if any."""
    ids = {}
    for f in (BACKEND / "tests").glob("test_*.py"):
        last = None
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"#\s*(TC-[\w-]+)", line.strip())
            if m:
                last = m.group(1)
            elif line.startswith("def test_"):
                ids[line[4:].split("(")[0]] = last
                last = None
    return ids


def main():
    SHOTS.mkdir(exist_ok=True)
    full_cmd = "python -m pytest tests -v --cov --html=pytest_report.html"
    full = pytest("tests", "-v", *COV, "--cov-report=term", f"--cov-report=html:{OUT / 'coverage_html'}",
                  f"--html={OUT / 'pytest_report.html'}", "--self-contained-html")
    (OUT / "backend_full_output.txt").write_text(full, encoding="utf-8")
    nodes = [l for l in pytest("tests", "--collect-only", "-q").splitlines() if "::" in l]
    labels, results = tc_ids(), []
    seq = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1100, "height": 400})

        def shoot(name, command, output):
            page.set_content(terminal_html(command, output))
            page.locator("#t").screenshot(path=str(SHOTS / name))

        # the full run is long, so split it into readable screenshots
        lines = full.splitlines()
        cut = next(i for i, l in enumerate(lines) if "coverage:" in l)
        shoot("UT-00-full-run-1.png", full_cmd, "\n".join(lines[:cut]))
        shoot("UT-00-full-run-2-coverage.png", full_cmd + "   (coverage summary)", "\n".join(lines[cut:]))

        for node in nodes:
            fname, func = node.split("::")
            fname = Path(fname).name
            label = labels.get(func)
            if not label:  # regression tests have no label in the file
                seq[fname] = seq.get(fname, 0) + 1
                label = f"TC-R{seq[fname]:02d}"
            out = pytest(node, "-v", "--no-header")
            status = "Pass" if re.search(r"\b1 passed\b", out) and "failed" not in out else "Fail"
            shot = f"UT-{label}.png"
            shoot(shot, f"python -m pytest {node} -v", out.strip())
            results.append({"id": label, "file": fname, "feature": FEATURE.get(fname, ""), "name": func,
                            "status": status, "shot": f"screenshots/{shot}"})
            print(label, status, func)

        for name, f in (("UT-report-html.png", OUT / "pytest_report.html"),
                        ("UT-coverage-html.png", OUT / "coverage_html" / "index.html")):
            page.set_viewport_size({"width": 1366, "height": 900})
            page.goto(f.as_uri())
            page.wait_for_timeout(800)
            page.screenshot(path=str(SHOTS / name), full_page=name.startswith("UT-coverage"))
            page.set_viewport_size({"width": 1100, "height": 400})
        browser.close()
    (OUT / "backend_results.json").write_text(json.dumps(results, indent=2))
    print(f"{sum(r['status'] == 'Pass' for r in results)}/{len(results)} passed")


if __name__ == "__main__":
    main()
