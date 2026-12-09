"""Draws the UML diagrams for the PBL Phase 2 report as SVG and renders them to PNG with Edge (Playwright).

Run from the project root:  backend\\venv\\Scripts\\python.exe docs\\pbl\\diagrams.py
Output: docs/pbl/diagrams/*.png
"""
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent / "diagrams"
INK, FILL, SOFT, ACCENT = "#1f2937", "#ffffff", "#f3f6fb", "#2f4f8f"
FONT = "font-family='Arial, Helvetica, sans-serif'"


def text(x, y, s, size=13, anchor="middle", weight="normal", style="normal", color=INK):
    return (f"<text x='{x}' y='{y}' {FONT} font-size='{size}' text-anchor='{anchor}' font-weight='{weight}' "
            f"font-style='{style}' fill='{color}'>{escape(s)}</text>")


def line(x1, y1, x2, y2, dash=False, arrow=None, width=1.3):
    d = " stroke-dasharray='6 4'" if dash else ""
    m = f" marker-end='url(#{arrow})'" if arrow else ""
    return f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{INK}' stroke-width='{width}'{d}{m}/>"


def poly(points, dash=False, arrow=None, start=None):
    d = " stroke-dasharray='6 4'" if dash else ""
    m = (f" marker-end='url(#{arrow})'" if arrow else "") + (f" marker-start='url(#{start})'" if start else "")
    pts = " ".join(f"{x},{y}" for x, y in points)
    return f"<polyline points='{pts}' fill='none' stroke='{INK}' stroke-width='1.3'{d}{m}/>"


DEFS = f"""<defs>
<marker id='open' markerWidth='12' markerHeight='12' refX='10' refY='5' orient='auto'><path d='M0,0 L10,5 L0,10' fill='none' stroke='{INK}' stroke-width='1.3'/></marker>
<marker id='solid' markerWidth='12' markerHeight='12' refX='10' refY='5' orient='auto'><path d='M0,0 L10,5 L0,10 z' fill='{INK}'/></marker>
<marker id='diamond' markerWidth='16' markerHeight='10' refX='1' refY='5' orient='auto'><path d='M1,5 L8,1 L15,5 L8,9 z' fill='{INK}'/></marker>
<marker id='odiamond' markerWidth='16' markerHeight='10' refX='1' refY='5' orient='auto'><path d='M1,5 L8,1 L15,5 L8,9 z' fill='#fff' stroke='{INK}'/></marker>
</defs>"""


def svg(w, h, body, title):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>{DEFS}"
            f"<rect width='{w}' height='{h}' fill='#fff'/>{text(w / 2, 26, title, 16, weight='bold')}{body}</svg>")


def actor(x, y, name, sub=""):
    s = [f"<circle cx='{x}' cy='{y - 34}' r='11' fill='{FILL}' stroke='{INK}' stroke-width='1.5'/>",
         line(x, y - 23, x, y + 8, width=1.5), line(x - 18, y - 12, x + 18, y - 12, width=1.5),
         line(x, y + 8, x - 15, y + 32, width=1.5), line(x, y + 8, x + 15, y + 32, width=1.5),
         text(x, y + 52, name, 13, weight="bold")]
    if sub:
        s.append(text(x, y + 68, sub, 11, style="italic"))
    return "".join(s)


def ellipse(cx, cy, rx, label, ry=24, fill=FILL):
    return (f"<ellipse cx='{cx}' cy='{cy}' rx='{rx}' ry='{ry}' fill='{fill}' stroke='{INK}' stroke-width='1.4'/>"
            + text(cx, cy + 5, label, 13))


# ---------- Use case ----------
def use_case():
    cx, rx = 560, 190
    ucs = [("Register / Log in", 115), ("UC-1  Receive messages in one inbox", 175), ("UC-2  Reply to a customer", 235),
           ("UC-3  Turn a chat into an order", 295), ("UC-4  Track order status and stock", 355),
           ("UC-5  View the daily dashboard", 415), ("Manage products and stock", 475),
           ("Browse shop and message seller", 615), ("Suspend / reactivate a vendor", 675),
           ("View platform overview", 735)]
    b = [f"<rect x='330' y='45' width='460' height='730' rx='10' fill='{SOFT}' stroke='{INK}' stroke-width='1.5'/>",
         text(560, 70, "AIOOMS - All-In-One Order Management System", 13, weight="bold")]
    for label, y in ucs:
        main = label.startswith("UC-")
        b.append(ellipse(cx, y, rx, label, fill="#e8eefc" if main else FILL))
    b.append(ellipse(cx + 40, 545, 150, "Import products from CSV"))
    b.append(line(cx + 40, 521, cx + 10, 499, dash=True, arrow="open"))
    b.append(text(cx + 115, 515, "«extend»", 11, style="italic"))
    vx, vy, kx, ky, fx, fy, ax, ay = 110, 300, 110, 620, 1010, 220, 1010, 640
    for i in (0, 1, 2, 3, 4, 5, 6):
        b.append(line(vx + 20, vy - 12, cx - rx, ucs[i][1]))
    b.append(line(kx + 20, ky - 12, cx - rx, 615))
    for y in (175, 235):
        b.append(line(cx + rx, y, fx - 22, fy - 12))
    for y in (115, 675, 735):
        b.append(line(cx + rx, y, ax - 22, ay - 12))
    b += [actor(vx, vy, "Vendor", "(seller)"), actor(kx, ky, "Customer"),
          actor(fx, fy, "Facebook", "«external system»"), actor(ax, ay, "Platform Admin")]
    return svg(1120, 800, "".join(b), "Main Use Case Diagram")


# ---------- Class diagrams ----------
def klass(x, y, w, name, attrs, ops=(), stereo=""):
    lh, h_name = 18, 30 + (14 if stereo else 0)
    h_attr = max(1, len(attrs)) * lh + 10
    h_ops = len(ops) * lh + 10 if ops else 12
    h = h_name + h_attr + h_ops
    s = [f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{FILL}' stroke='{INK}' stroke-width='1.5'/>",
         f"<rect x='{x}' y='{y}' width='{w}' height='{h_name}' fill='#e8eefc' stroke='{INK}' stroke-width='1.5'/>"]
    if stereo:
        s.append(text(x + w / 2, y + 16, f"«{stereo}»", 11, style="italic"))
    s.append(text(x + w / 2, y + h_name - 10, name, 14, weight="bold"))
    s.append(line(x, y + h_name + h_attr, x + w, y + h_name + h_attr))
    for i, a in enumerate(attrs):
        s.append(text(x + 8, y + h_name + 18 + i * lh, a, 12, anchor="start"))
    for i, o in enumerate(ops):
        s.append(text(x + 8, y + h_name + h_attr + 18 + i * lh, o, 12, anchor="start"))
    return "".join(s), h


def class_domain():
    b = []
    vendor, vh = klass(400, 50, 270, "Vendor", ["- id : int", "- name : str", "- email : str {unique}", "- password_hash : str",
                                               "- shop_name : str", "- shop_slug : str {unique}", "- role : str (vendor | admin)",
                                               "- is_active : bool", "- token_version : int", "- created_at : datetime"])
    chan, _ = klass(40, 50, 250, "ChannelAccount", ["- id : int", "- vendor_id : int", "- channel : str", "- page_id : str {unique}",
                                                   "- access_token : str"])
    product, ph = klass(40, 420, 260, "Product", ["- id : int", "- vendor_id : int", "- title : str", "- description : str",
                                                 "- price : float", "- image_url : str", "- low_stock_level : int"])
    variant, _ = klass(40, 690, 260, "Variant", ["- id : int", "- product_id : int", "- size : str", "- colour : str", "- stock : int"])
    message, mh = klass(400, 420, 270, "Message", ["- id : int", "- vendor_id : int", "- product_id : int [0..1]",
                                                  "- customer_name : str", "- customer_contact : str",
                                                  "- channel : str (shop | facebook | instagram)", "- direction : str (in | out)",
                                                  "- text : str", "- page_id : str", "- chat_token : str", "- mid : str {unique}",
                                                  "- created_at : datetime"])
    order, oh = klass(780, 50, 300, "Order", ["- id : int", "- vendor_id : int", "- message_id : int [0..1]", "- variant_id : int",
                                            "- product_id : int", "- customer_name : str", "- customer_contact : str", "- address : str",
                                            "- product_title : str", "- variant_label : str", "- quantity : int", "- unit_price : float",
                                            "- status : str", "- courier : str", "- tracking_number : str", "- stock_restored : bool",
                                            "- created_at : datetime"], ["+ total() : float  // unit_price x quantity"])
    b += [vendor, chan, product, variant, message, order]
    # Vendor - ChannelAccount
    b.append(poly([(400, 120), (290, 120)], start="odiamond")); b += [text(385, 112, "1", 12), text(305, 112, "0..*", 12)]
    # Vendor - Product
    vb = 50 + vh
    b.append(poly([(470, vb), (470, 330), (170, 330), (170, 420)], start="odiamond"))
    b += [text(482, vb + 18, "1", 12), text(190, 412, "0..*", 12), text(320, 322, "sells", 12, style="italic")]
    # Product - Variant (composition)
    b.append(poly([(170, 420 + ph), (170, 690)], start="diamond")); b += [text(185, 420 + ph + 18, "1", 12), text(190, 682, "1..*", 12)]
    # Vendor - Message
    b.append(poly([(560, vb), (560, 420)], start="odiamond")); b += [text(572, vb + 18, "1", 12), text(580, 412, "0..*", 12),
                                                                  text(600, 340, "receives", 12, style="italic")]
    # Message - Product
    b.append(poly([(400, 560), (300, 560)], arrow="open")); b += [text(385, 552, "0..*", 12), text(312, 552, "0..1", 12),
                                                              text(350, 578, "asks about", 11, style="italic")]
    # Vendor - Order
    b.append(poly([(670, 120), (780, 120)], start="odiamond")); b += [text(685, 112, "1", 12), text(760, 112, "0..*", 12)]
    # Order - Message
    ob = 50 + oh
    b.append(poly([(930, ob), (930, 520), (670, 520)], arrow="open"))
    b += [text(948, ob + 18, "0..*", 12), text(690, 512, "0..1", 12), text(840, 538, "created from", 11, style="italic")]
    # Order - Variant
    b.append(poly([(1000, ob), (1000, 760), (300, 760)], arrow="open"))
    b += [text(1018, ob + 18, "0..*", 12), text(318, 752, "1", 12), text(700, 778, "takes stock from", 11, style="italic")]
    return svg(1120, 860, "".join(b), "Class Diagram 1: Domain model (SQLAlchemy entities in models.py)")


def class_components():
    b = []
    boxes = [
        (30, 50, 330, "LoginPage / RegisterPage", ["- form : {email, password, ...}", "- error : str"],
         ["+ onSubmit()"], "Next.js page"),
        (30, 230, 330, "InboxPage", ["- threads : Thread[]", "- selectedKey : str", "- orderDraft : OrderDraft"],
         ["+ load()  // every 5 s", "+ sendReply()", "+ createOrder()"], "Next.js page"),
        (30, 450, 330, "DashboardPage / OrdersPage / ProductsPage", ["- data : Summary | Order[] | Product[]"],
         ["+ load()", "+ setOrderStatus(id, status)"], "Next.js page"),
        (430, 180, 300, "api.ts (API client)", ["- API_URL : str", "- token : localStorage"],
         ["+ loginVendor(email, password)", "+ registerVendor(data)", "+ listMessages() / replyMessage()",
          "+ createOrder(data)", "+ setOrderStatus(id, s)", "+ getDashboard()", "- authFetch(path, options)"], "TypeScript module"),
        (800, 50, 300, "main.py (FastAPI routes)", ["- app : FastAPI", "- TRANSITIONS : dict"],
         ["+ register() / login()", "+ create_product() / import_products()", "+ customer_message()",
          "+ reply_message()", "+ create_order()", "+ update_order_status()", "+ dashboard_summary()",
          "- current_vendor(token) : Vendor", "- current_admin() : Vendor", "- rate_limit(request)"], "FastAPI"),
        (800, 400, 300, "analytics.py", [], ["+ build_dashboard(db, vendor)", "+ summarize(vendor, products, orders, messages)"],
         "service"),
        (800, 530, 300, "admin.py", [], ["+ build_overview(db)", "+ build_vendor_rows(db, search)", "+ summarize_platform(...)"],
         "service"),
        (430, 520, 300, "meta.py (Facebook Messenger)", ["- GRAPH : str"],
         ["+ verify(request)", "+ receive(request, db)", "+ check_page(page_id, token)", "+ send_facebook_reply(db, ...)"],
         "integration"),
        (800, 700, 300, "database.py", ["- engine", "- SessionLocal"], ["+ get_db() : Session"], "data access"),
    ]
    for x, y, w, n, a, o, s in boxes:
        b.append(klass(x, y, w, n, a, o, s)[0])
    dep = lambda pts, label, lx, ly: [poly(pts, dash=True, arrow="open"), text(lx, ly, label, 11, style="italic")]  # noqa: E731
    b += dep([(360, 140), (430, 230)], "«use»", 405, 175)
    b += dep([(360, 330), (430, 330)], "«use»", 395, 322)
    b += dep([(360, 520), (430, 420)], "«use»", 400, 480)
    b += dep([(730, 260), (800, 260)], "REST + JWT", 765, 252)
    b += dep([(950, 330), (950, 400)], "«call»", 985, 370)
    b += dep([(1100, 300), (1125, 300), (1125, 580), (1100, 580)], "«call»", 1125, 440)
    b += dep([(1125, 580), (1125, 755), (1100, 755)], "«use»", 1125, 670)
    b += dep([(800, 310), (765, 310), (765, 580), (730, 580)], "«call»", 765, 450)
    return svg(1160, 840, "".join(b), "Class Diagram 2: Key system components (frontend and backend)")


# ---------- Sequence diagrams ----------
def sequence(title, parts, steps, width=1120):
    """parts: [(name, kind)]; steps: ('msg', a, b, text) | ('ret', a, b, text) | ('self', a, text)
    | ('alt', guard) | ('else', guard) | ('end',) | ('note', a, text)"""
    gap = (width - 120) / (len(parts) - 1)
    xs = {name: 60 + i * gap for i, (name, _) in enumerate(parts)}
    y, body, frames = 110, [], []
    for s in steps:
        if s[0] in ("msg", "ret"):
            _, a, b2, t = s
            body.append(line(xs[a], y, xs[b2], y, dash=s[0] == "ret", arrow="solid" if s[0] == "msg" else "open"))
            body.append(text((xs[a] + xs[b2]) / 2, y - 6, t, 12))
            y += 38
        elif s[0] == "self":
            _, a, t = s
            x = xs[a]
            body.append(poly([(x, y - 6), (x + 36, y - 6), (x + 36, y + 12), (x + 2, y + 12)], arrow="solid"))
            body.append(text(x + 44, y + 8, t, 12, anchor="start"))
            y += 40
        elif s[0] == "note":
            _, a, t = s
            body.append(f"<rect x='{xs[a] + 12}' y='{y - 14}' width='{9 * len(t) + 16}' height='24' fill='#fff8dc' stroke='{INK}'/>")
            body.append(text(xs[a] + 20, y + 3, t, 12, anchor="start"))
            y += 36
        elif s[0] == "alt":
            frames.append([y, [(y, s[1])]])
            y += 50
        elif s[0] == "else":
            frames[-1][1].append((y, s[1]))
            y += 44
        elif s[0] == "end":
            top, guards = frames.pop()
            x0, x1 = 30, width - 30
            body.append(f"<rect x='{x0}' y='{top - 4}' width='{x1 - x0}' height='{y - top + 2}' fill='none' stroke='{ACCENT}' stroke-width='1.3'/>")
            body.append(f"<path d='M{x0},{top - 4} h44 v16 l-8,8 h-36 z' fill='#e8eefc' stroke='{ACCENT}'/>")
            body.append(text(x0 + 20, top + 12, "alt", 12, weight="bold"))
            for i, (gy, g) in enumerate(guards):
                if i:
                    body.append(f"<line x1='{x0}' y1='{gy - 8}' x2='{x1}' y2='{gy - 8}' stroke='{ACCENT}' stroke-dasharray='6 4'/>")
                body.append(text(x0 + (60 if i == 0 else 12), gy + 10, f"[{g}]", 12, anchor="start", weight="bold", color=ACCENT))
            y += 30
    height = y + 30
    head = []
    for name, kind in parts:
        x = xs[name]
        head.append(f"<line x1='{x}' y1='70' x2='{x}' y2='{height - 15}' stroke='#9ca3af' stroke-dasharray='5 5'/>")
        if kind == "actor":
            head.append(f"<circle cx='{x}' cy='44' r='8' fill='#fff' stroke='{INK}' stroke-width='1.4'/>"
                        + line(x, 52, x, 62) + line(x - 10, 56, x + 10, 56) + text(x, 80, name, 12, weight="bold"))
        else:
            w = max(110, 8 * len(name) + 20)
            head.append(f"<rect x='{x - w / 2}' y='42' width='{w}' height='30' fill='#e8eefc' stroke='{INK}' stroke-width='1.4'/>"
                        + text(x, 62, name, 12, weight="bold"))
    return svg(width, height, "".join(head) + "".join(body), title)


SEQUENCES = {
    "sd1_login": ("Sequence Diagram 1: Vendor logs in",
                  [("Vendor", "actor"), ("LoginPage", "obj"), ("api.ts", "obj"), ("FastAPI /auth/login", "obj"), ("SQLite DB", "obj")],
                  [("msg", "Vendor", "LoginPage", "enter email + password, click Log in"),
                   ("msg", "LoginPage", "api.ts", "loginVendor(email, password)"),
                   ("msg", "api.ts", "FastAPI /auth/login", "POST /auth/login (form data)"),
                   ("msg", "FastAPI /auth/login", "SQLite DB", "SELECT vendor WHERE email"),
                   ("ret", "SQLite DB", "FastAPI /auth/login", "vendor row"),
                   ("self", "FastAPI /auth/login", "verify_password() with bcrypt"),
                   ("alt", "password correct and account active"),
                   ("self", "FastAPI /auth/login", "make_token(vendor)  // JWT, 24 h"),
                   ("ret", "FastAPI /auth/login", "api.ts", "200 {access_token}"),
                   ("self", "api.ts", "localStorage.setItem('token')"),
                   ("ret", "api.ts", "LoginPage", "ok"),
                   ("ret", "LoginPage", "Vendor", "redirect to /dashboard"),
                   ("else", "wrong password / suspended"),
                   ("ret", "FastAPI /auth/login", "api.ts", "401 or 403 {detail}"),
                   ("ret", "LoginPage", "Vendor", "show error message"),
                   ("end",)]),
    "sd2_message": ("Sequence Diagram 2: Customer message reaches the unified inbox (UC-1)",
                    [("Customer", "actor"), ("ShopPage", "obj"), ("FastAPI", "obj"), ("Facebook", "obj"), ("SQLite DB", "obj"),
                     ("InboxPage", "obj")],
                    [("alt", "customer writes on the shop page"),
                     ("msg", "Customer", "ShopPage", "Ask about this > name, message, Send"),
                     ("msg", "ShopPage", "FastAPI", "POST /shops/{slug}/messages"),
                     ("self", "FastAPI", "rate_limit(request)  // 10 per minute"),
                     ("msg", "FastAPI", "SQLite DB", "INSERT Message(channel='shop')"),
                     ("ret", "FastAPI", "ShopPage", "201 sent"),
                     ("else", "customer writes on Facebook Messenger"),
                     ("msg", "Facebook", "FastAPI", "POST /webhook/meta (signed)"),
                     ("self", "FastAPI", "check signature, skip repeated mid"),
                     ("msg", "FastAPI", "SQLite DB", "INSERT Message(channel='facebook')"),
                     ("ret", "FastAPI", "Facebook", "200 ok"),
                     ("end",),
                     ("msg", "InboxPage", "FastAPI", "GET /messages  // every 5 seconds"),
                     ("msg", "FastAPI", "SQLite DB", "SELECT messages of this vendor"),
                     ("ret", "FastAPI", "InboxPage", "messages, grouped into one chat per customer")]),
    "sd3_reply": ("Sequence Diagram 3: Vendor replies to a customer (UC-2)",
                  [("Vendor", "actor"), ("InboxPage", "obj"), ("FastAPI", "obj"), ("meta.py", "obj"), ("Graph API", "obj"), ("SQLite DB", "obj")],
                  [("msg", "Vendor", "InboxPage", "open chat, type reply, Send"),
                   ("msg", "InboxPage", "FastAPI", "POST /messages/{id}/reply {text}"),
                   ("self", "FastAPI", "current_vendor(token), check owner"),
                   ("alt", "chat came from Facebook"),
                   ("msg", "FastAPI", "meta.py", "send_facebook_reply(page, psid, text)"),
                   ("msg", "meta.py", "Graph API", "POST /me/messages"),
                   ("ret", "Graph API", "meta.py", "200 delivered"),
                   ("else", "shop page or Instagram (demo)"),
                   ("note", "FastAPI", "stored only; customer reads it in My chat"),
                   ("end",),
                   ("msg", "FastAPI", "SQLite DB", "INSERT Message(direction='out')"),
                   ("ret", "FastAPI", "InboxPage", "201 message"),
                   ("ret", "InboxPage", "Vendor", "reply shown in the chat")]),
    "sd4_order": ("Sequence Diagram 4: Turn a chat into an order (UC-3)",
                  [("Vendor", "actor"), ("InboxPage", "obj"), ("api.ts", "obj"), ("FastAPI /orders", "obj"), ("SQLite DB", "obj")],
                  [("msg", "Vendor", "InboxPage", "pick message, variant, quantity, address"),
                   ("msg", "InboxPage", "api.ts", "createOrder(message_id, variant_id, qty)"),
                   ("msg", "api.ts", "FastAPI /orders", "POST /orders + JWT"),
                   ("self", "FastAPI /orders", "check message and variant belong to vendor"),
                   ("msg", "FastAPI /orders", "SQLite DB", "UPDATE variant SET stock = stock - qty WHERE stock >= qty"),
                   ("alt", "1 row updated (enough stock)"),
                   ("msg", "FastAPI /orders", "SQLite DB", "INSERT Order(status='Pending')"),
                   ("ret", "FastAPI /orders", "api.ts", "201 order"),
                   ("ret", "InboxPage", "Vendor", "go to Orders page"),
                   ("else", "0 rows updated"),
                   ("ret", "FastAPI /orders", "api.ts", "400 Only N in stock"),
                   ("ret", "InboxPage", "Vendor", "show message"),
                   ("end",)]),
    "sd5_status": ("Sequence Diagram 5: Track order status and stock, then view dashboard (UC-4, UC-5)",
                   [("Vendor", "actor"), ("OrdersPage", "obj"), ("FastAPI", "obj"), ("analytics.py", "obj"), ("SQLite DB", "obj"),
                    ("DashboardPage", "obj")],
                   [("msg", "Vendor", "OrdersPage", "choose new status"),
                    ("msg", "OrdersPage", "FastAPI", "PATCH /orders/{id}/status"),
                    ("self", "FastAPI", "check TRANSITIONS[current]"),
                    ("alt", "new status is Cancelled or Returned"),
                    ("msg", "FastAPI", "SQLite DB", "claim stock_restored, stock = stock + qty"),
                    ("else", "Confirmed / Dispatched / Delivered"),
                    ("note", "FastAPI", "stock unchanged"),
                    ("end",),
                    ("msg", "FastAPI", "SQLite DB", "UPDATE order.status"),
                    ("ret", "FastAPI", "OrdersPage", "200 order"),
                    ("msg", "DashboardPage", "FastAPI", "GET /dashboard/summary"),
                    ("msg", "FastAPI", "analytics.py", "build_dashboard(db, vendor)"),
                    ("msg", "analytics.py", "SQLite DB", "SELECT products, orders, messages"),
                    ("self", "analytics.py", "summarize(): today in Pakistan time, COD, low stock"),
                    ("ret", "analytics.py", "FastAPI", "summary"),
                    ("ret", "FastAPI", "DashboardPage", "200 summary JSON")]),
}


# ---------- Deployment ----------
def node(x, y, w, h, title, stereo, inner=()):
    d = 14
    s = [f"<path d='M{x},{y} l{d},{-d} h{w} v{h} l{-d},{d}' fill='#dfe6f3' stroke='{INK}' stroke-width='1.4'/>",
         f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{SOFT}' stroke='{INK}' stroke-width='1.4'/>",
         line(x + w, y, x + w + d, y - d), text(x + w / 2, y + 20, f"«{stereo}»", 11, style="italic"),
         text(x + w / 2, y + 38, title, 13, weight="bold")]
    for i, (name, kind) in enumerate(inner):
        iy = y + 54 + i * 50
        s.append(f"<rect x='{x + 16}' y='{iy}' width='{w - 32}' height='40' fill='#fff' stroke='{INK}'/>")
        s.append(text(x + w / 2, iy + 16, f"«{kind}»", 10, style="italic"))
        s.append(text(x + w / 2, iy + 32, name, 12))
    return "".join(s)


def deployment():
    b = [node(30, 120, 250, 230, "Client device (PC / phone)", "device",
              [("Web browser", "execution env"), ("Vendor / Customer / Admin UI", "artifact"), ("JWT in localStorage", "artifact")]),
         node(390, 120, 300, 180, "Frontend server", "Node.js / Vercel",
              [("Next.js 16 app (React 19)", "artifact"), ("static pages + JS bundle", "artifact")]),
         node(390, 420, 300, 300, "Application server", "Python 3 + Uvicorn",
              [("FastAPI backend (main.py)", "artifact"), ("analytics.py, admin.py, meta.py", "artifact"),
               ("uploads/ (product photos)", "folder"), ("aiooms.db (SQLite)", "database")]),
         node(820, 420, 260, 130, "ngrok tunnel", "external service", [("public HTTPS URL", "artifact")]),
         node(820, 120, 260, 180, "Meta platform", "external system",
              [("Messenger webhook", "service"), ("Graph API (Send API)", "service")])]
    b += [line(280, 210, 390, 210), text(335, 200, "HTTPS", 12),
          line(280, 300, 390, 470), text(328, 400, "REST / JSON + JWT", 12, anchor="end"),
          line(950, 300, 950, 420), text(960, 370, "webhook POST", 12, anchor="start"),
          line(820, 500, 690, 500), text(757, 488, "HTTPS > :8000", 11),
          line(690, 470, 840, 300), text(780, 395, "Send API (HTTPS)", 11, anchor="start")]
    return svg(1120, 760, "".join(b), "Deployment Diagram")


def main():
    OUT.mkdir(exist_ok=True)
    pages = {"usecase": use_case(), "class_domain": class_domain(), "class_components": class_components(),
             "deployment": deployment()}
    pages.update({k: sequence(*v) for k, v in SEQUENCES.items()})
    with sync_playwright() as p:
        page = p.chromium.launch(channel="msedge").new_page(device_scale_factor=2)
        for name, s in pages.items():
            page.set_content(f"<html><body style='margin:0'>{s}</body></html>")
            page.locator("svg").screenshot(path=str(OUT / f"{name}.png"))
            print("saved", name)


if __name__ == "__main__":
    main()
