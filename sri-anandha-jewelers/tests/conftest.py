"""Shared pytest fixtures backed by Moto @mock_aws Amazon DynamoDB."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.config import TestingConfig  # noqa: E402
from app.repositories.dynamo_store import DynamoDBStore  # noqa: E402
from app.services.auth_service import register_user  # noqa: E402
from infra.create_tables import ensure_tables  # noqa: E402


@pytest.fixture
def dynamo_store():
    """Spin up mocked AWS DynamoDB tables and yield a real boto3 DynamoDBStore."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = TestingConfig.AWS_REGION

    with mock_aws():
        ensure_tables(
            region_name=TestingConfig.AWS_REGION,
            table_prefix=TestingConfig.DYNAMODB_TABLE_PREFIX,
            endpoint_url=None,
        )
        yield DynamoDBStore(
            region_name=TestingConfig.AWS_REGION,
            table_prefix=TestingConfig.DYNAMODB_TABLE_PREFIX,
        )


@pytest.fixture
def app(dynamo_store):
    flask_app = create_app(TestingConfig, store=dynamo_store, seed_catalog=True)
    return flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def customer_user(dynamo_store):
    return register_user(
        dynamo_store,
        full_name="Meenakshi Sundaram",
        email="meenakshi@example.com",
        phone="+91 98401 11223",
        password="BridalGold2026",
        role="customer",
    )


@pytest.fixture
def admin_user(dynamo_store):
    return register_user(
        dynamo_store,
        full_name="Chief Curator",
        email="curator@srianandhajewelers.com",
        phone="+91 98400 00916",
        password="CuratorPass2026",
        role="admin",
    )
