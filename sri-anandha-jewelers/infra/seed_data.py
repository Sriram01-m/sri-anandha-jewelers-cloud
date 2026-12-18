"""Idempotent seed script for Sri Anandha Jewelers catalog and Curator RBAC account."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import Config  # noqa: E402
from app.extensions import resolve_store  # noqa: E402
from app.services.auth_service import register_user  # noqa: E402
from app.services.catalog_service import ensure_seed_catalog  # noqa: E402


def seed_all() -> None:
    cfg = {
        "STORAGE_MODE": os.getenv("STORAGE_MODE", Config.STORAGE_MODE),
        "AWS_REGION": os.getenv("AWS_REGION", Config.AWS_REGION),
        "DYNAMODB_TABLE_PREFIX": os.getenv("DYNAMODB_TABLE_PREFIX", Config.DYNAMODB_TABLE_PREFIX),
        "DYNAMODB_ENDPOINT_URL": os.getenv("DYNAMODB_ENDPOINT_URL") or None,
        "LOCAL_DATA_DIR": Config.LOCAL_DATA_DIR,
    }
    store = resolve_store(cfg)
    ensure_seed_catalog(store)
    print(f"[OK] Seeded catalog in backend: {store.backend_name}")

    admin_email = os.getenv("SEED_ADMIN_EMAIL", "curator@srianandhajewelers.com")
    admin_password = os.getenv("SEED_ADMIN_PASSWORD", "ChangeMe!Curator2026")
    if not store.get_user_by_email(admin_email):
        register_user(
            store,
            full_name="Anandha Chief Curator",
            email=admin_email,
            phone="+91 98400 00916",
            password=admin_password,
            role="admin",
        )
        print(f"[CREATED] Curator admin account: {admin_email}")
    else:
        print(f"[OK] Curator admin account already exists: {admin_email}")


if __name__ == "__main__":
    seed_all()
