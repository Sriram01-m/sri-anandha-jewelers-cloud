"""Amazon DynamoDB repository powered by boto3 (EC2 IAM Role / endpoint URL)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError


def _to_dynamo(value: Any) -> Any:
    """Recursively convert Python floats/ints to Decimal for DynamoDB serialization."""
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, list):
        return [_to_dynamo(v) for v in value]
    if isinstance(value, dict):
        return {k: _to_dynamo(v) for k, v in value.items()}
    return value


def _from_dynamo(value: Any) -> Any:
    """Recursively convert DynamoDB Decimal numbers back to int or float."""
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, list):
        return [_from_dynamo(v) for v in value]
    if isinstance(value, dict):
        return {k: _from_dynamo(v) for k, v in value.items()}
    return value


class DynamoDBStore:
    """Production persistence layer using Amazon DynamoDB via boto3."""

    backend_name = "dynamodb"

    def __init__(
        self,
        region_name: str,
        table_prefix: str = "SriAnandha_",
        endpoint_url: str | None = None,
    ) -> None:
        self.region_name = region_name
        self.table_prefix = table_prefix
        self.endpoint_url = endpoint_url

        kwargs: dict[str, Any] = {"region_name": region_name}
        if endpoint_url:
            kwargs["endpoint_url"] = endpoint_url

        self.resource = boto3.resource("dynamodb", **kwargs)
        self.client = self.resource.meta.client

        self.users_table = self.resource.Table(f"{table_prefix}Users")
        self.jewelry_table = self.resource.Table(f"{table_prefix}Jewelry")
        self.wishlists_table = self.resource.Table(f"{table_prefix}Wishlists")
        self.carts_table = self.resource.Table(f"{table_prefix}Carts")
        self.coupons_table = self.resource.Table(f"{table_prefix}Coupons")
        self.orders_table = self.resource.Table(f"{table_prefix}Orders")
        self.quiz_table = self.resource.Table(f"{table_prefix}QuizAttempts")

    def health_check(self) -> dict[str, Any]:
        """Verify DynamoDB connectivity and table status using IAM/boto3 credentials."""
        try:
            resp = self.client.describe_table(TableName=self.jewelry_table.name)
            status = resp.get("Table", {}).get("TableStatus", "UNKNOWN")
            return {
                "backend": self.backend_name,
                "region": self.region_name,
                "endpoint_url": self.endpoint_url or "aws-default",
                "table_prefix": self.table_prefix,
                "status": "healthy" if status == "ACTIVE" else status,
            }
        except ClientError as exc:
            return {
                "backend": self.backend_name,
                "region": self.region_name,
                "status": "degraded",
                "error": exc.response.get("Error", {}).get("Code", "ClientError"),
            }

    # --- Users ---
    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        resp = self.users_table.get_item(Key={"user_id": user_id})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        resp = self.users_table.query(
            IndexName="EmailIndex",
            KeyConditionExpression=Key("email").eq(email.lower()),
            Limit=1,
        )
        items = resp.get("Items", [])
        return _from_dynamo(items[0]) if items else None

    def create_user(self, user: dict[str, Any]) -> dict[str, Any]:
        self.users_table.put_item(
            Item=_to_dynamo(user),
            ConditionExpression="attribute_not_exists(user_id)",
        )
        return user

    # --- Jewelry Catalog & Exhibition ---
    def list_jewelry(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        resp = self.jewelry_table.scan()
        items.extend(resp.get("Items", []))
        while "LastEvaluatedKey" in resp:
            resp = self.jewelry_table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
            items.extend(resp.get("Items", []))
        decoded = [_from_dynamo(it) for it in items]
        decoded.sort(key=lambda x: (not x.get("featured", False), x.get("name", "")))
        return decoded

    def get_jewelry(self, item_id: str) -> dict[str, Any] | None:
        resp = self.jewelry_table.get_item(Key={"item_id": item_id})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def upsert_jewelry(self, item: dict[str, Any]) -> dict[str, Any]:
        self.jewelry_table.put_item(Item=_to_dynamo(item))
        return item

    def delete_jewelry(self, item_id: str) -> bool:
        resp = self.jewelry_table.delete_item(
            Key={"item_id": item_id},
            ReturnValues="ALL_OLD",
        )
        return "Attributes" in resp

    def decrement_stock(self, item_id: str, quantity: int) -> bool:
        try:
            self.jewelry_table.update_item(
                Key={"item_id": item_id},
                UpdateExpression="SET stock_count = stock_count - :qty",
                ConditionExpression="attribute_exists(item_id) AND stock_count >= :qty",
                ExpressionAttributeValues={":qty": Decimal(quantity)},
            )
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise

    # --- Wishlists ---
    def get_wishlist_item_ids(self, user_id: str) -> list[str]:
        resp = self.wishlists_table.query(
            KeyConditionExpression=Key("user_id").eq(user_id)
        )
        return [it["item_id"] for it in resp.get("Items", [])]

    def add_wishlist_item(self, user_id: str, item_id: str, added_at: str) -> None:
        self.wishlists_table.put_item(
            Item={"user_id": user_id, "item_id": item_id, "added_at": added_at}
        )

    def remove_wishlist_item(self, user_id: str, item_id: str) -> None:
        self.wishlists_table.delete_item(Key={"user_id": user_id, "item_id": item_id})

    # --- Carts ---
    def get_cart_items(self, user_id: str) -> list[dict[str, Any]]:
        resp = self.carts_table.query(
            KeyConditionExpression=Key("user_id").eq(user_id)
        )
        return [_from_dynamo(it) for it in resp.get("Items", [])]

    def set_cart_item(self, user_id: str, item_id: str, quantity: int, now_iso: str) -> None:
        self.carts_table.put_item(
            Item=_to_dynamo(
                {
                    "user_id": user_id,
                    "item_id": item_id,
                    "quantity": quantity,
                    "updated_at": now_iso,
                }
            )
        )

    def remove_cart_item(self, user_id: str, item_id: str) -> None:
        self.carts_table.delete_item(Key={"user_id": user_id, "item_id": item_id})

    def clear_cart(self, user_id: str) -> None:
        items = self.get_cart_items(user_id)
        if not items:
            return
        with self.carts_table.batch_writer() as batch:
            for item in items:
                batch.delete_item(Key={"user_id": user_id, "item_id": item["item_id"]})

    # --- Coupons ---
    def create_coupon(self, coupon: dict[str, Any]) -> dict[str, Any]:
        self.coupons_table.put_item(
            Item=_to_dynamo(coupon),
            ConditionExpression="attribute_not_exists(coupon_code)",
        )
        return coupon

    def get_coupon(self, coupon_code: str) -> dict[str, Any] | None:
        resp = self.coupons_table.get_item(Key={"coupon_code": coupon_code.upper()})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def list_user_coupons(self, user_id: str) -> list[dict[str, Any]]:
        resp = self.coupons_table.query(
            IndexName="UserCouponsIndex",
            KeyConditionExpression=Key("user_id").eq(user_id),
            ScanIndexForward=False,
        )
        return [_from_dynamo(it) for it in resp.get("Items", [])]

    def mark_coupon_used(self, coupon_code: str, user_id: str, order_id: str) -> bool:
        try:
            self.coupons_table.update_item(
                Key={"coupon_code": coupon_code.upper()},
                UpdateExpression="SET is_used = :true, used_order_id = :oid",
                ConditionExpression=(
                    Attr("user_id").eq(user_id) & Attr("is_used").eq(False)
                ),
                ExpressionAttributeValues={":true": True, ":oid": order_id},
            )
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise

    # --- Quiz Attempts ---
    def create_quiz_attempt(self, attempt: dict[str, Any]) -> dict[str, Any]:
        self.quiz_table.put_item(Item=_to_dynamo(attempt))
        return attempt

    def list_user_quiz_attempts(self, user_id: str) -> list[dict[str, Any]]:
        resp = self.quiz_table.query(
            IndexName="UserQuizIndex",
            KeyConditionExpression=Key("user_id").eq(user_id),
            ScanIndexForward=False,
        )
        return [_from_dynamo(it) for it in resp.get("Items", [])]

    # --- Orders ---
    def create_order(self, order: dict[str, Any]) -> dict[str, Any]:
        self.orders_table.put_item(
            Item=_to_dynamo(order),
            ConditionExpression="attribute_not_exists(order_id)",
        )
        return order

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        resp = self.orders_table.get_item(Key={"order_id": order_id})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def list_user_orders(self, user_id: str) -> list[dict[str, Any]]:
        resp = self.orders_table.query(
            IndexName="UserOrdersIndex",
            KeyConditionExpression=Key("user_id").eq(user_id),
            ScanIndexForward=False,
        )
        return [_from_dynamo(it) for it in resp.get("Items", [])]

    def list_all_orders(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        resp = self.orders_table.scan()
        items.extend(resp.get("Items", []))
        while "LastEvaluatedKey" in resp:
            resp = self.orders_table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
            items.extend(resp.get("Items", []))
        decoded = [_from_dynamo(it) for it in items]
        decoded.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return decoded

    def update_order_status(self, order_id: str, status: str) -> bool:
        try:
            self.orders_table.update_item(
                Key={"order_id": order_id},
                UpdateExpression="SET #st = :status",
                ConditionExpression="attribute_exists(order_id)",
                ExpressionAttributeNames={"#st": "status"},
                ExpressionAttributeValues={":status": status},
            )
            return True
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                return False
            raise
