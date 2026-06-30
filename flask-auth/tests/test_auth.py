import json
import pytest
from app.models import User


class TestRegister:
    def test_register_success(self, client, db):
        resp = client.post(
            "/api/v1/auth/register",
            json={"username": "newuser", "email": "new@example.com", "password": "StrongPass1"},
            content_type="application/json",
        )
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["success"] is True
        assert data["user"]["email"] == "new@example.com"

    def test_register_duplicate_email(self, client, db, sample_user):
        resp = client.post(
            "/api/v1/auth/register",
            json={"username": "other", "email": "test@example.com", "password": "StrongPass1"},
        )
        assert resp.status_code == 409

    def test_register_weak_password(self, client, db):
        resp = client.post(
            "/api/v1/auth/register",
            json={"username": "weakuser", "email": "weak@example.com", "password": "123"},
        )
        assert resp.status_code == 422

    def test_register_missing_fields(self, client, db):
        resp = client.post("/api/v1/auth/register", json={"username": "u"})
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, db, sample_user):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "Test1234!"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert "access_token" in data
        assert "refresh_token" in data

    def test_login_wrong_password(self, client, db, sample_user):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "wrongpassword"},
        )
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client, db):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "Test1234!"},
        )
        assert resp.status_code == 401

    def test_login_missing_email(self, client, db):
        resp = client.post("/api/v1/auth/login", json={"password": "Test1234!"})
        assert resp.status_code == 422


class TestProtectedEndpoint:
    def _get_token(self, client, sample_user):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "Test1234!"},
        )
        return resp.get_json()["access_token"]

    def test_me_with_token(self, client, db, sample_user):
        token = self._get_token(client, sample_user)
        resp = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.get_json()["user"]["email"] == "test@example.com"

    def test_me_without_token(self, client, db):
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code == 401


class TestUserModel:
    def test_password_hashing(self, db):
        user = User(username="hashtest", email="hash@example.com")
        user.set_password("MyPassword1")
        assert user.check_password("MyPassword1") is True
        assert user.check_password("wrongpass") is False

    def test_account_lockout(self, db):
        user = User(username="locktest", email="lock@example.com")
        user.set_password("Test1234!")
        db.session.add(user)
        db.session.commit()

        for _ in range(5):
            user.increment_failed_login(max_attempts=5, lockout_minutes=15)

        assert user.is_locked() is True

    def test_reset_failed_login(self, db, sample_user):
        sample_user.failed_login_attempts = 3
        sample_user.reset_failed_login()
        assert sample_user.failed_login_attempts == 0
        assert sample_user.locked_until is None
