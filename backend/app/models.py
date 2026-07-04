"""
ORM models for PhishGuard.

Tables
------
users   – registered accounts with role-based access
scans   – every URL / email / message analysis
alerts  – severity records linked to phishing scans
"""

from datetime import datetime, timezone
from app import db


# ── Helpers ───────────────────────────────────────────────────────────────────

def utcnow():
    return datetime.now(timezone.utc)


# ── Users ─────────────────────────────────────────────────────────────────────

class User(db.Model):
    __tablename__ = "users"

    id            = db.Column(db.Integer,     primary_key=True)
    email         = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role          = db.Column(db.String(20),  nullable=False, default="user")   # "user" | "admin"
    full_name     = db.Column(db.String(100), nullable=True)
    is_active     = db.Column(db.Boolean,     default=True)
    created_at    = db.Column(db.DateTime,    default=utcnow)
    last_login    = db.Column(db.DateTime,    nullable=True)

    # relationship
    scans         = db.relationship("Scan", back_populates="user", lazy="dynamic")

    def to_dict(self):
        return {
            "id":         self.id,
            "email":      self.email,
            "role":       self.role,
            "full_name":  self.full_name,
            "is_active":  self.is_active,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self):
        return f"<User {self.email} [{self.role}]>"


# ── Scans ─────────────────────────────────────────────────────────────────────

class Scan(db.Model):
    __tablename__ = "scans"

    id            = db.Column(db.Integer,      primary_key=True)
    user_id       = db.Column(db.Integer,      db.ForeignKey("users.id", ondelete="CASCADE"),
                              nullable=False,   index=True)
    input_data    = db.Column(db.Text,         nullable=False)          # raw URL / email / message
    input_type    = db.Column(db.String(20),   nullable=False)          # "url" | "email" | "message"
    result        = db.Column(db.String(20),   nullable=False)          # "safe" | "phishing"
    confidence    = db.Column(db.Float,        nullable=False)          # 0.0 – 1.0
    features_json = db.Column(db.JSON,         nullable=True)           # extracted features (debug)
    ip_address    = db.Column(db.String(45),   nullable=True)
    timestamp     = db.Column(db.DateTime,     default=utcnow, index=True)

    # relationships
    user          = db.relationship("User",  back_populates="scans")
    alert         = db.relationship("Alert", back_populates="scan",
                                    uselist=False, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id":          self.id,
            "user_id":     self.user_id,
            "input_data":  self.input_data,
            "input_type":  self.input_type,
            "result":      self.result,
            "confidence":  round(self.confidence, 4),
            "timestamp":   self.timestamp.isoformat(),
            "alert":       self.alert.to_dict() if self.alert else None,
        }

    def __repr__(self):
        return f"<Scan {self.id} {self.result} ({self.confidence:.2f})>"


# ── Alerts ────────────────────────────────────────────────────────────────────

SEVERITY_LEVELS = ("low", "medium", "high", "critical")

class Alert(db.Model):
    __tablename__ = "alerts"

    id           = db.Column(db.Integer,   primary_key=True)
    scan_id      = db.Column(db.Integer,   db.ForeignKey("scans.id", ondelete="CASCADE"),
                             nullable=False, unique=True, index=True)
    alert_status = db.Column(db.String(20), default="open")    # "open" | "reviewed" | "dismissed"
    severity     = db.Column(db.String(20), nullable=False)    # low | medium | high | critical
    notes        = db.Column(db.Text,       nullable=True)
    created_at   = db.Column(db.DateTime,   default=utcnow)
    updated_at   = db.Column(db.DateTime,   default=utcnow, onupdate=utcnow)

    # relationship
    scan         = db.relationship("Scan", back_populates="alert")

    def to_dict(self):
        return {
            "id":           self.id,
            "scan_id":      self.scan_id,
            "alert_status": self.alert_status,
            "severity":     self.severity,
            "notes":        self.notes,
            "created_at":   self.created_at.isoformat(),
        }

    def __repr__(self):
        return f"<Alert {self.id} [{self.severity}] {self.alert_status}>"
