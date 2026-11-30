"""
Application configuration for SignBridge AI Flask backend.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")


class Config:
    """Base configuration loaded from environment variables with safe defaults."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "signbridge-ai-dev-secret-key-2026")
    JWT_EXPIRY_HOURS = int(os.environ.get("JWT_EXPIRY_HOURS", "24"))
    PORT = int(os.environ.get("PORT", "5000"))
    DEBUG = os.environ.get("FLASK_DEBUG", "True").lower() in ("1", "true", "yes")

    DATABASE_PATH = str(
        Path(os.environ.get("DATABASE_PATH", BASE_DIR / "database" / "signbridge.db"))
        if os.path.isabs(os.environ.get("DATABASE_PATH", ""))
        else BASE_DIR / os.environ.get("DATABASE_PATH", "database/signbridge.db")
    )

    MODEL_PATH = str(
        Path(os.environ.get("MODEL_PATH", BASE_DIR / "ml" / "gesture_model.pkl"))
        if os.path.isabs(os.environ.get("MODEL_PATH", ""))
        else BASE_DIR / os.environ.get("MODEL_PATH", "ml/gesture_model.pkl")
    )
    MODEL_META_PATH = str(
        Path(os.environ.get("MODEL_META_PATH", BASE_DIR / "ml" / "model_metadata.json"))
        if os.path.isabs(os.environ.get("MODEL_META_PATH", ""))
        else BASE_DIR / os.environ.get("MODEL_META_PATH", "ml/model_metadata.json")
    )
    DATASET_DIR = str(BASE_DIR / "ml" / "dataset")

    MIN_CONFIDENCE_THRESHOLD = float(
        os.environ.get("MIN_CONFIDENCE_THRESHOLD", "0.45")
    )

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        ).split(",")
        if origin.strip()
    ]


class TestConfig(Config):
    """Isolated test configuration using temporary database."""

    TESTING = True
    DEBUG = False
