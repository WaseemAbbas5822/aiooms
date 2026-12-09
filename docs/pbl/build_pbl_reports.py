"""Builds the PBL Phase 2 (Analysis and Design) and Phase 3 (Implementation) reports as Word files,
using the cover page, page border and fonts of the reference report.

Run:  python docs\\pbl\\build_pbl_reports.py
Needs: docs/pbl/diagrams/*.png (diagrams.py), docs/pbl/screens/*.png (phase3_shots.py), testing/*.json and screenshots.
"""
import copy
import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
REFERENCE = Path(r"D:\Semster 4\Sem 4\OS\LABS\OEL\OEL M REHAN SABIR OS.docx")
DIAG, SCREENS, TESTING = HERE / "diagrams", HERE / "screens", ROOT / "testing"
FONT, BODY, H1, H2, SMALL = "Times New Roman", 14, 16, 14, 11
TEAM = [("01", "534660", "ASC", "Muhammad Rehan Sabir"), ("02", "", "", "Waseem Abbas"),
        ("03", "", "", "Amaan Shahid"), ("04", "", "", "Naqeeb")]
DATE = ("8", "December", "2026")


# ---------- template ----------
def base(subtitle: str, report_label: str) -> Document:
    doc = Document(REFERENCE)
    body = doc.element.body
    keep = list(body)[:7]  # cover table, "Submitted By", team table, date
    for el in list(body):
        if el not in keep and el.tag != qn("w:sectPr"):
            body.remove(el)
    cover = doc.tables[0]
    swap = {"OPERATING SYSTEMS ": "SOFTWARE CONSTRUCTION", "OPEN ENDED LAB": subtitle, "Ms Aqsa": "Snr. Lec. Fawad Khan",
            "Lab Report": "Report", "OEL": report_label, "BE SE": "BESE-30"}
    for row in cover.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for r in p.runs:
                    if r.text in swap:
                        r.text = swap[r.text]
    team = doc.tables[1]
    template_row = team.rows[1]._tr
    for member in TEAM[1:]:
        new = copy.deepcopy(template_row)
        team._tbl.append(new)
    for row, member in zip(team.rows[1:], TEAM):
        for cell, value in zip(row.cells, member):
            runs = [r for p in cell.paragraphs for r in p.runs]
            runs[0].text = value
            for r in runs[1:]:
                r.text = ""
    date = next(p for p in doc.paragraphs if p.text.startswith("Dated:"))
    for r in date.runs:
        r.text = {" 12": f" {DATE[0]}", "April": DATE[1], ", 2026": f", {DATE[2]}"}.get(r.text, r.text)
    return doc


def run(p, text, bold=False, italic=False, size=BODY, color=None):
    r = p.add_run(text)
    r.font.name, r.font.size, r.bold, r.italic = FONT, Pt(size), bold, italic
    r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    return r


def para(doc, text="", bold=False, align=None, size=BODY, after=6, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "justify":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if text:
        # **bold** segments inside the text
        for i, part in enumerate(text.split("**")):
            if part:
                run(p, part, bold=bold or i % 2 == 1, size=size, italic=italic)
    return p


def text(doc, s):
    return para(doc, s, align="justify")


def title(doc, s):
    p = para(doc, after=12, align="center")
    p.add_run().add_break(WD_BREAK.PAGE)
    run(p, s, bold=True, size=18)


def h1(doc, s):
    p = para(doc, s, bold=True, size=H1, after=6)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.keep_with_next = True


def h2(doc, s):
    p = para(doc, s, bold=True, size=H2, after=4)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.keep_with_next = True


def bullets(doc, items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(2)
        for i, part in enumerate(it.split("**")):
            if part:
                run(p, part, bold=i % 2 == 1)


def shade(cell, fill):
    pr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:fill"), fill)
    pr.append(sh)


def table(doc, rows, widths, header=True, size=SMALL):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Inches(widths[j])
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            for k, part in enumerate(str(val).split("**")):
                if part:
                    run(p, part, bold=(header and i == 0) or k % 2 == 1, size=size,
                        color=("1E7B34" if val == "Pass" else None))
            if header and i == 0:
                shade(c, "D9E2F3")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def kv(doc, pairs, widths=(1.7, 5.3)):
    t = table(doc, [list(p) for p in pairs], widths, header=False)
    for row in t.rows[:-1]:  # keep the whole table on one page
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.keep_with_next = True
    for row in t.rows:
        shade(row.cells[0], "F2F2F2")
        for r in row.cells[0].paragraphs[0].runs:
            r.bold = True


FIG = {"n": 0}


def figure(doc, path, caption, width=6.9):
    FIG["n"] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(width))
    para(doc, f"Figure {FIG['n']}: {caption}", align="center", size=SMALL, italic=True, after=10)


# ---------- Phase 2 ----------
FEATURES = [
    ("UC-1", "Unified multi-channel inbox",
     "Messages from the shop page, Facebook Messenger and Instagram arrive in one inbox, with one chat per customer."),
    ("UC-2", "Reply from one screen",
     "The seller answers any customer from the same screen; Facebook replies are delivered through the Messenger Send API."),
    ("UC-3", "Chat-to-order",
     "A customer message is turned into an order in one step: product, size/colour, quantity, phone and address."),
    ("UC-4", "Order tracking with automatic stock",
     "Orders move Pending > Confirmed > Dispatched > Delivered (or Returned / Cancelled); stock drops on order and comes back on cancel or return."),
    ("UC-5", "Daily dashboard",
     "Orders today, sales, cash on delivery still to collect, chats waiting for a reply, low-stock items and per-product enquiries."),
]

USE_CASES = [
    dict(id="UC-1", name="Receive messages in one inbox", actors="Customer (primary), Facebook (external system), Vendor",
         desc="A customer asks about a product on the shop page or on Facebook Messenger; the message appears in the vendor's unified inbox.",
         pre="The vendor has registered. For Facebook, a Page is connected under Settings and the webhook is configured.",
         main=["Customer opens the public shop page /business/<shop> and taps Ask about this on a product.",
               "Customer enters a name, an optional phone/email and the question, then taps Send message.",
               "System checks the shop exists and is active, applies the spam limit (10 messages per minute) and stores the message with channel 'shop'.",
               "The vendor's Inbox reloads every 5 seconds and shows the message in that customer's chat, newest chat first."],
         alt=["Facebook: Meta calls POST /webhook/meta; the system checks the signature, skips a message it already stored (same Facebook id) and stores the rest with channel 'facebook'.",
              "Spam limit reached: the customer sees 'Too many messages. Please wait a minute.'",
              "Suspended or unknown shop: the shop page says 'Shop not found'."],
         post="The message is stored and counted as a chat waiting for a reply."),
    dict(id="UC-2", name="Reply to a customer", actors="Vendor (primary), Facebook (external system)",
         desc="The vendor replies to a customer from the inbox, whatever channel the customer used.",
         pre="The vendor is logged in and the chat contains at least one customer message.",
         main=["Vendor opens Inbox and selects a chat (or filters by channel or Needs reply).",
               "Vendor types a reply or picks a quick reply and taps Send.",
               "System checks that the message belongs to this vendor.",
               "For a Facebook chat the system sends the text through the Graph API Send API.",
               "System stores the reply (direction 'out') in the same chat and shows it."],
         alt=["Facebook rejects the send: the reply is not stored and the vendor sees the Facebook error.",
              "Shop-page customer: the reply is stored; the customer reads it under My chat on the shop page."],
         post="The chat no longer counts as waiting for a reply."),
    dict(id="UC-3", name="Turn a chat into an order", actors="Vendor",
         desc="The vendor creates an order directly from a customer message.",
         pre="The vendor is logged in, has at least one product with stock, and the chat has a customer message.",
         main=["Vendor opens a chat; the New order panel is filled in from the selected message (customer, product asked about, phone).",
               "Vendor chooses the product variant (size/colour), quantity, phone and delivery address.",
               "The panel shows the cash-on-delivery total and how the stock will change.",
               "Vendor taps Create order.",
               "System lowers the stock and stores the order as Pending in one step, so two orders cannot take the last piece.",
               "Vendor is taken to the Orders page."],
         alt=["Not enough stock: 'Only N in stock' is shown and nothing is saved.",
              "Variant or message of another vendor: 404, nothing is saved."],
         post="A Pending order exists and the variant's stock is lower."),
    dict(id="UC-4", name="Track order status and stock", actors="Vendor",
         desc="The vendor moves an order through its life cycle; stock is restored automatically when an order is cancelled or returned.",
         pre="The order exists and belongs to the vendor.",
         main=["Vendor opens Orders and filters by status if needed.",
               "Vendor picks the next status in Change status (only allowed next steps are offered).",
               "System checks the transition (Pending > Confirmed > Dispatched > Delivered; Returned and Cancelled are final).",
               "For Dispatched or Delivered orders the vendor can add a courier and tracking number and print a delivery slip."],
         alt=["Cancelled or Returned: the stock is put back exactly once.",
              "Not allowed (e.g. Pending > Delivered): 'A Pending order cannot become Delivered'."],
         post="Status, cash to collect and stock are up to date everywhere."),
    dict(id="UC-5", name="View the daily dashboard", actors="Vendor",
         desc="The vendor sees the day at a glance.",
         pre="The vendor is logged in.",
         main=["Vendor opens Dashboard.",
               "System loads the vendor's products, orders and messages and computes today's figures in Pakistan time.",
               "Dashboard shows orders today, cash on delivery to collect, chats waiting for reply, running-low items, top products, messages by channel and recent orders."],
         alt=["New shop with no data: all figures show 0 with hints to add a product or reply to messages."],
         post="No data changes (read only)."),
]


def phase2():
    doc = base("PBL - PHASE 2: ANALYSIS AND DESIGN", "PBL Phase 2")
    title(doc, "ANALYSIS AND DESIGN REPORT")
    para(doc, "AIOOMS - All-In-One Order Management System", bold=True, align="center", after=10)

    h1(doc, "1. Introduction")
    text(doc, "Small online sellers in Pakistan take orders through Facebook, Instagram and chat apps. Messages are scattered, "
              "orders are written in notebooks, stock is guessed and nobody knows how much cash is still to be collected on delivery. "
              "**AIOOMS** gives each seller one web application to receive every message, reply, turn a chat into an order, track it "
              "until delivery and see the day's numbers.")
    text(doc, "This report turns the solution proposed in Phase 1 into design models using standard UML notation: the tools and "
              "technologies, the use case model with one detailed use case per main feature, class diagrams, sequence diagrams and a "
              "deployment diagram. The five main features are:")
    table(doc, [["ID", "Main feature", "What it does"]] + [list(f) for f in FEATURES], [0.7, 2.0, 4.3])

    h1(doc, "2. Tools, Technologies and Frameworks")
    table(doc, [["Area", "Tool / technology", "Why it was chosen"],
                ["IDE", "Visual Studio Code", "One editor for Python and TypeScript, built-in terminal and Git"],
                ["Programming languages", "Python 3.14 (backend), TypeScript (frontend)", "Python for fast API development; TypeScript adds type checking in the browser code"],
                ["Backend framework", "FastAPI 0.163 on Uvicorn 0.54", "Fast REST API with automatic request validation and Swagger documentation"],
                ["Data validation", "Pydantic 2 + email-validator", "Every request body is checked (lengths, numbers >= 0, valid email) before it reaches the code"],
                ["Database", "SQLite (file aiooms.db)", "No server to install; one file is enough for a small shop and for the demo"],
                ["ORM", "SQLAlchemy 2.1", "Maps Python classes (Vendor, Product, Order...) to tables and keeps queries safe from SQL injection"],
                ["Frontend framework", "Next.js 16 (App Router) with React 19", "Page routing, fast loading and a component-based UI"],
                ["Styling", "Tailwind CSS 4", "Consistent responsive design for phone and desktop"],
                ["Authentication", "JWT (PyJWT, HS256), bcrypt, OAuth2 password flow", "Stateless login tokens valid 24 h; passwords stored only as bcrypt hashes; roles vendor and admin"],
                ["External API", "Meta Messenger Platform (webhook + Graph Send API), httpx", "Receive and answer Facebook messages; webhook signatures are verified with the app secret"],
                ["Dev tools", "Git and GitHub (feature branches + pull requests), npm, pip/venv, ngrok", "Team workflow; ngrok gives the local backend a public HTTPS URL for the Facebook webhook"],
                ["Testing", "pytest + FastAPI TestClient, pytest-cov, Playwright, ESLint", "Unit/API tests, coverage, end-to-end browser tests and code-quality checks"],
                ["API documentation", "Swagger UI (generated by FastAPI at /docs)", "Try every endpoint by hand"],
                ["Design / diagrams", "UML (use case, class, sequence, deployment)", "Standard notation required by the PBL"]],
          [1.6, 2.4, 3.0])

    h1(doc, "3. Use Case Model")
    h2(doc, "3.1 Actors")
    bullets(doc, ["**Vendor (seller):** registers a shop, manages products and stock, answers customers, creates and tracks orders, reads the dashboard.",
                  "**Customer:** opens the seller's public shop link, browses products and sends a message. No account is needed.",
                  "**Platform Admin:** the owner of AIOOMS; sees platform totals, searches shops and suspends or reactivates sellers. Sees counts only, never message text.",
                  "**Facebook (external system):** delivers Messenger messages to AIOOMS through a webhook and receives the seller's replies."])
    h2(doc, "3.2 Main Use Case Diagram")
    figure(doc, DIAG / "usecase.png", "Main use case diagram of AIOOMS (the five main features are shaded)")
    text(doc, "The five shaded use cases (UC-1 to UC-5) are the main features. Register / Log in, Manage products and stock (extended "
              "by Import products from CSV), Browse shop and message seller, and the two admin use cases support them.")
    h2(doc, "3.3 Use Case Descriptions")
    for uc in USE_CASES:
        para(doc, f"{uc['id']}: {uc['name']}", bold=True, after=3).paragraph_format.keep_with_next = True
        kv(doc, [("Use case ID", uc["id"]), ("Name", uc["name"]), ("Actors", uc["actors"]), ("Description", uc["desc"]),
                 ("Preconditions", uc["pre"]),
                 ("Main flow", " ".join(f"{i}. {s}" for i, s in enumerate(uc["main"], 1))),
                 ("Alternative flows", " ".join(f"{chr(97 + i)}) {s}" for i, s in enumerate(uc["alt"]))),
                 ("Postconditions", uc["post"])])

    h1(doc, "4. Class Diagrams")
    h2(doc, "4.1 Domain Model")
    figure(doc, DIAG / "class_domain.png", "Class diagram 1: domain model (SQLAlchemy entities)")
    text(doc, "A **Vendor** owns its products, messages, orders and connected Facebook pages, so every query is filtered by vendor_id "
              "and one seller can never see another seller's data. A **Product** is made of one or more **Variants** (size and colour), "
              "and stock is kept per variant. A **Message** may point to the product the customer asked about. An **Order** is created "
              "from a message and takes its stock from one variant; it copies the product title, variant label and unit price so old "
              "orders stay correct even after a product is renamed or deleted. **ChannelAccount** stores a connected Facebook Page.")
    h2(doc, "4.2 System Components")
    figure(doc, DIAG / "class_components.png", "Class diagram 2: main frontend and backend components")
    text(doc, "The Next.js pages never talk to the database. They call the **api.ts** client, which sends REST requests with the JWT to "
              "**main.py**. The routes check the token (current_vendor / current_admin), validate the input and use **analytics.py** for the "
              "dashboard, **admin.py** for platform figures and **meta.py** for Facebook. **database.py** gives each request its own session.")

    h1(doc, "5. Sequence Diagrams")
    seqs = [("sd1_login", "Vendor logs in", "The password is checked with bcrypt; on success a 24-hour JWT is stored in the browser. Wrong passwords get 401 and suspended accounts 403."),
            ("sd2_message", "Customer message reaches the unified inbox (UC-1)", "Shop-page and Facebook messages take different paths into the same messages table; the inbox polls every 5 seconds."),
            ("sd3_reply", "Vendor replies to a customer (UC-2)", "Facebook replies are sent through the Graph API before they are stored, so a failed send is never shown as sent."),
            ("sd4_order", "Turn a chat into an order (UC-3)", "Stock is checked and lowered in one SQL statement, so two orders placed at the same moment cannot both take the last piece."),
            ("sd5_status", "Track order status and stock, then view the dashboard (UC-4, UC-5)", "Only allowed status changes are accepted; cancelled and returned orders restore stock exactly once; the dashboard is computed from current data.")]
    for i, (f, cap, note) in enumerate(seqs, 1):
        h2(doc, f"5.{i} {cap}")
        figure(doc, DIAG / f"{f}.png", f"Sequence diagram {i}: {cap}")
        text(doc, note)

    h1(doc, "6. Deployment Diagram")
    figure(doc, DIAG / "deployment.png", "Deployment diagram")
    text(doc, "Users open AIOOMS in a web browser on a PC or phone. The **frontend** (Next.js) is served by a Node.js server and can be "
              "hosted on Vercel. The browser calls the **application server**, where FastAPI runs on Uvicorn together with the SQLite database "
              "file and the uploads folder for product photos. For Facebook, an **ngrok** tunnel gives the backend a public HTTPS address: "
              "Meta sends webhook calls to it, and the backend calls the Graph API to send replies.")
    bullets(doc, ["**Development:** backend on http://127.0.0.1:8000 and frontend on http://localhost:3000 on one PC.",
                  "**Demo / production:** frontend on Vercel, backend on a server or PC behind ngrok; the API address is set with NEXT_PUBLIC_API_URL.",
                  "**Security:** HTTPS between all nodes outside the PC, JWT on every protected request, webhook signature check, secrets kept in .env (not in Git)."])

    h1(doc, "7. Conclusion")
    text(doc, "The design maps each of the five main features to a use case, the entities that store its data, and the sequence of calls "
              "that implements it. The same models were used to build and test the prototype described in the Phase 3 report.")
    return doc


# ---------- Phase 3 ----------
def phase3():
    doc = base("PBL - PHASE 3: IMPLEMENTATION AND DEMO", "PBL Phase 3")
    title(doc, "FINAL IMPLEMENTATION REPORT")
    para(doc, "AIOOMS - All-In-One Order Management System", bold=True, align="center", after=10)

    h1(doc, "1. Objective")
    text(doc, "To implement the design from Phase 2 and demonstrate a working prototype of AIOOMS that provides the five core features: "
              "unified inbox, reply from one screen, chat-to-order, order tracking with automatic stock, and the daily dashboard.")

    h1(doc, "2. Implementation Overview")
    text(doc, "AIOOMS is a web application with a **Next.js** frontend and a **FastAPI** backend that stores data in **SQLite**. "
              "The backend exposes a REST API protected with JWT; the frontend calls it from the browser. Facebook Messenger is connected "
              "through a webhook and the Graph Send API.")
    table(doc, [["Part", "Main files", "Responsibility"],
                ["Backend API", "backend/main.py", "All routes: auth, products, shop page, inbox, orders, dashboard, admin, uploads"],
                ["Data model", "backend/models.py, database.py", "Vendor, Product, Variant, Message, Order, ChannelAccount; database session"],
                ["Dashboard logic", "backend/analytics.py", "Daily figures in Pakistan time, cash to collect, low stock, per-product enquiries"],
                ["Admin logic", "backend/admin.py", "Platform totals and the shop list for the platform admin"],
                ["Facebook", "backend/meta.py", "Webhook verify/receive, Page check, Send API replies"],
                ["Frontend pages", "frontend/app/*", "Home, register, login, dashboard, products, inbox, orders, settings, shop page, admin"],
                ["API client", "frontend/lib/api.ts", "One place for all HTTP calls and error messages"],
                ["Tests", "backend/tests, testing/", "69 backend tests, 17 browser tests, report scripts"],
                ["Sample data", "sample_data/", "8 demo shops, 48 products, 53 customer messages, seed script"]],
          [1.5, 2.2, 3.3])

    h1(doc, "3. Core Features with Screenshots")
    S = SCREENS
    h2(doc, "3.1 Home, registration and login")
    figure(doc, S / "01_home.png", "Home page: what AIOOMS does, with Log in and Open your shop")
    figure(doc, S / "02_register.png", "Register: the shop link is previewed while the seller types the shop name")
    figure(doc, S / "03_login_error.png", "Log in: a wrong password shows a clear error message")
    h2(doc, "3.2 Feature 1: Unified multi-channel inbox")
    text(doc, "All customer messages from the shop page, Facebook and Instagram arrive in one list, one chat per customer, newest first. "
              "Each chat shows its channel and a red dot when it needs a reply. Filters show one channel or only the chats waiting for a reply.")
    figure(doc, S / "07_inbox_chat_and_order.png", "Inbox: chats from all channels, the open conversation and the New order panel")
    figure(doc, S / "08_inbox_needs_reply.png", "Inbox filtered to chats that still need a reply")
    h2(doc, "3.3 Feature 2: Reply from one screen")
    text(doc, "The seller types a reply (or picks a quick reply) and taps Send. Facebook replies are delivered through Messenger; "
              "shop-page customers read the reply under My chat on the shop page.")
    figure(doc, TESTING / "screenshots" / "E2E-09.png", "A reply sent from the inbox appears in the same chat")
    h2(doc, "3.4 Feature 3: Chat-to-order")
    text(doc, "The New order panel is filled in from the customer's message. The seller picks the variant, quantity and address; the panel "
              "shows the cash-on-delivery total and how the stock will change before the order is created.")
    figure(doc, TESTING / "screenshots" / "E2E-11.png", "The order created from the chat is listed on the Orders page as Pending")
    h2(doc, "3.5 Feature 4: Order tracking with automatic stock")
    text(doc, "Orders move through Pending, Confirmed, Dispatched and Delivered, or end as Returned or Cancelled. Only allowed next steps "
              "are offered. Stock drops when an order is created and comes back when it is cancelled or returned. Courier, tracking "
              "number and a printable delivery slip are available for dispatched orders.")
    figure(doc, S / "09_orders.png", "Orders: status filters, cash to collect, status changes, courier and tracking")
    h2(doc, "3.6 Feature 5: Daily dashboard (report)")
    figure(doc, S / "04_dashboard.png", "Dashboard: greeting with today's summary and the shop link")
    figure(doc, S / "04b_dashboard_full.png", "Full dashboard report: orders, cash to collect, chats waiting, low stock, top products, channels, recent orders", width=4.6)
    h2(doc, "3.7 Products, alerts and cautions")
    figure(doc, S / "05_products.png", "Products with stock per size/colour; low-stock items are flagged")
    figure(doc, S / "06_product_duplicate_caution.png", "Alert: a product with the same name is refused with guidance")
    figure(doc, S / "10_settings_csv_cautions.png", "CSV import lists what it merged, skipped or changed under Please check")
    figure(doc, S / "10b_settings_top.png", "Settings: shop link, channels (Facebook Page connection), import and account")
    h2(doc, "3.8 Public shop page (customer)")
    figure(doc, S / "11_public_shop.png", "Public shop page: products, prices and available sizes")
    figure(doc, S / "12_public_shop_message_sent.png", "Customer message sent from the shop page")
    h2(doc, "3.9 Platform admin")
    figure(doc, S / "13_admin_overview.png", "Platform overview: vendors, totals, orders by status, messages by channel")
    figure(doc, S / "14_admin_shops.png", "Shops and sellers: search, counts per shop, suspend or reactivate")

    h1(doc, "4. User Manual")
    h2(doc, "4.1 Requirements")
    bullets(doc, ["Windows 10/11, macOS or Linux", "Python 3.10 or newer", "Node.js 18 or newer", "Git, and Visual Studio Code (recommended)"])
    h2(doc, "4.2 Installation")
    steps = [("Get the code", "git clone https://github.com/WaseemAbbas5822/aiooms.git, then open the aiooms folder in VS Code (File > Open Folder)."),
             ("Backend packages", "In a terminal: cd backend, python -m venv venv, .\\venv\\Scripts\\python.exe -m pip install -r requirements.txt"),
             ("Frontend packages", "In a second terminal: cd frontend, npm install")]
    table(doc, [["Step", "What to do", "Command / action"]] + [[str(i), a, b] for i, (a, b) in enumerate(steps, 1)], [0.5, 1.6, 4.9])
    h2(doc, "4.3 Running the system")
    table(doc, [["Step", "What to do", "Command / action"],
                ["1", "Start the backend (terminal 1)", "cd backend, then .\\venv\\Scripts\\python.exe -m uvicorn main:app --reload. API at http://127.0.0.1:8000, docs at /docs"],
                ["2", "Start the frontend (terminal 2)", "cd frontend, then npm run dev (or npm run build then npm start on a PC with little memory)"],
                ["3", "Open the app", "http://localhost:3000 in a browser"],
                ["4", "Create the platform admin (once)", "cd backend, then .\\venv\\Scripts\\python.exe create_admin.py and enter an email and password"],
                ["5", "Optional demo data", "Start the backend with DATABASE_URL=sqlite:///D:/aiooms/sample_data/demo.db, then run python sample_data\\seed_demo.py"]],
          [0.5, 1.9, 4.6])
    h2(doc, "4.4 Using AIOOMS")
    bullets(doc, ["**Open a shop:** Register with your name, email, password (8+ characters) and shop name; you are taken straight to your dashboard.",
                  "**Add products:** Products > Add product: title, price, sizes/colours with stock, and a low-stock alert level; or import a CSV under Settings.",
                  "**Share your link:** copy /business/<your-shop> from the dashboard and post it on Instagram, Facebook or WhatsApp.",
                  "**Answer customers:** Inbox > open a chat > type a reply > Send.",
                  "**Create an order:** in the chat, fill the New order panel and tap Create order.",
                  "**Track orders:** Orders > Change status; add courier and tracking; Print slip.",
                  "**Connect Facebook (optional):** Settings > Channels > enter the Page ID and Page access token."])
    h2(doc, "4.5 Troubleshooting")
    table(doc, [["Problem", "Fix"],
                ["'venv\\Scripts\\python.exe is not recognized'", "Run the command from the backend folder (cd backend first)."],
                ["Frontend stops with 'memory allocation failed'", "Close other apps, or run npm run build then npm start (uses less memory)."],
                ["App shows no shops after restart", "Start the backend without DATABASE_URL to use your own aiooms.db."],
                ["Port 3000 or 8000 already in use", "Stop the other server (Ctrl+C in its terminal) and start again."]],
          [2.6, 4.4])

    h1(doc, "5. Validation: Test Cases and Sample Inputs/Outputs")
    backend = json.loads((TESTING / "backend_results.json").read_text())
    e2e = json.loads((TESTING / "e2e_results.json").read_text())
    front = json.loads((TESTING / "frontend_results.json").read_text())
    ok = lambda rs: sum(r["status"] == "Pass" for r in rs)  # noqa: E731
    text(doc, "The system was tested at three levels. Each backend test starts from an empty in-memory database; the browser tests drive "
              "the real application in Microsoft Edge against a throwaway database. Full results with a screenshot of every test are in the "
              "separate AIOOMS Test Report.")
    table(doc, [["Level", "Tool", "Tests", "Passed"],
                ["Backend unit and API tests", "pytest + FastAPI TestClient", str(len(backend)), str(ok(backend))],
                ["Frontend checks", "ESLint, Next.js build", str(len(front)), str(ok(front))],
                ["End-to-end browser tests", "Playwright + Microsoft Edge", str(len(e2e)), str(ok(e2e))],
                ["Total", "", str(len(backend) + len(front) + len(e2e)), str(ok(backend) + ok(front) + ok(e2e))]],
          [2.4, 2.4, 1.1, 1.1])
    h2(doc, "5.1 Selected test cases (inputs and outputs)")
    table(doc, [["ID", "Input", "Expected output", "Result"],
                ["E2E-04", "Register: name, email, password 'secret123', shop name", "Account created, seller taken to the dashboard", "Pass"],
                ["E2E-03", "Register with a 7-character password; then email 'user@shop'", "Form blocks the short password; readable server error", "Pass"],
                ["E2E-05", "Log in with a wrong password", "'Wrong email or password'", "Pass"],
                ["E2E-07", "Product 'Lawn Suit', PKR 2500, M / Blue, stock 10", "Product listed on Products page", "Pass"],
                ["E2E-08", "Shop page: Sara asks 'Is medium available in blue?'", "'Message sent' shown", "Pass"],
                ["E2E-09", "Vendor reply in Sara's chat", "Message and reply in the same chat", "Pass"],
                ["E2E-11", "Order from Sara's chat, quantity 2", "Order PKR 5,000 Pending; stock 10 > 8", "Pass"],
                ["E2E-12", "Change status to Confirmed", "Status Confirmed", "Pass"],
                ["E2E-13", "Open dashboard after the order", "Orders today 1, PKR 5,000 to collect", "Pass"],
                ["E2E-15", "Suspended vendor logs in", "'This account has been suspended'", "Pass"],
                ["TC-F4-05", "Order 3 pieces when stock is 2", "400 'Only 2 in stock', stock unchanged", "Pass"],
                ["TC-F4-08", "Delivered order returned, then cancel", "Stock restored once; second change refused", "Pass"],
                ["TC-AF-01", "8 orders at the same moment for 1 piece", "Exactly 1 created, 7 refused", "Pass"],
                ["TC-SN-02", "Add 'cotton  KURTA ' when 'Cotton Kurta' exists", "409 with guidance to edit the existing product", "Pass"],
                ["TC-SN-04", "Import sample CSV with similar names", "Similar names merged; cautions listed", "Pass"]],
          [0.9, 2.6, 2.7, 0.8])
    h2(doc, "5.2 Sample data run")
    text(doc, "A demo data set of 8 sellers, 48 products and 53 customer messages with look-alike names was loaded through the API. "
              "The system created 39 orders and returned 13 cautions to guide the sellers (similar shop names, duplicate products, "
              "repeated sizes, conflicting prices).")
    figure(doc, TESTING / "screenshots" / "CAUTION-0-seed-output.png", "Output of the sample data run (cautions marked with !)", width=5.6)
    figure(doc, TESTING / "screenshots" / "UT-00-full-run-2-coverage.png", "Backend test run summary with code coverage")
    h2(doc, "5.3 Response times")
    text(doc, "Measured on a student laptop (8 GB RAM) with the demo data, production build of the frontend (npm start). "
              "Password hashing was made lighter (bcrypt cost 12 to 10) and sign-up now logs the seller in directly.")
    table(doc, [["Action", "Before", "After"],
                ["Log-in request", "about 595 ms", "about 153 ms"],
                ["Sign-up request", "about 668 ms", "about 243 ms"],
                ["Log in > dashboard numbers shown", "891 ms", "413 ms"],
                ["Sign up > seller working", "685 ms, then log in again", "488 ms, straight to dashboard"],
                ["Inbox / orders / dashboard data (API)", "15-30 ms", "15-30 ms"],
                ["Opening a page (products, orders, settings, shop)", "150-450 ms", "150-450 ms"]],
          [3.2, 1.9, 1.9])

    h1(doc, "6. Demonstration Plan")
    bullets(doc, ["Register a new shop and show the shop link.",
                  "Add a product with sizes and stock.",
                  "Open the shop page as a customer and send a question.",
                  "Answer it from the inbox (UC-1, UC-2) and simulate a Facebook message.",
                  "Turn the chat into an order and show the stock change (UC-3).",
                  "Confirm, dispatch and deliver the order; cancel another to show stock coming back (UC-4).",
                  "Show the dashboard figures (UC-5), then log in as admin and suspend the demo shop."])

    h1(doc, "7. Conclusion")
    text(doc, "All five core features are implemented and working. They are covered by "
              f"{len(backend) + len(front) + len(e2e)} automated tests that all pass, and they were demonstrated on realistic sample data. "
              "Planned next steps are live Instagram messaging, Meta App Review for public Facebook use, and order export.")
    return doc


if __name__ == "__main__":
    for name, build in (("AIOOMS_PBL_Phase2_Analysis_and_Design.docx", phase2), ("AIOOMS_PBL_Phase3_Implementation.docx", phase3)):
        FIG["n"] = 0
        build().save(HERE / name)
        print("saved", HERE / name)
