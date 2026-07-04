"""
ML Blueprint
Routes: POST /api/scan
"""

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from datetime import datetime, timezone

from app              import db
from app.models       import User, Scan, Alert
from app.ml.predictor import PhishingPredictor
from app.utils.alerts import send_phishing_alert

ml_bp       = Blueprint("ml", __name__)
_predictor  = None   # lazy singleton


def get_predictor() -> PhishingPredictor:
    """Return (or initialise) the shared PhishingPredictor."""
    global _predictor
    if _predictor is None:
        _predictor = PhishingPredictor(
            model_path      = current_app.config["MODEL_PATH"],
            vectorizer_path = current_app.config.get("VECTORIZER_PATH"),
        )
    return _predictor


# ── /api/scan ─────────────────────────────────────────────────────────────────

@ml_bp.route("/scan", methods=["POST"])
@jwt_required()
def scan():
    """
    Analyse a URL, email body, or raw message for phishing indicators.

    Body (JSON):
        input_data  str   required   The URL / email text / message to analyse
        input_type  str   required   "url" | "email" | "message"

    Returns:
        result      "safe" | "phishing"
        confidence  float  0–1
        features    dict   extracted feature values
        scan_id     int
    """
    data       = request.get_json(silent=True) or {}
    user_id    = int(get_jwt_identity())
    claims     = get_jwt()

    input_data = data.get("input_data", "").strip()
    input_type = data.get("input_type", "").strip().lower()

    # ── Input validation ──────────────────────────────────────────────────────
    if not input_data:
        return jsonify({"error": "input_data is required"}), 400

    if input_type not in ("url", "email", "message"):
        return jsonify({"error": "input_type must be 'url', 'email', or 'message'"}), 400

    if len(input_data) > 10_000:
        return jsonify({"error": "input_data exceeds maximum allowed length (10 000 chars)"}), 400

    # ── Additional URL-specific validation ────────────────────────────────────
    if input_type == "url":
        from app.utils.validators import is_valid_url
        if not is_valid_url(input_data):
            return jsonify({"error": "Provided string does not look like a valid URL"}), 400

    # ── Run ML prediction ─────────────────────────────────────────────────────
    try:
        predictor  = get_predictor()
        prediction = predictor.predict(input_data, input_type)
    except Exception as exc:
        current_app.logger.error("Prediction error: %s", exc)
        return jsonify({"error": "Prediction service unavailable"}), 503

    result     = prediction["label"]       # "safe" | "phishing"
    confidence = prediction["confidence"]
    features   = prediction.get("features", {})

    # ── Persist scan record ───────────────────────────────────────────────────
    scan_record = Scan(
        user_id       = user_id,
        input_data    = input_data,
        input_type    = input_type,
        result        = result,
        confidence    = confidence,
        features_json = features,
        ip_address    = request.remote_addr,
        timestamp     = datetime.now(timezone.utc),
    )
    db.session.add(scan_record)
    db.session.flush()   # get scan_record.id before creating alert

    # ── Create alert for phishing results ─────────────────────────────────────
    if result == "phishing":
        severity = _confidence_to_severity(confidence)
        alert    = Alert(
            scan_id      = scan_record.id,
            alert_status = "open",
            severity     = severity,
        )
        db.session.add(alert)

        # Optional email alert
        if current_app.config.get("ALERTS_ENABLED"):
            user = User.query.get(user_id)
            try:
                send_phishing_alert(user.email, input_data, input_type, confidence)
            except Exception as exc:
                current_app.logger.warning("Email alert failed: %s", exc)

    db.session.commit()

    return jsonify({
        "scan_id":    scan_record.id,
        "result":     result,
        "confidence": round(confidence, 4),
        "features":   features,
        "alert":      scan_record.alert.to_dict() if scan_record.alert else None,
    }), 200


# ── Helper ────────────────────────────────────────────────────────────────────

def _confidence_to_severity(confidence: float) -> str:
    """Map confidence (0–1) to a human-readable severity level."""
    if confidence >= 0.90:
        return "critical"
    if confidence >= 0.75:
        return "high"
    if confidence >= 0.55:
        return "medium"
    return "low"
