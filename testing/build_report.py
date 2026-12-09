"""Builds testing/AIOOMS_Test_Report.docx from the JSON results and screenshots.

Run after backend_shots.py, frontend_checks.py and e2e_test.py:  python testing\\build_report.py
"""
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

OUT = Path(__file__).parent
load = lambda name: json.loads((OUT / name).read_text())
backend, frontend, e2e = load("backend_results.json"), load("frontend_results.json"), load("e2e_results.json")
for r in backend:  # tests added after the audit get their own groups, by their TC label
    r["feature"] = {"TC-AF": "Audit fixes", "TC-SN": "Similar-name cautions", "TC-SP": "Login and sign-up speed"}.get(r["id"][:5], r["feature"])
full = (OUT / "backend_full_output.txt").read_text(encoding="utf-8")
cov = re.search(r"^TOTAL\s+\d+\s+\d+\s+(\d+%)", full, re.M)
cov = cov.group(1) if cov else "n/a"

doc = Document()
doc.styles["Normal"].font.name = "Calibri"
doc.styles["Normal"].font.size = Pt(11)
GREEN, RED = RGBColor(0x1E, 0x8E, 0x3E), RGBColor(0xC6, 0x28, 0x28)


def shade(cell, hex_fill):
    pr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:fill"), hex_fill)
    pr.append(sh)


def table(rows, header=True, widths=None):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.text = str(val)
            run = c.paragraphs[0].runs[0] if c.paragraphs[0].runs else None
            if run is None:
                continue
            run.font.size = Pt(10)
            if header and i == 0:
                run.bold = True
                shade(c, "D9E2F3")
            if val in ("Pass", "Fail"):
                run.bold = True
                run.font.color.rgb = GREEN if val == "Pass" else RED
            if widths:
                c.width = Inches(widths[j])
    return t


def kv_table(pairs):
    t = table([list(p) for p in pairs], header=False, widths=[1.5, 4.8])
    for row in t.rows:
        row.cells[0].paragraphs[0].runs[0].bold = True
        shade(row.cells[0], "F2F2F2")


def picture(path, caption, width=6.3):
    doc.add_picture(str(OUT / path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(caption)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True
    p.runs[0].font.size = Pt(9)


def human(name):
    return name.removeprefix("test_").replace("_", " ").capitalize()


count = lambda rs: (len(rs), sum(r["status"] == "Pass" for r in rs))

# ---------- Title ----------
doc.add_heading("AIOOMS - Testing and Validation Report", 0)
doc.add_paragraph("All-In-One Order Management System | Software Construction (BESE-30), MCS NUST\n"
                  "PBL Phase 3, Task 4: Validate the implementation through test cases")

# ---------- 1. Approach ----------
doc.add_heading("1. Testing approach and tools", 1)
doc.add_paragraph("The system was tested at three levels: backend unit and API tests, frontend static checks, "
                  "and end-to-end browser tests that use the real frontend and backend together.")
table([["Level", "Tool", "What it checks"],
       ["Unit / API tests", "pytest + FastAPI TestClient (in-memory SQLite)", "Every backend route and business rule: auth, products, stock, orders, dashboard, admin"],
       ["Code coverage", "pytest-cov (coverage.py)", "How much backend code the tests execute"],
       ["Test report", "pytest-html", "HTML report of every test with its result"],
       ["Static checks", "ESLint, Next.js build (TypeScript)", "Frontend code quality and type errors"],
       ["End-to-end (system) tests", "Playwright + Microsoft Edge", "Real user flows in the browser: register, login, products, shop page, inbox, orders, admin"],
       ["Manual API testing", "Swagger UI (/docs)", "Calling each endpoint by hand"]],
      widths=[1.4, 2.0, 2.9])

# ---------- 2. Summary ----------
doc.add_heading("2. Results summary", 1)
bt, bp = count(backend)
ft, fp = count(frontend)
et, ep = count(e2e)
table([["Test level", "Total", "Passed", "Failed"],
       ["Backend unit / API tests", bt, bp, bt - bp],
       ["Frontend static checks", ft, fp, ft - fp],
       ["End-to-end browser tests", et, ep, et - ep],
       ["Total", bt + ft + et, bp + fp + ep, (bt + ft + et) - (bp + fp + ep)]])
doc.add_paragraph(f"Backend code coverage: {cov} of statements.")

# ---------- 3. How to run ----------
doc.add_heading("3. How to run the tests", 1)
for line in [r"cd backend",
             r".\venv\Scripts\Activate.ps1",
             r"pip install -r requirements.txt pytest pytest-cov pytest-html playwright",
             r"pytest tests -v --cov=main --cov=analytics --cov=admin --cov-report=html",
             r"cd ..\frontend;  npm install;  npx eslint;  npm run build",
             r"# end-to-end: start backend (uvicorn main:app) and frontend (npm start), then:",
             r"python ..\testing\e2e_test.py <path to aiooms.db>",
             r"# sample data: start the backend with DATABASE_URL=sqlite:///D:/aiooms/sample_data/demo.db, then:",
             r"python ..\sample_data\seed_demo.py"]:
    p = doc.add_paragraph(line)
    p.runs[0].font.name = "Consolas"
    p.runs[0].font.size = Pt(9)

# ---------- 4. Backend ----------
doc.add_heading("4. Backend unit and API tests (pytest)", 1)
doc.add_paragraph("Each test starts from an empty in-memory database, so tests are independent. "
                  "Screenshots below show the complete run, the coverage summary, and then each test case run on its own.")
picture("screenshots/UT-00-full-run-1.png", "Figure: full backend test run (all tests)")
picture("screenshots/UT-00-full-run-2-coverage.png", f"Figure: backend code coverage summary ({cov})")
picture("screenshots/UT-report-html.png", "Figure: pytest-html report")
picture("screenshots/UT-coverage-html.png", "Figure: coverage HTML report")

for feature in dict.fromkeys(r["feature"] for r in backend):
    doc.add_heading(f"4.{list(dict.fromkeys(r['feature'] for r in backend)).index(feature) + 1} {feature}", 2)
    rows = [r for r in backend if r["feature"] == feature]
    table([["TC ID", "Test case", "Result"]] + [[r["id"], human(r["name"]), r["status"]] for r in rows],
          widths=[1.0, 4.4, 0.9])
    for r in rows:
        doc.add_heading(f"{r['id']}: {human(r['name'])}", 3)
        kv_table([("Test function", f"{r['file']}::{r['name']}"), ("Result", r["status"])])
        picture(r["shot"], f"Figure: {r['id']} test run")

# ---------- 5. Frontend static ----------
doc.add_heading("5. Frontend static checks", 1)
for r in frontend:
    doc.add_heading(f"{r['id']}: {r['title']}", 2)
    kv_table([("Steps", r["steps"]), ("Expected", r["expected"]), ("Actual", r["actual"]), ("Result", r["status"])])
    picture(r["shot"], f"Figure: {r['id']} output")

# ---------- 6. E2E ----------
doc.add_heading("6. End-to-end browser tests (Playwright)", 1)
doc.add_paragraph("These tests drive the real application in Microsoft Edge, the way a seller, a customer and "
                  "the platform admin would use it. They cover the five core features end to end.")
table([["TC ID", "Test case", "Result"]] + [[r["id"], r["title"], r["status"]] for r in e2e], widths=[1.0, 4.4, 0.9])
for r in e2e:
    doc.add_heading(f"{r['id']}: {r['title']}", 2)
    kv_table([("Steps", r["steps"]), ("Expected", r["expected"]), ("Actual", r["actual"]), ("Result", r["status"])])
    picture(r["shot"], f"Figure: {r['id']} screenshot")

# ---------- 7. Sample data and cautions ----------
doc.add_heading("7. Sample data with similar names", 1)
doc.add_paragraph(
    "To test how the system copes with realistic, messy input, a demo data set was loaded through the API: "
    "8 sellers, 6-9 products each and 6-8 customers each (48 products, 53 customer messages, 39 orders). Names "
    "were made to look alike on purpose: shops such as 'Naseem Mart' and 'NaseemMart', products such as 'Brake Pads' "
    "and 'brake pads', the same size listed twice, and repeated customer names. The files are in the sample_data folder "
    "(shops.csv, products.csv, messages.csv) and are loaded by sample_data/seed_demo.py into a separate demo database.")
doc.add_paragraph("Before this test the system accepted all of these silently. It now guides the seller with a caution:")
table([["Situation", "Before", "Now"],
       ["Shop name that looks like an existing shop", "Created silently", "Created, with a caution naming the other shop and the seller's own link"],
       ["Product with the same name as one in the shop", "Duplicate created", "Refused, with a hint to edit the existing product"],
       ["Same size and colour twice in one product", "Accepted", "Refused: put all its stock in one row"],
       ["CSV: same name, different capitals or spaces", "Separate products", "Merged into one product, caution shown"],
       ["CSV: two prices for one product", "Separate products", "First price used, caution shown"],
       ["CSV: same size listed twice", "Two identical rows", "Stock added together, caution shown"],
       ["CSV: product already in the shop", "Duplicate added", "Skipped, caution shown"],
       ["CSV: look-alike names (Cup Cakes / Cupcakes)", "No notice", "Kept apart, flagged as look-alike"],
       ["CSV: price that is not a number (nan)", "Server error 500", "Clear error message"]],
      widths=[2.2, 1.3, 2.8])
doc.add_paragraph("Backend tests TC-SN-01 to TC-SN-06 (section 4) check each caution automatically.")
picture("screenshots/CAUTION-0-seed-output.png", "Figure: loading the sample data; every caution the app returned is marked with '!'")
picture("screenshots/CAUTION-1-similar-shop.png", "Figure: registering 'Hina Baker' when 'Hina Bakers' already exists")
picture("screenshots/CAUTION-2-duplicate-product.png", "Figure: adding 'LAWN suit' when 'Lawn Suit' already exists")
picture("screenshots/CAUTION-3-csv-import.png", "Figure: CSV import lists what it skipped or changed under 'Please check'")

# ---------- 8. Swagger ----------
doc.add_heading("8. Manual API testing (Swagger UI)", 1)
doc.add_paragraph("FastAPI generates interactive API documentation at http://127.0.0.1:8000/docs, used to try each endpoint by hand.")
picture("screenshots/API-swagger.png", "Figure: Swagger UI listing all API endpoints")

# ---------- 9. Defects ----------
doc.add_heading("9. Defects found", 1)
defects = [["ID", "Found by", "Description", "Severity"]]
for r in e2e + frontend + backend:
    if r["status"] == "Fail":
        defects.append([r["id"], r.get("title") or human(r["name"]), r.get("actual", "Test failed"), "Medium" if r["id"].startswith("E2E") else "Low"])
if len(defects) == 1:
    doc.add_paragraph("No open defects: every test in the final run passes.")
else:
    table(defects, widths=[0.8, 1.9, 2.9, 0.7])
doc.add_heading("Defects fixed during testing", 2)
doc.add_paragraph("E2E-03 (register and login pages): when the server rejected the input with a validation error "
                  "(for example the email 'user@shop', which the browser accepts but the server does not), the server "
                  "returns a list of errors and the page showed '[object Object]' instead of a message. "
                  "Fix: register and login now show the server's validation message as text "
                  "(frontend/lib/api.ts, detailText). E2E-03 was re-run and passes.")
doc.add_paragraph("Code audit (each problem was first reproduced against the running app, then fixed and covered by a test):")
for line in [
    "TC-AF-01 Overselling: 8 orders sent at the same moment for 1 piece were all accepted. Stock is now checked and "
    "reduced in one database statement; now exactly 1 order is created and 7 are refused.",
    "TC-AF-02 Spam limit bypass: changing the X-Forwarded-For header reset the 10-messages-per-minute limit, and the "
    "list of visitors grew forever. The limit now uses the real client address and forgets idle visitors.",
    "TC-AF-03 Facebook webhook: a re-sent webhook stored the same message twice, and an event without a sender "
    "crashed the whole batch (HTTP 500). Messages are now stored once by their Facebook id and bad events are skipped.",
    "TC-AF-04 Sessions: after a password change, old login tokens still worked for up to 24 hours. Changing the "
    "password now logs out every other device.",
    "Database location: the SQLite file path depended on the folder the server was started from, so starting it "
    "from the wrong folder showed an empty app. The path is now fixed to the backend folder.",
    "TC-SP-01/02 Speed: log-in and sign-up took about 0.6 s each because passwords were hashed with bcrypt cost 12. "
    "The cost is now 10 (the usual minimum) and older hashes are upgraded on the next log-in: a log-in request now takes "
    "about 0.15 s and log-in to a loaded dashboard about 0.4 s. Sign-up now logs the seller straight in.",
]:
    doc.add_paragraph(line, style="List Bullet")

doc.save(OUT / "AIOOMS_Test_Report.docx")
print("saved", OUT / "AIOOMS_Test_Report.docx")
