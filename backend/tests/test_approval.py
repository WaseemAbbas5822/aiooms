from test_admin import make_admin, vendor_id
from test_dashboard import client, signup  # noqa: F401


def slug(client, h):
    return client.get("/auth/me", headers=h).json()["shop_slug"]


# TC-AP1
def test_unapproved_shop_is_hidden_and_cannot_take_messages(client):
    h = signup(client, approve=False)
    assert client.get("/auth/me", headers=h).json()["is_approved"] is False
    s = slug(client, h)
    assert client.get(f"/shops/{s}").status_code == 404
    r = client.post(f"/shops/{s}/messages", json={"customer_name": "x", "text": "hi"})
    assert r.status_code == 404


# TC-AP2
def test_admin_approval_makes_shop_public(client):
    admin = make_admin(client)
    v = signup(client, "v@test.com", "Vendor Shop", approve=False)
    r = client.patch(f"/admin/vendors/{vendor_id(client, v)}/approved", headers=admin, json={"is_approved": True})
    assert r.status_code == 200
    assert client.get("/shops/vendor-shop").status_code == 200


# TC-AP3
def test_vendor_cannot_approve_own_shop(client):
    v = signup(client, "v@test.com", "Vendor Shop", approve=False)
    r = client.patch(f"/admin/vendors/{vendor_id(client, v)}/approved", headers=v, json={"is_approved": True})
    assert r.status_code == 403
    assert client.get("/shops/vendor-shop").status_code == 404

# TC-AP4
def test_free_plan_limit_stops_the_21st_product(client):
    h = signup(client)
    for i in range(20):
        r = client.post("/products", headers=h, json={"title": f"Item {i}", "price": 10,
                        "variants": [{"size": "M", "colour": "", "stock": 1}]})
        assert r.status_code == 201
    r = client.post("/products", headers=h, json={"title": "Item 21", "price": 10,
                    "variants": [{"size": "M", "colour": "", "stock": 1}]})
    assert r.status_code == 403 and "Upgrade" in r.json()["detail"]
    other = signup(client, "b@test.com", "Shop B")
    assert client.post("/products", headers=other, json={"title": "Item 0", "price": 10,
                       "variants": [{"size": "M", "colour": "", "stock": 1}]}).status_code == 201

# TC-AP5
def test_upgrade_request_then_admin_activation_lifts_the_limit(client):
    admin = make_admin(client)
    h = signup(client, "v@test.com", "Vendor Shop")

    def body(i):
        return {"title": f"Item {i}", "price": 10, "variants": [{"size": "M", "colour": "", "stock": 1}]}

    for i in range(20):
        assert client.post("/products", headers=h, json=body(i)).status_code == 201
    assert client.post("/products", headers=h, json=body(21)).status_code == 403
    assert client.post("/plan/request", headers=h).status_code == 200
    assert client.get("/auth/me", headers=h).json()["plan_request"] is True
    vid = vendor_id(client, h)
    assert client.patch(f"/admin/vendors/{vid}/plan", headers=h, json={"plan": "standard"}).status_code == 403
    assert client.patch(f"/admin/vendors/{vid}/plan", headers=admin, json={"plan": "standard"}).status_code == 200
    assert client.post("/products", headers=h, json=body(21)).status_code == 201
    me = client.get("/auth/me", headers=h).json()
    assert me["plan"] == "standard" and me["plan_request"] is False