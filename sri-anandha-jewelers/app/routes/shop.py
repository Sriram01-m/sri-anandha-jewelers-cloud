"""Wishlist, shopping bag, coupon redemption, and checkout routes."""

from __future__ import annotations

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.security import login_required
from app.services.commerce_service import (
    add_to_cart,
    calculate_cart_summary,
    complete_checkout,
    get_wishlist_items,
    toggle_wishlist,
    update_cart_quantity,
    validate_coupon_for_user,
)

shop_bp = Blueprint("shop", __name__)


def _store():
    return current_app.extensions["store"]


@shop_bp.route("/wishlist")
@login_required
def wishlist():
    items = get_wishlist_items(_store(), g.current_user["user_id"])
    return render_template("wishlist.html", items=items)


@shop_bp.route("/wishlist/toggle/<item_id>", methods=["POST"])
@login_required
def wishlist_toggle(item_id: str):
    store = _store()
    try:
        added = toggle_wishlist(store, g.current_user["user_id"], item_id)
    except ValueError as exc:
        if request.is_json:
            return jsonify({"ok": False, "error": str(exc)}), 404
        flash(str(exc), "danger")
        return redirect(request.referrer or url_for("main.collections"))

    wl_count = len(store.get_wishlist_item_ids(g.current_user["user_id"]))
    if request.is_json:
        return jsonify({"ok": True, "in_wishlist": added, "wishlist_count": wl_count})

    flash(
        "Added to your Bridal Wishlist." if added else "Removed from your Bridal Wishlist.",
        "success" if added else "info",
    )
    return redirect(request.referrer or url_for("shop.wishlist"))


@shop_bp.route("/cart")
@login_required
def cart():
    store = _store()
    user_id = g.current_user["user_id"]
    coupon_code = session.get("applied_coupon")
    summary = calculate_cart_summary(store, user_id, coupon_code=coupon_code)
    if summary.get("coupon_error") and coupon_code:
        flash(summary["coupon_error"], "warning")
        session.pop("applied_coupon", None)

    available_coupons = [
        c for c in store.list_user_coupons(user_id) if not c.get("is_used")
    ]
    return render_template(
        "cart.html",
        summary=summary,
        available_coupons=available_coupons,
    )


@shop_bp.route("/cart/add/<item_id>", methods=["POST"])
@login_required
def cart_add(item_id: str):
    store = _store()
    qty = request.form.get("quantity", 1)
    if request.is_json:
        qty = (request.get_json(silent=True) or {}).get("quantity", 1)
    try:
        new_qty = add_to_cart(store, g.current_user["user_id"], item_id, int(qty))
    except ValueError as exc:
        if request.is_json:
            return jsonify({"ok": False, "error": str(exc)}), 400
        flash(str(exc), "danger")
        return redirect(request.referrer or url_for("main.collections"))

    cart_count = sum(
        int(c.get("quantity", 1))
        for c in store.get_cart_items(g.current_user["user_id"])
    )
    if request.is_json:
        return jsonify({"ok": True, "quantity": new_qty, "cart_count": cart_count})

    flash("Piece added to your Bridal Shopping Bag.", "success")
    if request.form.get("move_from_wishlist") == "1":
        store.remove_wishlist_item(g.current_user["user_id"], item_id)
    return redirect(request.referrer or url_for("shop.cart"))


@shop_bp.route("/cart/update/<item_id>", methods=["POST"])
@login_required
def cart_update(item_id: str):
    qty = request.form.get("quantity", "1")
    try:
        update_cart_quantity(_store(), g.current_user["user_id"], item_id, int(qty))
        flash("Shopping bag updated.", "success")
    except ValueError as exc:
        flash(str(exc), "warning")
    return redirect(url_for("shop.cart"))


@shop_bp.route("/cart/remove/<item_id>", methods=["POST"])
@login_required
def cart_remove(item_id: str):
    _store().remove_cart_item(g.current_user["user_id"], item_id)
    flash("Item removed from your shopping bag.", "info")
    return redirect(url_for("shop.cart"))


@shop_bp.route("/cart/apply-coupon", methods=["POST"])
@login_required
def apply_coupon():
    store = _store()
    user_id = g.current_user["user_id"]
    code = request.form.get("coupon_code", "").strip().upper()
    summary = calculate_cart_summary(store, user_id)
    if not summary["lines"]:
        flash("Add jewelry pieces to your bag before applying a coupon.", "warning")
        return redirect(url_for("shop.cart"))

    try:
        coupon = validate_coupon_for_user(
            store,
            user_id=user_id,
            coupon_code=code,
            subtotal_inr=summary["pre_discount_total_inr"],
        )
        session["applied_coupon"] = coupon["coupon_code"]
        flash(
            f"Heritage coupon {coupon['coupon_code']} ({coupon['discount_percent']}% off) applied!",
            "success",
        )
    except ValueError as exc:
        flash(str(exc), "danger")

    return redirect(request.referrer or url_for("shop.cart"))


@shop_bp.route("/cart/remove-coupon", methods=["POST"])
@login_required
def remove_coupon():
    session.pop("applied_coupon", None)
    flash("Coupon removed.", "info")
    return redirect(request.referrer or url_for("shop.cart"))


@shop_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    store = _store()
    user = g.current_user
    coupon_code = session.get("applied_coupon")
    summary = calculate_cart_summary(store, user["user_id"], coupon_code=coupon_code)

    if not summary["lines"]:
        flash("Your shopping bag is empty. Explore our bridal collection first.", "info")
        return redirect(url_for("main.collections"))

    if request.method == "POST":
        try:
            order = complete_checkout(
                store,
                user=user,
                full_name=request.form.get("full_name", user["full_name"]),
                phone=request.form.get("phone", user.get("phone", "")),
                address_line=request.form.get("address_line", ""),
                city=request.form.get("city", ""),
                state=request.form.get("state", ""),
                pincode=request.form.get("pincode", ""),
                delivery_mode=request.form.get("delivery_mode", "insured_courier"),
                payment_method=request.form.get("payment_method", "UPI / NetBanking Vault Escrow"),
                coupon_code=coupon_code,
            )
            session.pop("applied_coupon", None)
            flash(f"Order {order['order_id']} confirmed! Thank you for choosing Sri Anandha Jewelers.", "success")
            return redirect(url_for("shop.order_confirmation", order_id=order["order_id"]))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("checkout.html", summary=summary, form_data=request.form), 400

    return render_template("checkout.html", summary=summary, form_data={})


@shop_bp.route("/orders/<order_id>")
@login_required
def order_confirmation(order_id: str):
    order = _store().get_order(order_id)
    if not order:
        abort(404)
    # Enforce object-level authorization: owner or admin curator only
    if order["user_id"] != g.current_user["user_id"] and g.current_user.get("role") != "admin":
        abort(403)
    return render_template("order_success.html", order=order)
