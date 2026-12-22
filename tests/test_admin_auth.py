from types import SimpleNamespace
from unittest.mock import call

import pytest

import admin_auth


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self.ok = status_code < 400
        self.content = b"response" if payload is not None else b""
        self.payload = payload

    def json(self):
        return self.payload


def configure_auth(monkeypatch, **overrides):
    settings = {
        "SUPABASE_URL": "https://weatherlens.supabase.co",
        "SUPABASE_ANON_KEY": "public-anon-key",
        "WEATHERLENS_ADMIN_EMAILS": "admin@example.com, operator@example.com",
    }
    settings.update(overrides)
    monkeypatch.setattr(
        admin_auth,
        "get_setting",
        lambda key, default=None: settings.get(key, default),
    )


def test_admin_sign_in_verifies_supabase_user_and_allowlist(monkeypatch):
    configure_auth(monkeypatch)
    request_mock = [
        FakeResponse(
            200,
            {
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "expires_in": 3600,
            },
        ),
        FakeResponse(
            200,
            {"id": "user-1", "email": "Admin@Example.com"},
        ),
    ]
    monkeypatch.setattr(
        admin_auth.requests,
        "request",
        lambda *args, **kwargs: request_mock.pop(0),
    )

    session = admin_auth.authenticate_admin("admin@example.com", "password")

    assert session["email"] == "admin@example.com"
    assert session["user_id"] == "user-1"
    assert session["access_token"] == "access-token"


def test_sign_in_denies_authenticated_email_not_on_allowlist(monkeypatch):
    configure_auth(monkeypatch)
    responses = [
        FakeResponse(
            200,
            {
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "expires_in": 3600,
            },
        ),
        FakeResponse(200, {"id": "user-2", "email": "visitor@example.com"}),
    ]
    monkeypatch.setattr(
        admin_auth.requests,
        "request",
        lambda *args, **kwargs: responses.pop(0),
    )

    with pytest.raises(admin_auth.AdminAuthError, match="not on the"):
        admin_auth.authenticate_admin("visitor@example.com", "password")


def test_auth_configuration_rejects_non_https_supabase_url(monkeypatch):
    configure_auth(monkeypatch, SUPABASE_URL="http://weatherlens.example")

    with pytest.raises(admin_auth.AdminAuthConfigurationError, match="HTTPS"):
        admin_auth.get_auth_configuration()


def test_expired_admin_session_refreshes_tokens_and_rechecks_user(monkeypatch):
    configure_auth(monkeypatch)
    state = {
        admin_auth.AUTH_SESSION_KEY: {
            "access_token": "expired-access",
            "refresh_token": "old-refresh",
            "expires_at": 0,
            "email": "admin@example.com",
        }
    }
    monkeypatch.setattr(admin_auth, "st", SimpleNamespace(session_state=state))
    monkeypatch.setattr(admin_auth, "time", lambda: 1000)
    responses = [
        FakeResponse(
            200,
            {
                "access_token": "new-access",
                "refresh_token": "new-refresh",
                "expires_in": 3600,
            },
        ),
        FakeResponse(200, {"id": "user-1", "email": "admin@example.com"}),
    ]
    requests_seen = []

    def fake_request(*args, **kwargs):
        requests_seen.append(call(*args, **kwargs))
        return responses.pop(0)

    monkeypatch.setattr(admin_auth.requests, "request", fake_request)

    session = admin_auth.current_admin_session()

    assert session["access_token"] == "new-access"
    assert state[admin_auth.AUTH_SESSION_KEY]["refresh_token"] == "new-refresh"
    assert requests_seen[0].kwargs["json"] == {"refresh_token": "old-refresh"}


def test_failed_refresh_fails_closed_and_prompts_for_sign_in(monkeypatch):
    configure_auth(monkeypatch)
    state = {
        admin_auth.AUTH_SESSION_KEY: {
            "access_token": "expired-access",
            "refresh_token": "invalid-refresh",
            "expires_at": 0,
            "email": "admin@example.com",
        }
    }
    monkeypatch.setattr(admin_auth, "st", SimpleNamespace(session_state=state))
    monkeypatch.setattr(admin_auth, "time", lambda: 1000)
    monkeypatch.setattr(
        admin_auth.requests,
        "request",
        lambda *args, **kwargs: FakeResponse(401, {"message": "expired"}),
    )

    assert admin_auth.current_admin_session() is None
    assert admin_auth.AUTH_SESSION_KEY not in state
    assert admin_auth.AUTH_NOTICE_KEY in state
