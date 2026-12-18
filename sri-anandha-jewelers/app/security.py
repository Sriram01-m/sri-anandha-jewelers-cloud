"""Security utilities: password hashing, HMAC CSRF tokens, RBAC decorators, and input sanitization."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from functools import wraps
from typing import Callable

from flask import abort, current_app, flash, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{8,18}$")


def hash_password(plain_password: str) -> str:
    """Hash a password using Werkzeug's PBKDF2-HMAC-SHA256 with per-user salt."""
    return generate_password_hash(plain_password, method="pbkdf2:sha256:600000", salt_length=16)


def verify_password(password_hash: str, plain_password: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    if not password_hash or not plain_password:
        return False
    return check_password_hash(password_hash, plain_password)


def validate_email(email: str) -> str:
    """Normalize and validate an email address."""
    cleaned = (email or "").strip().lower()
    if not EMAIL_RE.match(cleaned) or len(cleaned) > 120:
        raise ValueError("Please enter a valid email address.")
    return cleaned


def validate_password_strength(password: str) -> None:
    """Enforce baseline password complexity for customer and curator accounts."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise ValueError("Password must include at least one letter and one number.")


def validate_phone(phone: str) -> str:
    """Validate and clean phone number input."""
    cleaned = (phone or "").strip()
    if not PHONE_RE.match(cleaned):
        raise ValueError("Please enter a valid 10-digit phone number.")
    return cleaned


def sanitize_text(value: str, max_length: int = 250) -> str:
    """Strip control characters and bound string length."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", (value or "").strip())
    return cleaned[:max_length]


def get_csrf_token() -> str:
    """Generate or retrieve a per-session HMAC-signed CSRF token."""
    if "_csrf_secret" not in session:
        session["_csrf_secret"] = secrets.token_hex(24)
    secret_key = current_app.config["SECRET_KEY"].encode("utf-8")
    msg = session["_csrf_secret"].encode("utf-8")
    return hmac.new(secret_key, msg, hashlib.sha256).hexdigest()


def verify_csrf_token(submitted_token: str | None) -> bool:
    """Validate submitted CSRF token in constant time."""
    if not current_app.config.get("WTF_CSRF_ENABLED", True):
        return True
    if not submitted_token or "_csrf_secret" not in session:
        return False
    expected = get_csrf_token()
    return hmac.compare_digest(expected, submitted_token)


def login_required(view: Callable) -> Callable:
    """Require an authenticated user in g.current_user."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("current_user") is None:
            if request.is_json or request.path.startswith("/api/"):
                return {"ok": False, "error": "Authentication required."}, 401
            flash("Please sign in to access this feature.", "warning")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)

    return wrapped


def roles_required(*allowed_roles: str) -> Callable:
    """Enforce application-level Role-Based Access Control (RBAC)."""

    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = g.get("current_user")
            if user is None:
                if request.is_json or request.path.startswith("/api/"):
                    return {"ok": False, "error": "Authentication required."}, 401
                flash("Please sign in to continue.", "warning")
                return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
            if user.get("role") not in allowed_roles:
                if request.is_json or request.path.startswith("/api/"):
                    return {"ok": False, "error": "Forbidden: insufficient role privileges."}, 403
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
