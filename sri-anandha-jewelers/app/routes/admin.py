"""Curator / Admin RBAC console routes for catalog, orders, and DynamoDB monitoring."""

from __future__ import annotations

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from app.security import roles_required
from app.services.catalog_service import CATEGORIES, PAVILIONS, create_or_update_jewelry

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _store():
    return current_app.extensions["store"]


@admin_bp.route("")
@roles_required("admin")
def dashboard():
    store = _store()
    items = store.list_jewelry()
    orders = store.list_all_orders()
    health = store.health_check()
    total_revenue = sum(int(o.get("total_inr", 0)) for o in orders)
    edit_id = request.args.get("edit", "").strip()
    edit_item = store.get_jewelry(edit_id) if edit_id else None

    return render_template(
        "admin/dashboard.html",
        items=items,
        orders=orders,
        health=health,
        total_revenue=total_revenue,
        categories=CATEGORIES,
        pavilions=PAVILIONS,
        edit_item=edit_item,
    )


@admin_bp.route("/jewelry", methods=["POST"])
@roles_required("admin")
def save_jewelry():
    item_id = request.form.get("item_id", "").strip() or None
    try:
        item = create_or_update_jewelry(_store(), request.form, item_id=item_id)
        flash(f"Saved exhibition piece '{item['name']}' ({item['item_id']}).", "success")
    except (ValueError, TypeError) as exc:
        flash(f"Could not save piece: {exc}", "danger")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/jewelry/<item_id>/delete", methods=["POST"])
@roles_required("admin")
def delete_jewelry(item_id: str):
    if _store().delete_jewelry(item_id):
        flash(f"Removed piece {item_id} from catalog.", "info")
    else:
        flash("Piece not found.", "warning")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/orders/<order_id>/status", methods=["POST"])
@roles_required("admin")
def update_order(order_id: str):
    status = request.form.get("status", "CONFIRMED").strip().upper()
    if status not in {"CONFIRMED", "CRAFTING", "DISPATCHED", "DELIVERED"}:
        flash("Invalid order status.", "danger")
        return redirect(url_for("admin.dashboard"))
    if _store().update_order_status(order_id, status):
        flash(f"Order {order_id} updated to {status}.", "success")
    else:
        flash("Order not found.", "warning")
    return redirect(url_for("admin.dashboard"))
