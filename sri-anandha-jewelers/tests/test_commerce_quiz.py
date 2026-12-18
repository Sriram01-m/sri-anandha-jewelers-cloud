"""End-to-end tests for wishlist, cart, heritage quiz coupon minting, and checkout."""

from __future__ import annotations

from app.services.quiz_service import QUIZ_QUESTIONS


def _login_customer(client, customer_user):
    resp = client.post(
        "/auth/login",
        data={"email": customer_user["email"], "password": "BridalGold2026"},
        follow_redirects=True,
    )
    assert resp.status_code == 200


def test_wishlist_to_cart_quiz_coupon_and_checkout_e2e(client, dynamo_store, customer_user):
    _login_customer(client, customer_user)

    # 1. Add piece to wishlist via JSON API and verify persistence
    wl_resp = client.post("/wishlist/toggle/SAJ-HAR-001", json={})
    assert wl_resp.status_code == 200
    assert wl_resp.get_json()["in_wishlist"] is True

    wl_page = client.get("/wishlist")
    assert b"Brihadeeswara Lakshmi Kemp Haram" in wl_page.data

    # 2. Move from wishlist to cart
    move_resp = client.post(
        "/cart/add/SAJ-HAR-001",
        data={"quantity": "1", "move_from_wishlist": "1"},
        follow_redirects=True,
    )
    assert move_resp.status_code == 200
    assert dynamo_store.get_wishlist_item_ids(customer_user["user_id"]) == []

    # 3. Take Heritage Quiz with all correct answers -> 12% coupon
    quiz_payload = {q["id"]: str(q["correct_index"]) for q in QUIZ_QUESTIONS}
    quiz_resp = client.post("/quiz/submit", data=quiz_payload)
    assert quiz_resp.status_code == 200
    assert b"You Scored 7 / 7 (100%)" in quiz_resp.data

    coupons = dynamo_store.list_user_coupons(customer_user["user_id"])
    assert len(coupons) == 1
    coupon = coupons[0]
    assert coupon["discount_percent"] == 12
    assert coupon["is_used"] is False

    # 4. Apply minted coupon to cart
    apply_resp = client.post(
        "/cart/apply-coupon",
        data={"coupon_code": coupon["coupon_code"]},
        follow_redirects=True,
    )
    assert apply_resp.status_code == 200
    assert coupon["coupon_code"].encode() in apply_resp.data

    # 5. Complete checkout
    checkout_resp = client.post(
        "/checkout",
        data={
            "full_name": "Meenakshi Sundaram",
            "phone": "9840111223",
            "delivery_mode": "insured_courier",
            "address_line": "14 Kapaleeshwarar Sannadhi",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "pincode": "600004",
            "payment_method": "UPI / NetBanking Vault Escrow",
        },
        follow_redirects=True,
    )
    assert checkout_resp.status_code == 200
    assert b"Subhamastu" in checkout_resp.data

    # Verify coupon marked used, stock decremented, cart cleared, and order recorded
    updated_coupon = dynamo_store.get_coupon(coupon["coupon_code"])
    assert updated_coupon["is_used"] is True
    assert dynamo_store.get_jewelry("SAJ-HAR-001")["stock_count"] == 3
    assert dynamo_store.get_cart_items(customer_user["user_id"]) == []

    orders = dynamo_store.list_user_orders(customer_user["user_id"])
    assert len(orders) == 1
    # SAJ-HAR-001: 285000 + 24500 = 309500; 12% = 37140 capped at 35000 -> taxable 274500 + 3% GST (8235) = 282735
    assert orders[0]["discount_inr"] == 35000
    assert orders[0]["gst_inr"] == 8235
    assert orders[0]["total_inr"] == 282735


def test_bridal_studio_add_set_api(client, dynamo_store, customer_user):
    _login_customer(client, customer_user)
    resp = client.post(
        "/api/bridal-studio/add-set",
        json={"item_ids": ["SAJ-HAR-001", "SAJ-NCK-002"]},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ok"] is True
    assert data["added"] == 2
    assert data["cart_count"] == 2
