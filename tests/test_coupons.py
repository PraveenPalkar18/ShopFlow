from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Coupon, CouponRedemption, User
from tests.helpers import register_and_login


def make_admin(client, test_session_factory):
    headers = register_and_login(client, email="admin@example.com")
    with test_session_factory() as db:
        user = db.scalar(select(User).where(User.email == "admin@example.com"))
        user.is_admin = True
        db.commit()
    return headers


def create_coupon(client, headers, **values):
    payload = {
        "code": "SAVE10",
        "discount_type": "percentage",
        "discount_value": 10,
    }
    payload.update(values)
    return client.post("/coupons", headers=headers, json=payload)


def add_cart_item(client, headers, product, quantity=2):
    response = client.post(
        "/cart/items",
        headers=headers,
        json={"product_id": product["id"], "quantity": quantity},
    )
    assert response.status_code == 201


def test_admin_can_create_coupon_and_customer_cannot(client, test_session_factory):
    headers = register_and_login(client)

    denied = create_coupon(client, headers)
    assert denied.status_code == 403

    admin_headers = make_admin(client, test_session_factory)
    created = create_coupon(client, admin_headers, code=" save10 ")
    assert created.status_code == 201
    assert created.json()["code"] == "SAVE10"
    assert created.json()["redemption_count"] == 0

    duplicate = create_coupon(client, admin_headers)
    assert duplicate.status_code == 409


def test_percentage_coupon_is_applied_and_saved_to_order_and_invoice(
    client, test_session_factory
):
    admin_headers = make_admin(client, test_session_factory)
    assert create_coupon(client, admin_headers).status_code == 201
    buyer_headers = register_and_login(client)
    product = client.get("/products").json()[0]
    add_cart_item(client, buyer_headers, product)

    order = client.post(
        "/orders", headers=buyer_headers, json={"coupon_code": " save10 "}
    )

    assert order.status_code == 201
    assert order.json()["subtotal"] == product["price"] * 2
    assert order.json()["discount_amount"] == round(product["price"] * 2 * 0.1, 2)
    assert (
        order.json()["total"]
        == order.json()["subtotal"] - order.json()["discount_amount"]
    )
    assert order.json()["coupon_code"] == "SAVE10"

    listed = client.get("/orders", headers=buyer_headers).json()[0]
    assert listed["coupon_code"] == "SAVE10"
    invoice = client.get(
        f"/orders/{order.json()['id']}/invoice", headers=buyer_headers
    ).json()
    assert invoice["discount_amount"] == order.json()["discount_amount"]
    assert invoice["coupon_code"] == "SAVE10"

    with test_session_factory() as db:
        redemption = db.scalars(select(CouponRedemption)).one()
        coupon = db.scalars(select(Coupon)).one()
        assert redemption.subtotal == order.json()["subtotal"]
        assert coupon.redemption_count == 1


def test_fixed_coupon_is_capped_and_redemption_limit_is_enforced(
    client, test_session_factory
):
    admin_headers = make_admin(client, test_session_factory)
    assert create_coupon(
        client,
        admin_headers,
        code="FREECART",
        discount_type="fixed",
        discount_value=1000,
        max_redemptions=1,
    ).status_code == 201
    buyer_headers = register_and_login(client)
    product = client.get("/products").json()[0]
    add_cart_item(client, buyer_headers, product)

    first = client.post(
        "/orders", headers=buyer_headers, json={"coupon_code": "FREECART"}
    )
    assert first.status_code == 201
    assert first.json()["discount_amount"] == product["price"] * 2
    assert first.json()["total"] == 0

    add_cart_item(client, buyer_headers, product)
    second = client.post(
        "/orders", headers=buyer_headers, json={"coupon_code": "FREECART"}
    )
    assert second.status_code == 422
    assert client.get("/cart", headers=buyer_headers).json()[0]["quantity"] == 2

    with test_session_factory() as db:
        coupon = db.scalars(select(Coupon)).one()
        assert coupon.redemption_count == 1


def test_full_percentage_coupon_creates_free_order(client, test_session_factory):
    admin_headers = make_admin(client, test_session_factory)
    assert create_coupon(
        client,
        admin_headers,
        code="FREEORDER",
        discount_value=100,
    ).status_code == 201
    buyer_headers = register_and_login(client)
    product = client.get("/products").json()[0]
    add_cart_item(client, buyer_headers, product)

    order = client.post(
        "/orders", headers=buyer_headers, json={"coupon_code": "FREEORDER"}
    )

    assert order.status_code == 201
    assert order.json()["discount_amount"] == product["price"] * 2
    assert order.json()["total"] == 0


def test_expired_and_invalid_percentage_coupons_are_rejected(
    client, test_session_factory
):
    admin_headers = make_admin(client, test_session_factory)
    expired = datetime.now(timezone.utc) - timedelta(days=1)
    assert create_coupon(
        client, admin_headers, code="OLD", expires_at=expired.isoformat()
    ).status_code == 201
    assert create_coupon(
        client,
        admin_headers,
        code="TOOMUCH",
        discount_value=101,
    ).status_code == 422

    buyer_headers = register_and_login(client)
    product = client.get("/products").json()[0]
    add_cart_item(client, buyer_headers, product)
    response = client.post(
        "/orders", headers=buyer_headers, json={"coupon_code": "OLD"}
    )
    assert response.status_code == 422
    assert client.get("/cart", headers=buyer_headers).json()[0]["quantity"] == 2
