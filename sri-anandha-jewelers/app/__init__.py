"""Flask application factory for Sri Anandha Jewelers."""

from __future__ import annotations

from typing import Any

from flask import Flask, abort, g, render_template, request, session

from app.config import Config
from app.extensions import resolve_store
from app.repositories.base import DataStore
from app.routes.admin import admin_bp
from app.routes.auth import auth_bp
from app.routes.main import main_bp
from app.routes.quiz import quiz_bp
from app.routes.shop import shop_bp
from app.security import get_csrf_token, verify_csrf_token
from app.services.auth_service import sanitize_user_for_session
from app.services.catalog_service import ensure_seed_catalog


def _format_inr(value: int | float) -> str:
    """Format an integer amount with Indian numbering commas (e.g. 2,85,000)."""
    num = int(round(float(value or 0)))
    neg = num < 0
    s = str(abs(num))
    if len(s) <= 3:
        formatted = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        formatted = ",".join(reversed(parts)) + "," + last3
    return f"-₹{formatted}" if neg else f"₹{formatted}"


def create_app(
    config_object: type[Config] = Config,
    *,
    store: DataStore | None = None,
    seed_catalog: bool = True,
) -> Flask:
    """Create and configure the Sri Anandha Jewelers Flask application."""
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_object)

    resolved_store = store or resolve_store(app.config)
    app.extensions["store"] = resolved_store

    if seed_catalog:
        try:
            ensure_seed_catalog(resolved_store)
        except Exception:
            app.logger.warning("Skipping initial catalog seed (tables may need provisioning).")

    app.jinja_env.filters["inr"] = _format_inr
    app.jinja_env.globals["csrf_token"] = get_csrf_token

    @app.before_request
    def load_authenticated_user_and_check_csrf() -> None:
        g.current_user = None
        user_id = session.get("user_id")
        if user_id:
            try:
                user_record = resolved_store.get_user_by_id(user_id)
                if user_record:
                    g.current_user = sanitize_user_for_session(user_record)
                else:
                    session.pop("user_id", None)
            except Exception:
                g.current_user = None

        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            token = (
                request.form.get("csrf_token")
                or request.headers.get("X-CSRFToken")
                or (request.get_json(silent=True) or {}).get("csrf_token")
            )
            if not verify_csrf_token(token):
                abort(403, description="Invalid or missing CSRF token.")

    @app.context_processor
    def inject_navigation_counts() -> dict[str, Any]:
        cart_count = 0
        wishlist_count = 0
        if g.get("current_user"):
            uid = g.current_user["user_id"]
            try:
                cart_count = sum(
                    int(c.get("quantity", 1)) for c in resolved_store.get_cart_items(uid)
                )
                wishlist_count = len(resolved_store.get_wishlist_item_ids(uid))
            except Exception:
                pass
        return {
            "current_user": g.get("current_user"),
            "cart_count": cart_count,
            "wishlist_count": wishlist_count,
            "storage_backend": resolved_store.backend_name,
        }

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data:; "
            "script-src 'self' 'unsafe-inline';",
        )
        return response

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(admin_bp)

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html", message=getattr(error, "description", "")), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("errors/500.html"), 500

    return app
