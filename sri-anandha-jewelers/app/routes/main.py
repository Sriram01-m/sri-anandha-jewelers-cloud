"""Public exhibition, catalog, bridal studio, and health routes."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, g, jsonify, render_template, request

from app.services.catalog_service import (
    CATEGORIES,
    PAVILIONS,
    filter_jewelry,
)
from app.services.commerce_service import add_to_cart

main_bp = Blueprint("main", __name__)


def _store():
    return current_app.extensions["store"]


@main_bp.route("/")
def index():
    store = _store()
    all_items = store.list_jewelry()
    featured = [it for it in all_items if it.get("featured")][:6]
    if len(featured) < 6:
        featured = all_items[:6]

    wishlist_ids: set[str] = set()
    if g.current_user:
        wishlist_ids = set(store.get_wishlist_item_ids(g.current_user["user_id"]))

    return render_template(
        "index.html",
        featured_items=featured,
        pavilions=PAVILIONS,
        categories=CATEGORIES,
        wishlist_ids=wishlist_ids,
        total_pieces=len(all_items),
    )


@main_bp.route("/exhibition")
def exhibition():
    store = _store()
    active_pavilion = request.args.get("pavilion", "").strip()
    all_items = store.list_jewelry()
    filtered = filter_jewelry(all_items, pavilion=active_pavilion)

    wishlist_ids: set[str] = set()
    if g.current_user:
        wishlist_ids = set(store.get_wishlist_item_ids(g.current_user["user_id"]))

    return render_template(
        "exhibition.html",
        pavilions=PAVILIONS,
        active_pavilion=active_pavilion,
        items=filtered,
        wishlist_ids=wishlist_ids,
    )


@main_bp.route("/collections")
def collections():
    store = _store()
    category = request.args.get("category", "").strip()
    pavilion = request.args.get("pavilion", "").strip()
    query = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "featured").strip()
    raw_max = request.args.get("max_price", "").strip()
    max_price = int(raw_max) if raw_max.isdigit() else None

    all_items = store.list_jewelry()
    items = filter_jewelry(
        all_items,
        category=category,
        pavilion=pavilion,
        query=query,
        sort_by=sort_by,
        max_price=max_price,
    )

    wishlist_ids: set[str] = set()
    if g.current_user:
        wishlist_ids = set(store.get_wishlist_item_ids(g.current_user["user_id"]))

    return render_template(
        "collections.html",
        items=items,
        categories=CATEGORIES,
        pavilions=PAVILIONS,
        selected_category=category,
        selected_pavilion=pavilion,
        search_query=query,
        sort_by=sort_by,
        max_price=max_price or "",
        wishlist_ids=wishlist_ids,
    )


@main_bp.route("/jewelry/<item_id>")
def jewelry_detail(item_id: str):
    store = _store()
    item = store.get_jewelry(item_id)
    if not item:
        abort(404)

    all_items = store.list_jewelry()
    pairings = [
        it
        for it in all_items
        if it["item_id"] != item_id and it.get("bridal_slot") != item.get("bridal_slot")
    ][:3]

    in_wishlist = False
    if g.current_user:
        in_wishlist = item_id in set(store.get_wishlist_item_ids(g.current_user["user_id"]))

    pavilion_info = next(
        (p for p in PAVILIONS if p["id"] == item.get("pavilion")),
        PAVILIONS[0],
    )

    return render_template(
        "jewelry_detail.html",
        item=item,
        pavilion_info=pavilion_info,
        pairings=pairings,
        in_wishlist=in_wishlist,
    )


@main_bp.route("/bridal-studio")
def bridal_studio():
    store = _store()
    all_items = store.list_jewelry()
    slots = {
        "headpiece": [i for i in all_items if i.get("bridal_slot") == "headpiece"],
        "necklace": [i for i in all_items if i.get("bridal_slot") == "necklace"],
        "haram": [i for i in all_items if i.get("bridal_slot") == "haram"],
        "earrings": [i for i in all_items if i.get("bridal_slot") == "earrings"],
        "waistbelt": [i for i in all_items if i.get("bridal_slot") == "waistbelt"],
        "bangles": [i for i in all_items if i.get("bridal_slot") == "bangles"],
    }
    return render_template("bridal_studio.html", slots=slots)


@main_bp.route("/api/bridal-studio/add-set", methods=["POST"])
def add_bridal_set_to_cart():
    if not g.current_user:
        return jsonify({"ok": False, "error": "Please sign in to save your bridal trousseau to your bag."}), 401
    payload = request.get_json(silent=True) or {}
    item_ids = payload.get("item_ids", [])
    if not isinstance(item_ids, list) or not item_ids:
        return jsonify({"ok": False, "error": "Select at least one ornament in the studio."}), 400

    store = _store()
    added = 0
    for item_id in item_ids[:8]:
        try:
            add_to_cart(store, g.current_user["user_id"], str(item_id), 1)
            added += 1
        except ValueError:
            continue

    cart_count = sum(int(c.get("quantity", 1)) for c in store.get_cart_items(g.current_user["user_id"]))
    return jsonify({"ok": True, "added": added, "cart_count": cart_count})


@main_bp.route("/health")
def health():
    health_data = _store().health_check()
    status_code = 200 if health_data.get("status") == "healthy" else 503
    return jsonify({"app": "Sri Anandha Jewelers", **health_data}), status_code
