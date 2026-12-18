"""Extension initialization and DynamoDB/LocalStore resolution."""

from __future__ import annotations

import logging
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.repositories.base import DataStore
from app.repositories.dynamo_store import DynamoDBStore
from app.repositories.local_store import LocalStore

logger = logging.getLogger(__name__)


def resolve_store(app_config: dict[str, Any]) -> DataStore:
    """Select DynamoDBStore (EC2 IAM / endpoint) or LocalStore based on STORAGE_MODE."""
    mode = str(app_config.get("STORAGE_MODE", "auto")).lower()
    region = app_config.get("AWS_REGION", "ap-south-1")
    prefix = app_config.get("DYNAMODB_TABLE_PREFIX", "SriAnandha_")
    endpoint_url = app_config.get("DYNAMODB_ENDPOINT_URL")

    if mode == "local":
        return LocalStore(app_config["LOCAL_DATA_DIR"])

    if mode == "aws":
        return DynamoDBStore(region_name=region, table_prefix=prefix, endpoint_url=endpoint_url)

    # Auto mode: prefer DynamoDB if endpoint_url is set or boto3 finds credentials (e.g. EC2 IAM role)
    try:
        has_creds = bool(endpoint_url) or (boto3.Session().get_credentials() is not None)
        if has_creds:
            dynamo = DynamoDBStore(
                region_name=region, table_prefix=prefix, endpoint_url=endpoint_url
            )
            health = dynamo.health_check()
            if health.get("status") == "healthy":
                return dynamo
            logger.info("DynamoDB unreachable in auto mode (%s); falling back to LocalStore.", health)
    except (BotoCoreError, ClientError, Exception) as exc:
        logger.info("Auto store fallback to LocalStore: %s", exc)

    return LocalStore(app_config["LOCAL_DATA_DIR"])
