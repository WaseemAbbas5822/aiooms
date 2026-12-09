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