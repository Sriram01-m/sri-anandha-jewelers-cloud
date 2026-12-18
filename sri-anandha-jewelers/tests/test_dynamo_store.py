"""Tests for boto3 DynamoDBStore and table schema operations."""

from __future__ import annotations

from app.services.catalog_service import ensure_seed_catalog


def test_dynamo_health_and_seed_catalog(dynamo_store):
    health = dynamo_store.health_check()
    assert health["backend"] == "dynamodb"
    assert health["status"] == "healthy"

    ensure_seed_catalog(dynamo_store)
    items = dynamo_store.list_jewelry()
    assert len(items) == 10
    haram = dynamo_store.get_jewelry("SAJ-HAR-001")
    assert haram is not None
    assert haram["price_inr"] == 285000
    assert haram["weight_grams"] == 74.5


def test_atomic_stock_decrement_prevents_oversell(dynamo_store):
    ensure_seed_catalog(dynamo_store)
    # SAJ-WST-003 has stock_count = 3
    assert dynamo_store.decrement_stock("SAJ-WST-003", 2) is True
    assert dynamo_store.get_jewelry("SAJ-WST-003")["stock_count"] == 1
    # Requesting 2 more when only 1 left must fail atomically
    assert dynamo_store.decrement_stock("SAJ-WST-003", 2) is False
    assert dynamo_store.get_jewelry("SAJ-WST-003")["stock_count"] == 1


def test_coupon_single_use_conditional_update(dynamo_store):
    coupon = {
        "coupon_code": "ANANDHA12-ABC123",
        "user_id": "USR-1",
        "discount_percent": 12,
        "max_discount_inr": 35000,
        "min_order_inr": 75000,
        "is_used": False,
        "used_order_id": "",
        "created_at": "2026-12-16T00:00:00+00:00",
    }
    dynamo_store.create_coupon(coupon)

    assert dynamo_store.mark_coupon_used("ANANDHA12-ABC123", "USR-1", "ORD-100") is True
    # Second redemption attempt must be rejected
    assert dynamo_store.mark_coupon_used("ANANDHA12-ABC123", "USR-1", "ORD-101") is False
    # Wrong user must be rejected
    assert dynamo_store.mark_coupon_used("ANANDHA12-ABC123", "USR-2", "ORD-102") is False
