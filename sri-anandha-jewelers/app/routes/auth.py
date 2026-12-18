"""Authentication, registration, logout, and patron account routes."""

from __future__ import annotations

from urllib.parse import urlparse

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.security import login_required
from app.services.auth_service import authenticate_user, register_user

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _store():
    return current_app.extensions["store"]


def _is_safe_next_url(target: str | None) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if g.current_user:
        return redirect(url_for("auth.profile"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "")
        email = request.form.get("email", "")
        phone = request.form.get("phone", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html", form_data=request.form), 400

        try:
            user = register_user(
                _store(),
                full_name=full_name,
                email=email,
                phone=phone,
                password=password,
                role="customer",  # Public registration is strictly scoped to customer role
            )
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("auth/register.html", form_data=request.form), 400

        session.clear()
        session["user_id"] = user["user_id"]
        session.permanent = True
        flash(
            f"Welcome to Sri Anandha Jewelers, {user['full_name']}. Your patron account is ready.",
            "success",
        )
        return redirect(url_for("main.exhibition"))

    return render_template("auth/register.html", form_data={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.current_user:
        return redirect(url_for("auth.profile"))

    next_url = request.args.get("next") or request.form.get("next") or ""

    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        user = authenticate_user(_store(), email=email, password=password)
        if not user:
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html", next_url=next_url, email=email), 401

        session.clear()
        session["user_id"] = user["user_id"]
        session.permanent = True
        flash(f"Namaskaram, {user['full_name']}. Welcome back.", "success")

        if _is_safe_next_url(next_url):
            return redirect(next_url)
        if user.get("role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.index"))

    return render_template("auth/login.html", next_url=next_url, email="")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been safely signed out.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/profile")
@login_required
def profile():
    store = _store()
    user_id = g.current_user["user_id"]
    orders = store.list_user_orders(user_id)
    coupons = store.list_user_coupons(user_id)
    attempts = store.list_user_quiz_attempts(user_id)
    return render_template(
        "auth/profile.html",
        orders=orders,
        coupons=coupons,
        attempts=attempts,
    )
