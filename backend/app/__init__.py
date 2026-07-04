"""
Application factory — wires together all blueprints, extensions, and config.
"""

from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import logging
import os

# ── Extension singletons (imported by other modules) ──────────────────────────
db      = SQLAlchemy()
jwt     = JWTManager()
bcrypt  = Bcrypt()
limiter = Limiter(key_func=get_remote_address)

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


def create_app(env: str = "development") -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)

    # ── Config ────────────────────────────────────────────────────────────────
    from app.config import config_map
    app.config.from_object(config_map[env])

    # ── Extensions ────────────────────────────────────────────────────────────
    db.init_app(app)
    jwt.init_app(app)
    bcrypt.init_app(app)
    limiter.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "*")}})

    # ── Blueprints ────────────────────────────────────────────────────────────
    from app.auth.routes   import auth_bp
    from app.ml.routes     import ml_bp
    from app.crm.routes    import crm_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(ml_bp,   url_prefix="/api")
    app.register_blueprint(crm_bp,  url_prefix="/api")

    # ── Global error handlers ─────────────────────────────────────────────────
    @app.errorhandler(404)
    def not_found(_e):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(422)
    def unprocessable(_e):
        return jsonify({"error": "Unprocessable entity"}), 422

    @app.errorhandler(429)
    def rate_limited(_e):
        return jsonify({"error": "Too many requests — slow down"}), 429

    @app.errorhandler(500)
    def server_error(e):
        logger.error("Internal server error: %s", e)
        return jsonify({"error": "Internal server error"}), 500

    # ── JWT error handlers ────────────────────────────────────────────────────
    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_data):
        return jsonify({"error": "Token has expired"}), 401

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return jsonify({"error": "Invalid token"}), 401

    @jwt.unauthorized_loader
    def missing_token(_reason):
        return jsonify({"error": "Authorization token required"}), 401

    # ── Create tables (dev only — use Alembic in prod) ────────────────────────
    with app.app_context():
        db.create_all()
        logger.info("Database tables ready  [env=%s]", env)

    return app
