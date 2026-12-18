"""Authentication, CSRF, and Role-Based Access Control (RBAC) tests."""

from __future__ import annotations

from app import create_app
from app.config import TestingConfig


def test_register_and_login_flow(client):
    resp = client.post(
        "/auth/register",
        data={
            "full_name": "Divya Natarajan",
            "email": "divya@example.com",
            "phone": "9840098400",
            "password": "TempleGold99",
            "confirm_password": "TempleGold99",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Welcome to Sri Anandha Jewelers" in resp.data

    # Log out and verify login works and duplicate email registration fails cleanly
    client.post("/auth/logout")
    login_resp = client.post(
        "/auth/login",
        data={"email": "divya@example.com", "password": "TempleGold99"},
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert b"Namaskaram, Divya Natarajan" in login_resp.data

    client.post("/auth/logout")
    dup = client.post(
        "/auth/register",
        data={
            "full_name": "Divya Clone",
            "email": "divya@example.com",
            "phone": "9840098400",
            "password": "TempleGold99",
            "confirm_password": "TempleGold99",
        },
    )
    assert dup.status_code == 400
    assert b"already exists" in dup.data


def test_rbac_blocks_customer_from_admin_and_allows_curator(client, customer_user, admin_user):
    # Unauthenticated redirected to login
    anon_admin = client.get("/admin")
    assert anon_admin.status_code == 302

    # Sign in as customer -> 403 Forbidden on /admin
    client.post(
        "/auth/login",
        data={"email": customer_user["email"], "password": "BridalGold2026"},
    )
    cust_admin = client.get("/admin")
    assert cust_admin.status_code == 403

    client.post("/auth/logout")

    # Sign in as admin -> 200 OK and can curate new jewelry piece
    client.post(
        "/auth/login",
        data={"email": admin_user["email"], "password": "CuratorPass2026"},
    )
    resp = client.get("/admin")
    assert resp.status_code == 200
    assert b"Exhibition Curator Console" in resp.data

    create_resp = client.post(
        "/admin/jewelry",
        data={
            "name": "Thanjavur Kemp Suryaprabha Crown",
            "category": "Headpieces (Netti Chutti)",
            "pavilion": "sacred-adorns",
            "craft_style": "Kemp Crown",
            "bridal_slot": "headpiece",
            "price_inr": "145000",
            "making_charge_inr": "12500",
            "weight_grams": "35.4",
            "stock_count": "2",
            "origin": "Thanjavur",
            "short_desc": "Handcrafted bridal temple crown.",
            "heritage_story": "Crafted by Thanjavur temple artisans.",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    assert b"Thanjavur Kemp Suryaprabha Crown" in create_resp.data


def test_csrf_protection_rejects_missing_token(dynamo_store):
    class StrictCsrfConfig(TestingConfig):
        WTF_CSRF_ENABLED = True

    strict_app = create_app(StrictCsrfConfig, store=dynamo_store, seed_catalog=True)
    strict_client = strict_app.test_client()
    resp = strict_client.post(
        "/auth/login",
        data={"email": "nobody@example.com", "password": "Password1"},
    )
    assert resp.status_code == 403
