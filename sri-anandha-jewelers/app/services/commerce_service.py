"""Commerce service: wishlist, cart, coupon validation, and checkout/order fulfillment."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.config import Config
from app.repositories.base import DataStore
from app.security import sanitize_text, validate_phone


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_wishlist_items(store: DataStore, user_id: str) -> list[dict[str, Any]]:
    """Return full jewelry items currently in the user's wishlist."""
    item_ids = store.get_wishlist_item_ids(user_id)
    items: list[dict[str, Any]] = []
    for item_id in item_ids:
        jewelry = store.get_jewelry(item_id)
        if jewelry:
            items.append(jewelry)
    return items


def toggle_wishlist(store: DataStore, user_id: str, item_id: str) -> bool:
    """Add or remove an item from wishlist; returns True if now present."""
    if not store.get_jewelry(item_id):
        raise ValueError("Jewelry piece not found.")
    current = set(store.get_wishlist_item_ids(user_id))
    if item_id in current:
        store.remove_wishlist_item(user_id, item_id)
        return False
    store.add_wishlist_item(user_id, item_id, _now_iso())
    return True


def add_to_cart(store: DataStore, user_id: str, item_id: str, quantity: int = 1) -> int:
    """Add or increment a jewelry piece in the user's cart with stock validation."""
    jewelry = store.get_jewelry(item_id)
    if not jewelry:
        raise ValueError("Jewelry piece not found.")
    stock = int(jewelry.get("stock_count", 0))
    if stock <= 0:
        raise ValueError("This heirloom piece is currently out of stock.")

    qty_to_add = max(1, min(10, int(quantity)))
    existing_map = {c["item_id"]: int(c["quantity"]) for c in store.get_cart_items(user_id)}
    new_qty = min(stock, existing_map.get(item_id, 0) + qty_to_add)
    store.set_cart_item(user_id, item_id, new_qty, _now_iso())
    return new_qty


def update_cart_quantity(store: DataStore, user_id: str, item_id: str, quantity: int) -> None:
    """Set exact cart item quantity or remove if <= 0."""
    qty = int(quantity)
    if qty <= 0:
        store.remove_cart_item(user_id, item_id)
        return
    jewelry = store.get_jewelry(item_id)
    if not jewelry:
        store.remove_cart_item(user_id, item_id)
        return
    stock = int(jewelry.get("stock_count", 0))
    if stock <= 0:
        store.remove_cart_item(user_id, item_id)
        raise ValueError(f"{jewelry['name']} is currently out of stock.")
    capped = min(qty, stock, 10)
    store.set_cart_item(user_id, item_id, capped, _now_iso())


def validate_coupon_for_user(
    store: DataStore,
    *,
    user_id: str,
    coupon_code: str,
    subtotal_inr: int,
) -> dict[str, Any]:
    """Validate ownership, expiry, single-use status, and minimum order threshold."""
    code = (coupon_code or "").strip().upper()
    if not code:
        raise ValueError("Please enter a coupon code.")
    coupon = store.get_coupon(code)
    if not coupon:
        raise ValueError("Coupon code not recognized.")
    if coupon.get("user_id") != user_id:
        raise ValueError("This heritage coupon belongs to another patron account.")
    if coupon.get("is_used"):
        raise ValueError("This coupon has already been redeemed.")

    expires_at = coupon.get("expires_at")
    if expires_at:
        exp_dt = datetime.fromisoformat(expires_at)
        if exp_dt < datetime.now(timezone.utc):
            raise ValueError("This coupon has expired.")

    min_order = int(coupon.get("min_order_inr", 0))
    if subtotal_inr < min_order:
        raise ValueError(
            f"Minimum gold subtotal of ₹{min_order:,} required to apply {code}."
        )
    return coupon


def calculate_cart_summary(
    store: DataStore,
    user_id: str,
    coupon_code: str | None = None,
) -> dict[str, Any]:
    """Build detailed cart items and transparent pricing breakdown."""
    raw_items = store.get_cart_items(user_id)
    lines: list[dict[str, Any]] = []
    gold_subtotal = 0
    making_total = 0

    for entry in raw_items:
        jewelry = store.get_jewelry(entry["item_id"])
        if not jewelry:
            continue
        qty = int(entry.get("quantity", 1))
        unit_price = int(jewelry.get("price_inr", 0))
        unit_making = int(jewelry.get("making_charge_inr", 0))
        line_total = (unit_price + unit_making) * qty
        gold_subtotal += unit_price * qty
        making_total += unit_making * qty
        lines.append(
            {
                "item": jewelry,
                "quantity": qty,
                "unit_price_inr": unit_price,
                "unit_making_inr": unit_making,
                "line_total_inr": line_total,
            }
        )

    pre_discount_total = gold_subtotal + making_total
    applied_coupon: dict[str, Any] | None = None
    coupon_error: str | None = None
    discount_inr = 0

    if coupon_code and lines:
        try:
            applied_coupon = validate_coupon_for_user(
                store,
                user_id=user_id,
                coupon_code=coupon_code,
                subtotal_inr=pre_discount_total,
            )
            pct = int(applied_coupon.get("discount_percent", 0))
            cap = int(applied_coupon.get("max_discount_inr", 0))
            raw_disc = round(pre_discount_total * pct / 100)
            discount_inr = min(raw_disc, cap) if cap > 0 else raw_disc
            discount_inr = min(discount_inr, pre_discount_total)
        except ValueError as exc:
            coupon_error = str(exc)

    taxable_amount = max(0, pre_discount_total - discount_inr)
    gst_inr = round(taxable_amount * Config.GST_RATE) if lines else 0

    shipping_inr = 0
    if lines and taxable_amount < Config.INSURED_SHIPPING_THRESHOLD_INR:
        shipping_inr = Config.INSURED_SHIPPING_FEE_INR

    grand_total = taxable_amount + gst_inr + shipping_inr

    return {
        "lines": lines,
        "item_count": sum(line["quantity"] for line in lines),
        "gold_subtotal_inr": gold_subtotal,
        "making_charges_inr": making_total,
        "pre_discount_total_inr": pre_discount_total,
        "applied_coupon": applied_coupon,
        "coupon_error": coupon_error,
        "discount_inr": discount_inr,
        "gst_inr": gst_inr,
        "shipping_inr": shipping_inr,
        "grand_total_inr": grand_total,
    }


def complete_checkout(
    store: DataStore,
    *,
    user: dict[str, Any],
    full_name: str,
    phone: str,
    address_line: str,
    city: str,
    state: str,
    pincode: str,
    delivery_mode: str,
    payment_method: str,
    coupon_code: str | None = None,
) -> dict[str, Any]:
    """Validate cart, stock, coupon, decrement inventory atomically, and record order."""
    summary = calculate_cart_summary(store, user["user_id"], coupon_code=coupon_code)
    if not summary["lines"]:
        raise ValueError("Your shopping bag is empty.")

    cleaned_name = sanitize_text(full_name, 80)
    if len(cleaned_name) < 2:
        raise ValueError("Recipient name is required.")
    cleaned_phone = validate_phone(phone)

    if delivery_mode not in {"insured_courier", "showroom_pickup"}:
        delivery_mode = "insured_courier"

    if delivery_mode == "insured_courier":
        addr = sanitize_text(address_line, 200)
        city_clean = sanitize_text(city, 60)
        state_clean = sanitize_text(state, 60)
        pin_clean = sanitize_text(pincode, 12)
        if not addr or not city_clean or not state_clean or len(pin_clean) < 5:
            raise ValueError("Complete delivery address and PIN code are required for insured dispatch.")
        shipping_address = f"{addr}, {city_clean}, {state_clean} - {pin_clean}"
        shipping_inr = summary["shipping_inr"]
    else:
        shipping_address = "Sri Anandha Flagship Bridal Vault, Mylapore, Chennai - 600004"
        shipping_inr = 0

    grand_total = (
        summary["pre_discount_total_inr"]
        - summary["discount_inr"]
        + summary["gst_inr"]
        + shipping_inr
    )

    # Atomically decrement stock for each item
    decremented: list[tuple[str, int]] = []
    for line in summary["lines"]:
        item_id = line["item"]["item_id"]
        qty = line["quantity"]
        if not store.decrement_stock(item_id, qty):
            raise ValueError(
                f"Insufficient stock for {line['item']['name']}. Please update your bag."
            )
        decremented.append((item_id, qty))

    order_id = f"SAJ-ORD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    applied_code = ""
    if summary["applied_coupon"]:
        code = summary["applied_coupon"]["coupon_code"]
        redeemed = store.mark_coupon_used(code, user["user_id"], order_id)
        if not redeemed:
            raise ValueError("The applied coupon could not be redeemed (already used).")
        applied_code = code

    order = {
        "order_id": order_id,
        "user_id": user["user_id"],
        "customer_name": cleaned_name,
        "customer_email": user["email"],
        "customer_phone": cleaned_phone,
        "shipping_address": shipping_address,
        "delivery_mode": delivery_mode,
        "payment_method": sanitize_text(payment_method or "UPI / NetBanking Vault Escrow", 60),
        "items": [
            {
                "item_id": line["item"]["item_id"],
                "name": line["item"]["name"],
                "purity": line["item"].get("purity", "22K"),
                "weight_grams": line["item"].get("weight_grams", 0),
                "quantity": line["quantity"],
                "unit_price_inr": line["unit_price_inr"],
                "unit_making_inr": line["unit_making_inr"],
                "line_total_inr": line["line_total_inr"],
                "image_url": line["item"].get("image_url", ""),
            }
            for line in summary["lines"]
        ],
        "subtotal_inr": summary["gold_subtotal_inr"],
        "making_charges_inr": summary["making_charges_inr"],
        "discount_inr": summary["discount_inr"],
        "coupon_code": applied_code,
        "gst_inr": summary["gst_inr"],
        "shipping_inr": shipping_inr,
        "total_inr": grand_total,
        "status": "CONFIRMED",
        "created_at": _now_iso(),
    }
    store.create_order(order)
    store.clear_cart(user["user_id"])
    return order
