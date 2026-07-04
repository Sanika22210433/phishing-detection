"""
tests/test_api.py
Basic integration tests for PhishGuard API endpoints.

Run:  pytest -v
"""

import pytest
import json
from app import create_app, db
from app.models import User


@pytest.fixture(scope="function")
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    """Register + login a test user, return JWT headers."""
    client.post("/api/auth/register", json={
        "email": "test@example.com",
        "password": "Test@1234",
    })
    resp = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "Test@1234",
    })
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ── Auth tests ────────────────────────────────────────────────────────────────

class TestRegister:
    def test_success(self, client):
        r = client.post("/api/auth/register", json={
            "email": "new@example.com",
            "password": "Strong@123",
        })
        assert r.status_code == 201
        assert r.get_json()["user"]["email"] == "new@example.com"

    def test_duplicate_email(self, client):
        payload = {"email": "dup@example.com", "password": "Strong@123"}
        client.post("/api/auth/register", json=payload)
        r = client.post("/api/auth/register", json=payload)
        assert r.status_code == 409

    def test_weak_password(self, client):
        r = client.post("/api/auth/register", json={
            "email": "x@example.com", "password": "short",
        })
        assert r.status_code == 400

    def test_invalid_email(self, client):
        r = client.post("/api/auth/register", json={
            "email": "not-an-email", "password": "Strong@123",
        })
        assert r.status_code == 400


class TestLogin:
    def test_success(self, client, auth_headers):
        # auth_headers fixture already logs in — just verify tokens present
        r = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "Test@1234",
        })
        data = r.get_json()
        assert r.status_code == 200
        assert "access_token"  in data
        assert "refresh_token" in data

    def test_wrong_password(self, client, auth_headers):
        r = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "WrongPass@1",
        })
        assert r.status_code == 401

    def test_unknown_email(self, client):
        r = client.post("/api/auth/login", json={
            "email": "nobody@example.com",
            "password": "Test@1234",
        })
        assert r.status_code == 401


# ── Scan tests ────────────────────────────────────────────────────────────────

class TestScan:
    def test_scan_url(self, client, auth_headers):
        r = client.post("/api/scan", json={
            "input_data": "http://paypal-verify.tk/login?user=admin",
            "input_type": "url",
        }, headers=auth_headers)
        assert r.status_code == 200
        data = r.get_json()
        assert data["result"] in ("safe", "phishing")
        assert 0.0 <= data["confidence"] <= 1.0
        assert "scan_id" in data

    def test_scan_message(self, client, auth_headers):
        r = client.post("/api/scan", json={
            "input_data": "Your account has been suspended. Verify immediately!",
            "input_type": "message",
        }, headers=auth_headers)
        assert r.status_code == 200

    def test_scan_requires_auth(self, client):
        r = client.post("/api/scan", json={
            "input_data": "https://google.com",
            "input_type": "url",
        })
        assert r.status_code == 401

    def test_scan_invalid_type(self, client, auth_headers):
        r = client.post("/api/scan", json={
            "input_data": "test",
            "input_type": "invalid",
        }, headers=auth_headers)
        assert r.status_code == 400

    def test_scan_empty_input(self, client, auth_headers):
        r = client.post("/api/scan", json={
            "input_data": "",
            "input_type": "url",
        }, headers=auth_headers)
        assert r.status_code == 400


# ── History tests ─────────────────────────────────────────────────────────────

class TestHistory:
    def test_empty_history(self, client, auth_headers):
        r = client.get("/api/history", headers=auth_headers)
        assert r.status_code == 200
        assert r.get_json()["scans"] == []

    def test_history_after_scan(self, client, auth_headers):
        client.post("/api/scan", json={
            "input_data": "https://example.com",
            "input_type": "url",
        }, headers=auth_headers)
        r = client.get("/api/history", headers=auth_headers)
        assert r.status_code == 200
        assert len(r.get_json()["scans"]) >= 1

    def test_my_stats(self, client, auth_headers):
        r = client.get("/api/my-stats", headers=auth_headers)
        assert r.status_code == 200
        data = r.get_json()
        assert "total" in data
        assert "phishing" in data
