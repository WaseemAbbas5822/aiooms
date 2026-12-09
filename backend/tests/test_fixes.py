"""Regression tests for fixes made after the proposal review."""
import main
from test_dashboard import add_message, add_product, client, signup  # noqa: F401


def test_cancel_restores_stock_after_product_edit(client):
    h = signup(client, "a@test.com", "Shop A")
    p = add_product(client, h, price=100, stocks=(3,))
    m = add_message(client, h, p["id"])
    order = client.post("/orders", headers=h, json={
        "message_id": m["id"], "variant_id": p["variants"][0]["id"], "quantity": 2}).json()
    # edit the product the way the UI does: send variants back with their ids
    cur = client.get("/products", headers=h).json()[0]
    client.put(f"/products/{p['id']}", headers=h, json={**cur, "title": "Renamed"})
    client.patch(f"/orders/{order['id']}/status", headers=h, json={"status": "Cancelled"})
    assert client.get("/products", headers=h).json()[0]["variants"][0]["stock"] == 3


def test_vendor_cannot_take_over_another_facebook_page(client):
    a = signup(client, "a@test.com", "Shop A")
    b = signup(client, "b@test.com", "Shop B")
    body = {"page_id": "123", "access_token": "t"}
    main.meta.check_page = lambda page_id, token: None  # skip the real call to Facebook
    assert client.post("/channels/facebook", headers=a, json=body).status_code == 201
    assert client.post("/channels/facebook", headers=b, json=body).status_code == 409
    assert client.post("/channels/facebook", headers=a, json=body).status_code == 201


def _order(client, h, qty=1):
    p = add_product(client, h, price=100, stocks=(5,))
    m = add_message(client, h, p["id"])
    r = client.post("/orders", headers=h, json={
        "message_id": m["id"], "variant_id": p["variants"][0]["id"], "quantity": qty,
        "phone": "0300", "address": "House 1, Lahore"})
    return p, r.json()


def test_order_keeps_phone_and_address(client):
    h = signup(client, "a@test.com", "Shop A")
    _, o = _order(client, h)
    assert (o["customer_contact"], o["address"]) == ("0300", "House 1, Lahore")


def test_status_must_follow_the_flow(client):
    h = signup(client, "a@test.com", "Shop A")
    _, o = _order(client, h)
    url = f"/orders/{o['id']}/status"
    assert client.patch(url, headers=h, json={"status": "Delivered"}).status_code == 400
    for st in ("Confirmed", "Dispatched", "Delivered"):
        assert client.patch(url, headers=h, json={"status": st}).status_code == 200
    assert client.patch(url, headers=h, json={"status": "Pending"}).status_code == 400


def test_order_from_message_with_no_product(client):
    h = signup(client, "a@test.com", "Shop A")
    p = add_product(client, h, stocks=(5,))
    m = add_message(client, h, None)  # e.g. a real Facebook chat
    r = client.post("/orders", headers=h, json={
        "message_id": m["id"], "variant_id": p["variants"][0]["id"], "quantity": 1})
    assert r.status_code == 201


def test_stats_survive_product_rename(client):
    h = signup(client, "a@test.com", "Shop A")
    p, _ = _order(client, h)
    cur = client.get("/products", headers=h).json()[0]
    client.put(f"/products/{p['id']}", headers=h, json={**cur, "title": "New name"})
    perf = client.get("/dashboard/summary", headers=h).json()["products_performance"]
    assert perf == [{"title": "New name", "enquiries": 1, "orders": 1}]


def test_customer_reads_vendor_reply_with_chat_token(client):
    h = signup(client, "a@test.com", "Shop A")
    slug = client.get("/auth/me", headers=h).json()["shop_slug"]
    tok = "t" * 20
    client.post(f"/shops/{slug}/messages", json={"customer_name": "Ali", "text": "hi", "chat_token": tok})
    client.post(f"/shops/{slug}/messages", json={"customer_name": "Ali", "text": "hello", "chat_token": "u" * 20})
    mid = client.get("/messages", headers=h).json()[-1]["id"]
    client.post(f"/messages/{mid}/reply", headers=h, json={"text": "yes available"})
    chat = client.get(f"/shops/{slug}/chat/{tok}").json()
    assert [m["text"] for m in chat] == ["hi", "yes available"]
    assert client.get(f"/shops/{slug}/chat/short").status_code == 404
    threads = {m["thread"] for m in client.get("/messages", headers=h).json()}
    assert threads == {tok, "u" * 20}  # two customers named Ali stay separate


def test_public_message_rate_limited(client):
    h = signup(client, "a@test.com", "Shop A")
    slug = client.get("/auth/me", headers=h).json()["shop_slug"]
    main._hits.clear()
    codes = [client.post(f"/shops/{slug}/messages", json={"customer_name": "x", "text": "y"}).status_code
             for _ in range(12)]
    main._hits.clear()
    assert codes[:10] == [201] * 10 and codes[10] == 429


def test_product_needs_a_variant(client):
    h = signup(client, "a@test.com", "Shop A")
    assert client.post("/products", headers=h, json={"title": "x", "price": 1, "variants": []}).status_code == 422


def test_tracking_profile_and_password(client):
    h = signup(client, "a@test.com", "Shop A")
    _, o = _order(client, h)
    r = client.patch(f"/orders/{o['id']}/tracking", headers=h, json={"courier": "TCS", "tracking_number": "123"})
    assert (r.json()["courier"], r.json()["tracking_number"]) == ("TCS", "123")
    other = signup(client, "b@test.com", "Shop B")
    assert client.patch(f"/orders/{o['id']}/tracking", headers=other, json={}).status_code == 404

    assert client.patch("/auth/me", headers=h, json={"name": "New", "shop_name": "Better Shop"}).status_code == 200
    me = client.get("/auth/me", headers=h).json()
    assert (me["name"], me["shop_name"], me["shop_slug"]) == ("New", "Better Shop", "shop-a")

    assert client.post("/auth/password", headers=h, json={"current": "wrong", "new": "newpass123"}).status_code == 400
    assert client.post("/auth/password", headers=h, json={"current": "secret123", "new": "newpass123"}).status_code == 200
    ok = client.post("/auth/login", data={"username": "a@test.com", "password": "newpass123"})
    assert ok.status_code == 200


def test_csv_import_groups_rows_into_products(client):
    h = signup(client, "a@test.com", "Shop A")
    csv_text = "title,price,size,colour,stock\nSuit,4500,M,Blue,2\nSuit,4500,L,Blue,5\nShawl,900,,Grey,3\n"
    r = client.post("/products/import", headers=h, files={"file": ("p.csv", csv_text.encode(), "text/csv")})
    assert r.json() == {"imported": 2, "warnings": []}
    prods = {p["title"]: p for p in client.get("/products", headers=h).json()}
    assert len(prods["Suit"]["variants"]) == 2 and prods["Shawl"]["price"] == 900
    bad = client.post("/products/import", headers=h, files={"file": ("p.csv", b"title,price\nX,abc\n", "text/csv")})
    assert bad.status_code == 400


def test_facebook_attachment_is_shown_with_its_link(client, monkeypatch):
    import hashlib, hmac, json
    import meta, models
    from test_dashboard import TestingSession
    h = signup(client, "a@test.com", "Shop A")
    db = TestingSession()
    db.add(models.ChannelAccount(vendor_id=client.get("/auth/me", headers=h).json()["id"], page_id="9", access_token="t"))
    db.commit()
    db.close()
    monkeypatch.setattr(meta, "_secret", lambda: "s")

    async def name(psid, token):
        return "Bob"

    monkeypatch.setattr(meta, "_customer_name", name)
    body = json.dumps({"object": "page", "entry": [{"id": "9", "messaging": [{"sender": {"id": "1"}, "message": {
        "attachments": [{"type": "image", "payload": {"url": "http://x/y.jpg"}}]}}]}]}).encode()
    sig = "sha256=" + hmac.new(b"s", body, hashlib.sha256).hexdigest()
    assert client.post("/webhook/meta", content=body, headers={"X-Hub-Signature-256": sig}).status_code == 200
    assert client.get("/messages", headers=h).json()[0]["text"] == "[image] http://x/y.jpg"


def test_dashboard_counts_chats_waiting_for_reply(client):
    h = signup(client, "a@test.com", "Shop A")
    m1 = add_message(client, h, None, name="Ali")
    add_message(client, h, None, name="Sara")
    assert client.get("/dashboard/summary", headers=h).json()["totals"]["waiting_chats"] == 2
    client.post(f"/messages/{m1['id']}/reply", headers=h, json={"text": "ok"})
    assert client.get("/dashboard/summary", headers=h).json()["totals"]["waiting_chats"] == 1


def test_order_reports_its_channel(client):
    h = signup(client, "a@test.com", "Shop A")
    _, o = _order(client, h)
    assert o["channel"] == "facebook"
