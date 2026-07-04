"""
Configuration classes for development, testing, and production.
Loaded by the application factory via config_map[env].
"""

import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    """Shared settings for all environments."""

    # ── Security ──────────────────────────────────────────────────────────────
    SECRET_KEY                       = os.getenv("SECRET_KEY", "change-me-in-production")
    JWT_SECRET_KEY                   = os.getenv("JWT_SECRET_KEY", "change-jwt-secret")
    JWT_ACCESS_TOKEN_EXPIRES         = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES        = timedelta(days=30)
    BCRYPT_LOG_ROUNDS                = 12

    # ── Database ──────────────────────────────────────────────────────────────
    SQLALCHEMY_TRACK_MODIFICATIONS   = False
    SQLALCHEMY_ENGINE_OPTIONS        = {
        "pool_pre_ping": True,
        "pool_recycle":  300,
    }

    # ── ML Model ──────────────────────────────────────────────────────────────
    MODEL_PATH                       = os.getenv(
        "MODEL_PATH",
        os.path.join(os.path.dirname(__file__), "..", "..", "ml_model", "model.pkl")
    )
    VECTORIZER_PATH                  = os.getenv(
        "VECTORIZER_PATH",
        os.path.join(os.path.dirname(__file__), "..", "..", "ml_model", "vectorizer.pkl")
    )

    # ── SMTP (for email alerts) ───────────────────────────────────────────────
    MAIL_SERVER                      = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT                        = int(os.getenv("MAIL_PORT", 587))
    MAIL_USE_TLS                     = True
    MAIL_USERNAME                    = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD                    = os.getenv("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER              = os.getenv("MAIL_DEFAULT_SENDER", "phishguard@example.com")
    ALERTS_ENABLED                   = os.getenv("ALERTS_ENABLED", "false").lower() == "true"


class DevelopmentConfig(BaseConfig):
    DEBUG                            = True
    SQLALCHEMY_DATABASE_URI          = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://root:password@localhost:3306/phishguard_dev"
    )


class TestingConfig(BaseConfig):
    TESTING                          = True
    SQLALCHEMY_DATABASE_URI          = "sqlite:///:memory:"
    BCRYPT_LOG_ROUNDS                = 4     # faster hashing in tests
    JWT_ACCESS_TOKEN_EXPIRES         = timedelta(minutes=5)


class ProductionConfig(BaseConfig):
    DEBUG                            = False
    SQLALCHEMY_DATABASE_URI          = os.getenv("DATABASE_URL")
    SQLALCHEMY_ENGINE_OPTIONS        = {
        **BaseConfig.SQLALCHEMY_ENGINE_OPTIONS,
        "pool_size":    10,
        "max_overflow": 20,
    }


config_map = {
    "development": DevelopmentConfig,
    "testing":     TestingConfig,
    "production":  ProductionConfig,
}
