"""
CRM Blueprint
─────────────
Routes:
  GET  /api/history              – user's own scan history
  GET  /api/history/<id>         – single scan detail
  DELETE /api/history/<id>       – delete own scan
  GET  /api/admin/scans          – all scans (admin)
  GET  /api/admin/users          – all users  (admin)
  PUT  /api/admin/alerts/<id>    – update alert status (admin)
  GET  /api/admin/stats          – dashboard statistics (admin)
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy import func, desc

from app        import db
from app.models import User, Scan, Alert

crm_bp = Blueprint("crm", __name__)


# ── Decorator helpers ─────────────────────────────────────────────────────────

def admin_required(fn):
    """Wrapper that aborts with 403 unless the JWT role is 'admin'."""
    from functools import wraps

    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        if claims.get("role") != "admin":
            return jsonify({"error": "Admin access required"}), 403
        return fn(*args, **kwargs)

    return wrapper


# ── User: scan history ────────────────────────────────────────────────────────

@crm_bp.route("/history", methods=["GET"])
@jwt_required()
def get_history():
    """
    Return paginated scan history for the authenticated user.

    Query params:
        page      int  (default 1)
        per_page  int  (default 20, max 100)
        result    "safe" | "phishing"  optional filter
        type      "url" | "email" | "message"  optional filter
    """
    user_id  = int(get_jwt_identity())
    page     = max(int(request.args.get("page",     1)),   1)
    per_page = min(int(request.args.get("per_page", 20)), 100)
    result_f = request.args.get("result")
    type_f   = request.args.get("type")

    query = Scan.query.filter_by(user_id=user_id)

    if result_f in ("safe", "phishing"):
        query = query.filter_by(result=result_f)
    if type_f in ("url", "email", "message"):
        query = query.filter_by(input_type=type_f)

    paginated = query.order_by(desc(Scan.timestamp)).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "scans":       [s.to_dict() for s in paginated.items],
        "total":       paginated.total,
        "page":        page,
        "per_page":    per_page,
        "total_pages": paginated.pages,
    }), 200


@crm_bp.route("/history/<int:scan_id>", methods=["GET"])
@jwt_required()
def get_scan(scan_id):
    """Return a single scan (owner or admin only)."""
    user_id = int(get_jwt_identity())
    claims  = get_jwt()
    scan    = Scan.query.get_or_404(scan_id)

    if scan.user_id != user_id and claims.get("role") != "admin":
        return jsonify({"error": "Forbidden"}), 403

    return jsonify({"scan": scan.to_dict()}), 200


@crm_bp.route("/history/<int:scan_id>", methods=["DELETE"])
@jwt_required()
def delete_scan(scan_id):
    """Delete a scan record (owner only)."""
    user_id = int(get_jwt_identity())
    scan    = Scan.query.get_or_404(scan_id)

    if scan.user_id != user_id:
        return jsonify({"error": "Forbidden"}), 403

    db.session.delete(scan)
    db.session.commit()
    return jsonify({"message": "Scan deleted"}), 200


# ── User: personal stats ──────────────────────────────────────────────────────

@crm_bp.route("/my-stats", methods=["GET"])
@jwt_required()
def my_stats():
    """Return aggregate counts for the current user's dashboard."""
    user_id = int(get_jwt_identity())

    total    = Scan.query.filter_by(user_id=user_id).count()
    phishing = Scan.query.filter_by(user_id=user_id, result="phishing").count()
    safe     = Scan.query.filter_by(user_id=user_id, result="safe").count()

    by_type = (
        db.session.query(Scan.input_type, func.count(Scan.id))
        .filter_by(user_id=user_id)
        .group_by(Scan.input_type)
        .all()
    )

    return jsonify({
        "total":    total,
        "phishing": phishing,
        "safe":     safe,
        "by_type":  {t: c for t, c in by_type},
    }), 200


# ── Admin: all scans ──────────────────────────────────────────────────────────

@crm_bp.route("/admin/scans", methods=["GET"])
@admin_required
def admin_scans():
    """Paginated list of ALL scans (admin only)."""
    page     = max(int(request.args.get("page",     1)),   1)
    per_page = min(int(request.args.get("per_page", 30)), 200)
    result_f = request.args.get("result")
    user_f   = request.args.get("user_id")

    query = Scan.query
    if result_f in ("safe", "phishing"):
        query = query.filter_by(result=result_f)
    if user_f:
        query = query.filter_by(user_id=int(user_f))

    paginated = query.order_by(desc(Scan.timestamp)).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "scans":       [s.to_dict() for s in paginated.items],
        "total":       paginated.total,
        "page":        page,
        "total_pages": paginated.pages,
    }), 200


# ── Admin: all users ──────────────────────────────────────────────────────────

@crm_bp.route("/admin/users", methods=["GET"])
@admin_required
def admin_users():
    """List all registered users."""
    page     = max(int(request.args.get("page",    1)),  1)
    per_page = min(int(request.args.get("per_page", 30)), 200)

    paginated = User.query.order_by(desc(User.created_at)).paginate(
        page=page, per_page=per_page, error_out=False
    )

    users_data = []
    for u in paginated.items:
        d               = u.to_dict()
        d["scan_count"] = Scan.query.filter_by(user_id=u.id).count()
        users_data.append(d)

    return jsonify({
        "users":       users_data,
        "total":       paginated.total,
        "page":        page,
        "total_pages": paginated.pages,
    }), 200


@crm_bp.route("/admin/users/<int:user_id>/toggle", methods=["PUT"])
@admin_required
def toggle_user(user_id):
    """Activate / deactivate a user account."""
    user            = User.query.get_or_404(user_id)
    user.is_active  = not user.is_active
    db.session.commit()
    status = "activated" if user.is_active else "deactivated"
    return jsonify({"message": f"User {status}", "is_active": user.is_active}), 200


# ── Admin: alert management ───────────────────────────────────────────────────

@crm_bp.route("/admin/alerts/<int:alert_id>", methods=["PUT"])
@admin_required
def update_alert(alert_id):
    """
    Update alert status and notes.

    Body (JSON):
        alert_status  "open" | "reviewed" | "dismissed"
        notes         str (optional)
    """
    data   = request.get_json(silent=True) or {}
    alert  = Alert.query.get_or_404(alert_id)
    valid  = ("open", "reviewed", "dismissed")

    if data.get("alert_status") not in valid:
        return jsonify({"error": f"alert_status must be one of {valid}"}), 400

    alert.alert_status = data["alert_status"]
    if "notes" in data:
        alert.notes = data["notes"]

    db.session.commit()
    return jsonify({"alert": alert.to_dict()}), 200


# ── Admin: dashboard stats ────────────────────────────────────────────────────

@crm_bp.route("/admin/stats", methods=["GET"])
@admin_required
def admin_stats():
    """Aggregate statistics for the admin dashboard."""
    total_scans    = Scan.query.count()
    total_phishing = Scan.query.filter_by(result="phishing").count()
    total_safe     = Scan.query.filter_by(result="safe").count()
    total_users    = User.query.count()
    open_alerts    = Alert.query.filter_by(alert_status="open").count()

    # Scans per day (last 7 days)
    from datetime import datetime, timedelta, timezone
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    daily_scans    = (
        db.session.query(
            func.date(Scan.timestamp).label("day"),
            func.count(Scan.id).label("count"),
        )
        .filter(Scan.timestamp >= seven_days_ago)
        .group_by(func.date(Scan.timestamp))
        .order_by("day")
        .all()
    )

    # Breakdown by input type
    by_type = (
        db.session.query(Scan.input_type, func.count(Scan.id))
        .group_by(Scan.input_type)
        .all()
    )

    return jsonify({
        "total_scans":    total_scans,
        "total_phishing": total_phishing,
        "total_safe":     total_safe,
        "total_users":    total_users,
        "open_alerts":    open_alerts,
        "daily_scans":    [{"day": str(r.day), "count": r.count} for r in daily_scans],
        "by_type":        {t: c for t, c in by_type},
    }), 200
