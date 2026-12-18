"""Authentication and Role-Based Access Control (RBAC) service."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.repositories.base import DataStore
from app.security import (
    hash_password,
    sanitize_text,
    validate_email,
    validate_password_strength,
    validate_phone,
    verify_password,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def register_user(
    store: DataStore,
    *,
    full_name: str,
    email: str,
    phone: str,
    password: str,
    role: str = "customer",
) -> dict[str, Any]:
    """Validate input, enforce unique email, hash password, and create user."""
    cleaned_name = sanitize_text(full_name, max_length=80)
    if len(cleaned_name) < 2:
        raise ValueError("Full name must be at least 2 characters.")

    cleaned_email = validate_email(email)
    cleaned_phone = validate_phone(phone)
    validate_password_strength(password)

    if store.get_user_by_email(cleaned_email):
        raise ValueError("An account with this email already exists.")

    safe_role = role if role in {"customer", "admin"} else "customer"
    user = {
        "user_id": f"USR-{uuid.uuid4().hex[:12].upper()}",
        "full_name": cleaned_name,
        "email": cleaned_email,
        "phone": cleaned_phone,
        "password_hash": hash_password(password),
        "role": safe_role,
        "created_at": _now_iso(),
    }
    store.create_user(user)
    return sanitize_user_for_session(user)


def authenticate_user(store: DataStore, *, email: str, password: str) -> dict[str, Any] | None:
    """Authenticate credentials and return sanitized user profile if valid."""
    cleaned_email = (email or "").strip().lower()
    if not cleaned_email or not password:
        return None
    user = store.get_user_by_email(cleaned_email)
    if not user:
        return None
    if not verify_password(user.get("password_hash", ""), password):
        return None
    return sanitize_user_for_session(user)


def sanitize_user_for_session(user: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of user metadata stripped of password_hash."""
    return {
        "user_id": user["user_id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "phone": user.get("phone", ""),
        "role": user.get("role", "customer"),
        "created_at": user.get("created_at", ""),
    }
