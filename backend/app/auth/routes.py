"""
Authentication Blueprint
Routes: /api/auth/register  /api/auth/login  /api/auth/refresh  /api/auth/me
"""

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity
)
from datetime import datetime, timezone
from email_validator import validate_email, EmailNotValidError

from app        import db, bcrypt
from app.models import User
from app.utils.validators import validate_password_strength

auth_bp = Blueprint("auth", __name__)


# ── Register ──────────────────────────────────────────────────────────────────

@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Create a new user account.

    Body (JSON):
        email     str  required
        password  str  required  (min 8 chars, 1 digit, 1 upper)
        full_name str  optional
        role      str  optional  (default "user"; only "admin" if secret header present)
    """
    data = request.get_json(silent=True) or {}

    # ── Validate email ────────────────────────────────────────────────────────
    try:
        valid = validate_email(data.get("email", ""))
        email = valid.email.lower()
    except EmailNotValidError as exc:
        return jsonify({"error": f"Invalid email: {exc}"}), 400

    # ── Validate password ─────────────────────────────────────────────────────
    password = data.get("password", "")
    pw_error = validate_password_strength(password)
    if pw_error:
        return jsonify({"error": pw_error}), 400

    # ── Check duplicate ───────────────────────────────────────────────────────
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    # ── Role assignment (admin only via secret header) ────────────────────────
    role = "user"
    admin_secret = current_app.config.get("ADMIN_REGISTRATION_SECRET", "")
    if (
        data.get("role") == "admin"
        and admin_secret
        and request.headers.get("X-Admin-Secret") == admin_secret
    ):
        role = "admin"

    # ── Persist ───────────────────────────────────────────────────────────────
    pw_hash = bcrypt.generate_password_hash(password).decode("utf-8")
    user    = User(
        email         = email,
        password_hash = pw_hash,
        role          = role,
        full_name     = data.get("full_name", "").strip() or None,
    )
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "message": "Account created successfully",
        "user":    user.to_dict(),
    }), 201


# ── Login ─────────────────────────────────────────────────────────────────────

@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Authenticate and return JWT tokens.

    Body (JSON):
        email     str
        password  str
    """
    data     = request.get_json(silent=True) or {}
    email    = data.get("email", "").lower().strip()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()

    if not user or not bcrypt.check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid credentials"}), 401

    if not user.is_active:
        return jsonify({"error": "Account deactivated — contact support"}), 403

    # Update last login timestamp
    user.last_login = datetime.now(timezone.utc)
    db.session.commit()

    identity         = str(user.id)
    additional_claims = {"role": user.role, "email": user.email}
    access_token     = create_access_token(identity=identity, additional_claims=additional_claims)
    refresh_token    = create_refresh_token(identity=identity, additional_claims=additional_claims)

    return jsonify({
        "access_token":  access_token,
        "refresh_token": refresh_token,
        "user":          user.to_dict(),
    }), 200


# ── Refresh ───────────────────────────────────────────────────────────────────

@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """Issue a new access token using the refresh token."""
    user_id = int(get_jwt_identity())
    user    = User.query.get_or_404(user_id)

    additional_claims = {"role": user.role, "email": user.email}
    access_token      = create_access_token(identity=str(user_id), additional_claims=additional_claims)

    return jsonify({"access_token": access_token}), 200


# ── Me ────────────────────────────────────────────────────────────────────────

@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    """Return the authenticated user's profile."""
    user_id = int(get_jwt_identity())
    user    = User.query.get_or_404(user_id)
    return jsonify({"user": user.to_dict()}), 200


# ── Change Password ───────────────────────────────────────────────────────────

@auth_bp.route("/change-password", methods=["PUT"])
@jwt_required()
def change_password():
    """
    Body (JSON):
        current_password  str
        new_password      str
    """
    data    = request.get_json(silent=True) or {}
    user_id = int(get_jwt_identity())
    user    = User.query.get_or_404(user_id)

    if not bcrypt.check_password_hash(user.password_hash, data.get("current_password", "")):
        return jsonify({"error": "Current password is incorrect"}), 401

    pw_error = validate_password_strength(data.get("new_password", ""))
    if pw_error:
        return jsonify({"error": pw_error}), 400

    user.password_hash = bcrypt.generate_password_hash(data["new_password"]).decode("utf-8")
    db.session.commit()

    return jsonify({"message": "Password updated successfully"}), 200
