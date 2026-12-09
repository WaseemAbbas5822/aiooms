"""Test cases for features 1-4 (auth, products, public shop, inbox and orders).

Run from the backend folder:  pytest tests -v
"""
import main
from test_dashboard import add_message, add_order, add_product, client, signup  # noqa: F401


def register(client, email="a@test.com", shop="Shop A", password="secret123"):
    return client.post("/auth/register", json={
        "name": "Vendor", "email": email, "password": password, "shop_name": shop})


def slug_of(client, h):
    return client.get("/auth/me", headers=h).json()["shop_slug"]


# ---------- Feature 1: registration and login ----------
# TC-F1-01
def test_health_check(client):
    assert client.get("/health").json() == {"status": "ok"}


# TC-F1-02
def test_register_creates_shop_link(client):
    r = register(client, shop="Rehan's Boutique!")
    assert r.status_code == 201
    assert r.json()["shop_slug"] == "rehan-s-boutique"


# TC-F1-03
def test_duplicate_email_rejected_case_insensitive(client):
    register(client, "a@test.com")
    r = register(client, "A@TEST.com", shop="Other")
    assert r.status_code == 400 and r.json()["detail"] == "Email already registered"


# TC-F1-04
def test_same_shop_name_gets_unique_link(client):
    register(client, "a@test.com", shop="Shop A")
    assert register(client, "b@test.com", shop="Shop A").json()["shop_slug"] == "shop-a-2"


# TC-F1-05
def test_register_validates_input(client):
    assert register(client, password="short").status_code == 422      # under 8 chars
    assert register(client, email="not-an-email").status_code == 422
    assert register(client, shop="").status_code == 422


# TC-F1-06
def test_login_wrong_password_and_unknown_email(client):
    register(client)
    bad = client.post("/auth/login", data={"username": "a@test.com", "password": "wrongpass"})
    assert bad.status_code == 401
    none = client.post("/auth/login", data={"username": "x@test.com", "password": "secret123"})
    assert none.status_code == 401


# TC-F1-07
def test_login_returns_token_that_opens_profile(client):
    h = signup(client, "a@test.com", "Shop A")
    me = client.get("/auth/me", headers=h).json()
    assert (me["email"], me["role"], me["shop_slug"]) == ("a@test.com", "vendor", "shop-a")


# TC-F1-08
def test_protected_routes_reject_missing_or_fake_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/products", headers={"Authorization": "Bearer fake.token.here"}).status_code == 401


# ---------- Feature 2: products and stock ----------
# TC-F2-01
def test_create_and_list_products(client):
    h = signup(client)
    add_product(client, h, title="Suit", stocks=(8, 9))
    items = client.get("/products", headers=h).json()
    assert len(items) == 1 and items[0]["title"] == "Suit"
    assert [v["stock"] for v in items[0]["variants"]] == [8, 9]
    assert items[0]["low_stock"] is False


# TC-F2-02
def test_low_stock_flag(client):
    h = signup(client)
    assert add_product(client, h, level=5, stocks=(5, 20))["low_stock"] is True   # 5 <= 5


# TC-F2-03
def test_update_product(client):
    h = signup(client)
    p = add_product(client, h)
    body = {**p, "title": "Lawn Suit", "price": 2500}
    r = client.put(f"/products/{p['id']}", headers=h, json=body)
    assert r.status_code == 200 and (r.json()["title"], r.json()["price"]) == ("Lawn Suit", 2500)


# TC-F2-04
def test_delete_product(client):
    h = signup(client)
    p = add_product(client, h)
    assert client.delete(f"/products/{p['id']}", headers=h).status_code == 204
    assert client.get("/products", headers=h).json() == []
    assert client.delete(f"/products/{p['id']}", headers=h).status_code == 404


# TC-F2-05
def test_vendor_cannot_touch_another_vendors_product(client):
    a = signup(client, "a@test.com", "Shop A")
    b = signup(client, "b@test.com", "Shop B")
    p = add_product(client, a)
    assert client.put(f"/products/{p['id']}", headers=b, json=p).status_code == 404
    assert client.delete(f"/products/{p['id']}", headers=b).status_code == 404
    assert client.get("/products", headers=b).json() == []


# TC-F2-06
def test_negative_price_or_stock_rejected(client):
    h = signup(client)
    v = [{"size": "M", "colour": "red", "stock": 1}]
    assert client.post("/products", headers=h, json={"title": "x", "price": -1, "variants": v}).status_code == 422
    v[0]["stock"] = -3
    assert client.post("/products", headers=h, json={"title": "x", "price": 1, "variants": v}).status_code == 422


# TC-F2-07
def test_photo_upload_checks_type(client, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path)
    h = signup(client)
    bad = client.post("/uploads", headers=h, files={"file": ("x.txt", b"hello", "text/plain")})
    assert bad.status_code == 400
    ok = client.post("/uploads", headers=h, files={"file": ("x.png", b"\x89PNG fake", "image/png")})
    assert ok.status_code == 201 and ok.json()["url"].endswith(".png")


# ---------- Feature 3: public shop page ----------
# TC-F3-01
def test_unknown_shop_returns_404(client):
    assert client.get("/shops/no-such-shop").status_code == 404


# TC-F3-02
def test_public_shop_hides_out_of_stock_sizes(client):
    h = signup(client)
    add_product(client, h, stocks=(0, 4))           # M sold out, L in stock
    shop = client.get(f"/shops/{slug_of(client, h)}").json()
    assert [v["size"] for v in shop["products"][0]["variants"]] == ["L"]
    assert "stock" not in shop["products"][0]["variants"][0]   # stock count stays private


# TC-F3-03
def test_customer_message_reaches_vendor_inbox(client):
    main._hits.clear()
    h = signup(client)
    p = add_product(client, h)
    r = client.post(f"/shops/{slug_of(client, h)}/messages", json={
        "customer_name": "Sara", "customer_contact": "0300", "text": "Is L available?", "product_id": p["id"]})
    assert r.status_code == 201
    inbox = client.get("/messages", headers=h).json()
    assert (inbox[0]["customer_name"], inbox[0]["channel"], inbox[0]["product"]["title"]) == ("Sara", "shop", "Suit")


# TC-F3-04
def test_customer_message_rejects_bad_input(client):
    main._hits.clear()
    a = signup(client, "a@test.com", "Shop A")
    b = signup(client, "b@test.com", "Shop B")
    other = add_product(client, b)
    url = f"/shops/{slug_of(client, a)}/messages"
    assert client.post(url, json={"customer_name": "S", "text": "hi", "product_id": other["id"]}).status_code == 400
    assert client.post(url, json={"customer_name": "S", "text": ""}).status_code == 422
    assert client.post(url, json={"customer_name": "", "text": "hi"}).status_code == 422


# ---------- Feature 4: inbox, chat-to-order and order status ----------
# TC-F4-01
def test_simulate_rejects_unknown_channel(client):
    h = signup(client)
    r = client.post("/messages/simulate", headers=h, json={"customer_name": "A", "channel": "tiktok", "text": "hi"})
    assert r.status_code == 400


# TC-F4-02
def test_reply_is_added_to_the_same_chat(client):
    h = signup(client)
    m = add_message(client, h, channel="instagram", name="Hina")
    r = client.post(f"/messages/{m['id']}/reply", headers=h, json={"text": "Yes, available"})
    assert r.status_code == 201
    out = r.json()
    assert (out["direction"], out["channel"], out["thread"]) == ("out", "instagram", m["thread"])


# TC-F4-03
def test_cannot_reply_to_another_vendors_message(client):
    a = signup(client, "a@test.com", "Shop A")
    b = signup(client, "b@test.com", "Shop B")
    m = add_message(client, a)
    assert client.post(f"/messages/{m['id']}/reply", headers=b, json={"text": "x"}).status_code == 404


# TC-F4-04
def test_order_reduces_stock(client):
    h = signup(client)
    p = add_product(client, h, price=1500, stocks=(5,))
    m = add_message(client, h, p["id"])
    o = add_order(client, h, m["id"], p["variants"][0]["id"], qty=2)
    assert (o["status"], o["total"], o["quantity"]) == ("Pending", 3000, 2)
    assert client.get("/products", headers=h).json()[0]["variants"][0]["stock"] == 3


# TC-F4-05
def test_order_more_than_stock_rejected(client):
    h = signup(client)
    p = add_product(client, h, stocks=(2,))
    m = add_message(client, h, p["id"])
    r = client.post("/orders", headers=h, json={"message_id": m["id"], "variant_id": p["variants"][0]["id"], "quantity": 3})
    assert r.status_code == 400 and r.json()["detail"] == "Only 2 in stock"
    assert client.get("/products", headers=h).json()[0]["variants"][0]["stock"] == 2


# TC-F4-06
def test_order_quantity_must_be_positive(client):
    h = signup(client)
    p = add_product(client, h, stocks=(2,))
    m = add_message(client, h, p["id"])
    r = client.post("/orders", headers=h, json={"message_id": m["id"], "variant_id": p["variants"][0]["id"], "quantity": 0})
    assert r.status_code == 422


# TC-F4-07
def test_order_cannot_be_made_from_vendor_reply(client):
    h = signup(client)
    p = add_product(client, h)
    m = add_message(client, h, p["id"])
    reply = client.post(f"/messages/{m['id']}/reply", headers=h, json={"text": "yes"}).json()
    r = client.post("/orders", headers=h, json={"message_id": reply["id"], "variant_id": p["variants"][0]["id"], "quantity": 1})
    assert r.status_code == 404


# TC-F4-08
def test_return_after_delivery_restores_stock_once(client):
    h = signup(client)
    p = add_product(client, h, stocks=(5,))
    m = add_message(client, h, p["id"])
    o = add_order(client, h, m["id"], p["variants"][0]["id"], qty=2)
    url = f"/orders/{o['id']}/status"
    for st in ("Confirmed", "Dispatched", "Delivered", "Returned"):
        assert client.patch(url, headers=h, json={"status": st}).status_code == 200
    assert client.patch(url, headers=h, json={"status": "Cancelled"}).status_code == 400   # Returned is final
    assert client.get("/products", headers=h).json()[0]["variants"][0]["stock"] == 5


# TC-F4-09
def test_invalid_status_and_other_vendors_order(client):
    a = signup(client, "a@test.com", "Shop A")
    b = signup(client, "b@test.com", "Shop B")
    p = add_product(client, a)
    m = add_message(client, a, p["id"])
    o = add_order(client, a, m["id"], p["variants"][1]["id"])
    url = f"/orders/{o['id']}/status"
    assert client.patch(url, headers=a, json={"status": "Shipped"}).status_code == 400
    assert client.patch(url, headers=b, json={"status": "Confirmed"}).status_code == 404
    assert client.get("/orders", headers=b).json() == []


# ---------- Audit fixes (concurrency, spam limit, Facebook webhook, sessions) ----------
# TC-AF-01
def test_parallel_orders_cannot_oversell(tmp_path):
    """8 orders for the last piece at the same moment: exactly one wins (needs a real file DB for threads)."""
    import threading
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    import models
    from database import get_db

    eng = create_engine(f"sqlite:///{tmp_path / 'race.db'}", connect_args={"check_same_thread": False})
    models.Base.metadata.create_all(eng)
    Session = sessionmaker(bind=eng, autoflush=False)

    def db():
        s = Session()
        try:
            yield s
        finally:
            s.close()

    main.app.dependency_overrides[get_db] = db
    try:
        c = TestClient(main.app)
        h = signup(c)
        p = add_product(c, h, stocks=(1,))
        msgs = [add_message(c, h, p["id"]) for _ in range(8)]
        codes = []
        order = lambda m: codes.append(c.post("/orders", headers=h, json={  # noqa: E731
            "message_id": m["id"], "variant_id": p["variants"][0]["id"], "quantity": 1}).status_code)
        threads = [threading.Thread(target=order, args=(m,)) for m in msgs]
        [t.start() for t in threads]
        [t.join() for t in threads]
        assert codes.count(201) == 1 and codes.count(400) == 7
        assert c.get("/products", headers=h).json()[0]["variants"][0]["stock"] == 0
    finally:
        main.app.dependency_overrides.clear()
        eng.dispose()


# TC-AF-02
def test_rate_limit_ignores_fake_forwarded_header(client):
    main._hits.clear()
    signup(client)
    codes = [client.post("/shops/rehan-boutique/messages", json={"customer_name": "x", "text": "y"},
                         headers={"X-Forwarded-For": f"10.0.0.{i}"}).status_code for i in range(12)]
    main._hits.clear()
    assert codes[:10] == [201] * 10 and codes[10] == 429   # changing the header does not reset the limit


# TC-AF-03
def test_facebook_webhook_skips_repeats_and_bad_events(client, monkeypatch):
    import hashlib, hmac, json
    import meta, models
    from test_dashboard import TestingSession
    h = signup(client)
    db = TestingSession()
    db.add(models.ChannelAccount(vendor_id=client.get("/auth/me", headers=h).json()["id"], page_id="9", access_token="t"))
    db.commit()
    db.close()
    monkeypatch.setattr(meta, "_secret", lambda: "s")

    async def name(psid, token):
        return "Bob"

    monkeypatch.setattr(meta, "_customer_name", name)
    events = [{"message": {"mid": "m.0", "text": "no sender"}},
              {"sender": {"id": "77"}, "message": {"mid": "m.1", "text": "price?"}}]
    body = json.dumps({"object": "page", "entry": [{"id": "9", "messaging": events}]}).encode()
    sig = "sha256=" + hmac.new(b"s", body, hashlib.sha256).hexdigest()
    for _ in range(2):  # Facebook re-sends the same webhook
        assert client.post("/webhook/meta", content=body, headers={"X-Hub-Signature-256": sig}).status_code == 200
    assert [m["text"] for m in client.get("/messages", headers=h).json()] == ["price?"]


# TC-AF-04
def test_password_change_logs_out_other_sessions(client):
    old = signup(client)
    r = client.post("/auth/password", headers=old, json={"current": "secret123", "new": "newpass123"})
    assert r.status_code == 200
    assert client.get("/auth/me", headers=old).status_code == 401            # stolen/other device: out
    new = {"Authorization": "Bearer " + r.json()["access_token"]}
    assert client.get("/auth/me", headers=new).status_code == 200            # this device: still in


# ---------- Similar names: cautions that guide the seller ----------
# TC-SN-01
def test_similar_shop_name_gets_a_caution(client):
    first = client.post("/auth/register", json={"name": "A", "email": "a@test.com", "password": "secret123", "shop_name": "Rehan Autos"})
    assert "warning" not in first.json()
    second = client.post("/auth/register", json={"name": "B", "email": "b@test.com", "password": "secret123", "shop_name": "rehan autos!"})
    assert second.status_code == 201 and second.json()["shop_slug"] == "rehan-autos-2"
    assert "/business/rehan-autos-2" in second.json()["warning"]


# TC-SN-02
def test_same_product_name_is_refused_with_guidance(client):
    h = signup(client)
    p = add_product(client, h, title="Cotton Kurta")
    r = client.post("/products", headers=h, json={"title": "cotton  KURTA ", "price": 1, "variants": [{"size": "M"}]})
    assert r.status_code == 409 and "already have a product called 'Cotton Kurta'" in r.json()["detail"]
    other = add_product(client, h, title="Silk Shawl")
    renamed = client.put(f"/products/{other['id']}", headers=h, json={**other, "title": "Cotton kurta"})
    assert renamed.status_code == 409
    assert client.put(f"/products/{p['id']}", headers=h, json={**p, "price": 999}).status_code == 200  # saving itself is fine


# TC-SN-03
def test_same_size_and_colour_twice_is_refused(client):
    h = signup(client)
    r = client.post("/products", headers=h, json={"title": "Shawl", "price": 1, "variants": [
        {"size": "", "colour": "Grey", "stock": 1}, {"size": "", "colour": " grey", "stock": 2}]})
    assert r.status_code == 400 and "listed twice" in r.json()["detail"]


# TC-SN-04
def test_csv_import_merges_similar_names_and_explains(client):
    from pathlib import Path
    h = signup(client)
    add_product(client, h, title="Cotton Kurta")
    csv_bytes = (Path(__file__).resolve().parents[2] / "sample_data" / "products_with_duplicates.csv").read_bytes()
    r = client.post("/products/import", headers=h, files={"file": ("p.csv", csv_bytes, "text/csv")})
    body = r.json()
    assert body["imported"] == 3                                   # Lawn Suit, Silk Shawl, Leather Wallet
    text = " | ".join(body["warnings"])
    for expected in ("treated as 'Lawn Suit'", "different prices", "listed more than once", "Skipped 'Cotton Kurta'"):
        assert expected in text
    prods = {p["title"]: p for p in client.get("/products", headers=h).json()}
    assert len(prods["Lawn Suit"]["variants"]) == 4 and prods["Lawn Suit"]["price"] == 4500
    assert [v["stock"] for v in prods["Silk Shawl"]["variants"]] == [8]
    assert sum(t.casefold() == "cotton kurta" for t in prods) == 1


# TC-SN-05
def test_csv_price_that_is_not_a_number_is_refused(client):
    h = signup(client)
    r = client.post("/products/import", headers=h, files={"file": ("p.csv", b"title,price,stock\nBad,nan,3\n", "text/csv")})
    assert r.status_code == 400 and "Price must be a number" in r.json()["detail"]


# TC-SN-06
def test_look_alike_shop_and_product_names_get_a_caution(client):
    client.post("/auth/register", json={"name": "A", "email": "a@test.com", "password": "secret123", "shop_name": "Naseem Mart"})
    r = client.post("/auth/register", json={"name": "B", "email": "b@test.com", "password": "secret123", "shop_name": "NaseemMart"})
    assert r.json()["shop_slug"] == "naseemmart" and "'Naseem Mart' already exists" in r.json()["warning"]
    r = client.post("/auth/register", json={"name": "C", "email": "c@test.com", "password": "secret123", "shop_name": "Sara Collection"})
    assert "warning" not in r.json()
    h = signup(client, "d@test.com", "Sara Collections")  # signup() checks the 201; the caution is in the register reply
    csv_text = b"title,price,size,stock\nCup Cakes,1200,6,8\nCupcakes,1200,12,4\n"
    w = client.post("/products/import", headers=h, files={"file": ("p.csv", csv_text, "text/csv")}).json()
    assert w["imported"] == 2 and any("'Cupcakes' looks like 'Cup Cakes'" in x for x in w["warnings"])


# ---------- Speed: login and sign-up ----------
# TC-SP-01
def test_register_returns_a_working_login(client):
    r = register(client)
    me = client.get("/auth/me", headers={"Authorization": "Bearer " + r.json()["access_token"]})
    assert me.status_code == 200 and me.json()["email"] == "a@test.com"


# TC-SP-02
def test_old_slow_password_hash_is_upgraded_on_login(client):
    import bcrypt
    import models
    from test_dashboard import TestingSession
    register(client)
    db = TestingSession()
    v = db.query(models.Vendor).filter_by(email="a@test.com").first()
    v.password_hash = bcrypt.hashpw(b"secret123", bcrypt.gensalt(12)).decode()  # as stored before the change
    db.commit()
    db.close()
    assert client.post("/auth/login", data={"username": "a@test.com", "password": "secret123"}).status_code == 200
    db = TestingSession()
    assert db.query(models.Vendor).filter_by(email="a@test.com").first().password_hash.startswith("$2b$10$")
    db.close()
    assert client.post("/auth/login", data={"username": "a@test.com", "password": "secret123"}).status_code == 200
