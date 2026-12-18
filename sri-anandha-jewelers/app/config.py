"""Application configuration for Sri Anandha Jewelers."""

from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration shared across environments."""

    APP_NAME = "Sri Anandha Jewelers"
    APP_TAGLINE = "Virtual Jewelry Exhibition & Bridal Heritage Store"

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "dev-only-change-in-production-sri-anandha-2026-heritage-key",
    )
    WTF_CSRF_ENABLED = os.getenv("WTF_CSRF_ENABLED", "True").lower() == "true"

    # Storage & AWS DynamoDB settings
    STORAGE_MODE = os.getenv("STORAGE_MODE", "auto").lower()  # aws | local | auto
    AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
    DYNAMODB_TABLE_PREFIX = os.getenv("DYNAMODB_TABLE_PREFIX", "SriAnandha_")
    DYNAMODB_ENDPOINT_URL = os.getenv("DYNAMODB_ENDPOINT_URL") or None
    LOCAL_DATA_DIR = Path(
        os.getenv("LOCAL_DATA_DIR", str(BASE_DIR / "local_data"))
    )

    # Session & Cookie Security
    SESSION_COOKIE_NAME = "sri_anandha_session"
    SESSION_COOKIE_HTTPONLY = os.getenv("SESSION_COOKIE_HTTPONLY", "True").lower() == "true"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "False").lower() == "true"
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=int(os.getenv("PERMANENT_SESSION_LIFETIME_MINUTES", "120"))
    )

    # Commerce Constants
    GST_RATE = 0.03  # 3% standard Indian gold/jewelry GST
    INSURED_SHIPPING_THRESHOLD_INR = 150000
    INSURED_SHIPPING_FEE_INR = 1500


class ProductionConfig(Config):
    """Production configuration for AWS EC2 deployment."""

    STORAGE_MODE = os.getenv("STORAGE_MODE", "aws").lower()
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "True").lower() == "true"


class TestingConfig(Config):
    """Test configuration."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    STORAGE_MODE = "aws"
    AWS_REGION = "ap-south-1"
    DYNAMODB_TABLE_PREFIX = "SriAnandhaTest_"
