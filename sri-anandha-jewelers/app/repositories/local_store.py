"""Thread-safe JSON-backed local repository mirroring DynamoDB tables for offline development."""

from __future__ import annotations

import json
import threading
from copy import deepcopy
from pathlib import Path
from typing import Any


class LocalStore:
    """Offline JSON-persisted store implementing the same contract as DynamoDBStore."""

    backend_name = "local-json"

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "sri_anandha_local_db.json"
        self._lock = threading.RLock()
        self._ensure_file()

    def _default_state(self) -> dict[str, Any]:
        return {
            "users": {},
            "jewelry": {},
            "wishlists": {},
            "carts": {},
            "coupons": {},
            "orders": {},
            "quiz_attempts": {},
        }

    def _ensure_file(self) -> None:
        if not self.db_path.exists():
            self.db_path.write_text(json.dumps(self._default_state(), indent=2), encoding="utf-8")

    def _read(self) -> dict[str, Any]:
        self._ensure_file()
        return json.loads(self.db_path.read_text(encoding="utf-8"))

    def _write(self, data: dict[str, Any]) -> None:
        tmp = self.db_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.db_path)

    def health_check(self) -> dict[str, Any]:
        return {
            "backend": self.backend_name,
            "path": str(self.db_path),
            "status": "healthy",
        }

    # --- Users ---
    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        with self._lock:
            return deepcopy(self._read()["users"].get(user_id))

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        target = email.lower()
        with self._lock:
            for user in self._read()["users"].values():
                if user.get("email", "").lower() == target:
                    return deepcopy(user)
            return None

    def create_user(self, user: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            if user["user_id"] in data["users"]:
                raise ValueError("User already exists")
            data["users"][user["user_id"]] = deepcopy(user)
            self._write(data)
            return deepcopy(user)

    # --- Jewelry ---
    def list_jewelry(self) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self._read()["jewelry"].values())
            items.sort(key=lambda x: (not x.get("featured", False), x.get("name", "")))
            return deepcopy(items)

    def get_jewelry(self, item_id: str) -> dict[str, Any] | None:
        with self._lock:
            return deepcopy(self._read()["jewelry"].get(item_id))

    def upsert_jewelry(self, item: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            data["jewelry"][item["item_id"]] = deepcopy(item)
            self._write(data)
            return deepcopy(item)

    def delete_jewelry(self, item_id: str) -> bool:
        with self._lock:
            data = self._read()
            if item_id not in data["jewelry"]:
                return False
            del data["jewelry"][item_id]
            self._write(data)
            return True

    def decrement_stock(self, item_id: str, quantity: int) -> bool:
        with self._lock:
            data = self._read()
            item = data["jewelry"].get(item_id)
            if not item or int(item.get("stock_count", 0)) < quantity:
                return False
            item["stock_count"] = int(item["stock_count"]) - quantity
            self._write(data)
            return True

    # --- Wishlists ---
    def get_wishlist_item_ids(self, user_id: str) -> list[str]:
        with self._lock:
            user_wl = self._read()["wishlists"].get(user_id, {})
            return list(user_wl.keys())

    def add_wishlist_item(self, user_id: str, item_id: str, added_at: str) -> None:
        with self._lock:
            data = self._read()
            data["wishlists"].setdefault(user_id, {})[item_id] = {
                "user_id": user_id,
                "item_id": item_id,
                "added_at": added_at,
            }
            self._write(data)

    def remove_wishlist_item(self, user_id: str, item_id: str) -> None:
        with self._lock:
            data = self._read()
            user_wl = data["wishlists"].get(user_id, {})
            user_wl.pop(item_id, None)
            self._write(data)

    # --- Carts ---
    def get_cart_items(self, user_id: str) -> list[dict[str, Any]]:
        with self._lock:
            user_cart = self._read()["carts"].get(user_id, {})
            return deepcopy(list(user_cart.values()))

    def set_cart_item(self, user_id: str, item_id: str, quantity: int, now_iso: str) -> None:
        with self._lock:
            data = self._read()
            data["carts"].setdefault(user_id, {})[item_id] = {
                "user_id": user_id,
                "item_id": item_id,
                "quantity": quantity,
                "updated_at": now_iso,
            }
            self._write(data)

    def remove_cart_item(self, user_id: str, item_id: str) -> None:
        with self._lock:
            data = self._read()
            data["carts"].get(user_id, {}).pop(item_id, None)
            self._write(data)

    def clear_cart(self, user_id: str) -> None:
        with self._lock:
            data = self._read()
            data["carts"].pop(user_id, None)
            self._write(data)

    # --- Coupons ---
    def create_coupon(self, coupon: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            code = coupon["coupon_code"].upper()
            if code in data["coupons"]:
                raise ValueError("Coupon already exists")
            data["coupons"][code] = deepcopy(coupon)
            self._write(data)
            return deepcopy(coupon)

    def get_coupon(self, coupon_code: str) -> dict[str, Any] | None:
        with self._lock:
            return deepcopy(self._read()["coupons"].get(coupon_code.upper()))

    def list_user_coupons(self, user_id: str) -> list[dict[str, Any]]:
        with self._lock:
            coupons = [
                c for c in self._read()["coupons"].values() if c.get("user_id") == user_id
            ]
            coupons.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return deepcopy(coupons)

    def mark_coupon_used(self, coupon_code: str, user_id: str, order_id: str) -> bool:
        with self._lock:
            data = self._read()
            coupon = data["coupons"].get(coupon_code.upper())
            if not coupon or coupon.get("user_id") != user_id or coupon.get("is_used"):
                return False
            coupon["is_used"] = True
            coupon["used_order_id"] = order_id
            self._write(data)
            return True

    # --- Quiz Attempts ---
    def create_quiz_attempt(self, attempt: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            data["quiz_attempts"][attempt["attempt_id"]] = deepcopy(attempt)
            self._write(data)
            return deepcopy(attempt)

    def list_user_quiz_attempts(self, user_id: str) -> list[dict[str, Any]]:
        with self._lock:
            attempts = [
                a for a in self._read()["quiz_attempts"].values() if a.get("user_id") == user_id
            ]
            attempts.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return deepcopy(attempts)

    # --- Orders ---
    def create_order(self, order: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            data = self._read()
            data["orders"][order["order_id"]] = deepcopy(order)
            self._write(data)
            return deepcopy(order)

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        with self._lock:
            return deepcopy(self._read()["orders"].get(order_id))

    def list_user_orders(self, user_id: str) -> list[dict[str, Any]]:
        with self._lock:
            orders = [
                o for o in self._read()["orders"].values() if o.get("user_id") == user_id
            ]
            orders.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return deepcopy(orders)

    def list_all_orders(self) -> list[dict[str, Any]]:
        with self._lock:
            orders = list(self._read()["orders"].values())
            orders.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return deepcopy(orders)

    def update_order_status(self, order_id: str, status: str) -> bool:
        with self._lock:
            data = self._read()
            order = data["orders"].get(order_id)
            if not order:
                return False
            order["status"] = status
            self._write(data)
            return True
