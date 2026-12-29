from pathlib import Path
from types import SimpleNamespace

import pytest
import requests
from streamlit.testing.v1 import AppTest

import admin_auth
import weather_service


def configure_auth(monkeypatch, **overrides):
    settings = {
        "WEATHERLENS_ADMIN_USERNAME": "admin",
        "WEATHERLENS_ADMIN_PASSWORD": "test-secret",
    }
    settings.update(overrides)
    monkeypatch.setattr(
        admin_auth,
        "get_setting",
        lambda key, default=None: settings.get(key, default),
    )


def test_admin_sign_in_accepts_configured_credentials(monkeypatch):
    configure_auth(monkeypatch)

    session = admin_auth.authenticate_admin("admin", "test-secret")

    assert session["username"] == "admin"
    assert session["expires_at"] > admin_auth.time()
    assert "password" not in session
    assert "access_token" not in session


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("visitor", "test-secret"),
        ("admin", "wrong-secret"),
    ],
)
def test_admin_sign_in_rejects_incorrect_credentials(
    monkeypatch, username, password
):
    configure_auth(monkeypatch)

    with pytest.raises(admin_auth.AdminAuthError, match="Username or password"):
        admin_auth.authenticate_admin(username, password)


def test_admin_sign_in_requires_both_configured_credentials(monkeypatch):
    configure_auth(monkeypatch, WEATHERLENS_ADMIN_PASSWORD="")

    with pytest.raises(admin_auth.AdminAuthConfigurationError, match="WEATHERLENS_ADMIN"):
        admin_auth.get_auth_configuration()


def test_current_admin_session_expires_and_clears_session(monkeypatch):
    configure_auth(monkeypatch)
    state = {
        admin_auth.AUTH_SESSION_KEY: {
            "username": "admin",
            "expires_at": 999,
        }
    }
    monkeypatch.setattr(admin_auth, "st", SimpleNamespace(session_state=state))
    monkeypatch.setattr(admin_auth, "time", lambda: 1000)

    assert admin_auth.current_admin_session() is None
    assert admin_auth.AUTH_SESSION_KEY not in state
    assert admin_auth.AUTH_NOTICE_KEY in state


def test_sign_out_clears_admin_session(monkeypatch):
    state = {admin_auth.AUTH_SESSION_KEY: {"username": "admin"}}
    monkeypatch.setattr(admin_auth, "st", SimpleNamespace(session_state=state))

    assert admin_auth.sign_out_admin()
    assert admin_auth.AUTH_SESSION_KEY not in state


def test_admin_login_page_authenticates_the_configured_form_credentials(monkeypatch):
    configure_auth(monkeypatch)

    def disable_forecast_requests(*args, **kwargs):
        raise requests.ConnectionError("Network requests disabled in this test.")

    monkeypatch.setattr(weather_service, "fetch_forecast", disable_forecast_requests)
    app = AppTest.from_file(
        Path(__file__).resolve().parents[1] / "streamlit_app.py",
        default_timeout=15,
    ).run()
    app.switch_page("app_pages/6_Admin_Login.py").run()
    app.text_input(key="weatherlens_admin_username_input").set_value("admin")
    app.text_input(key="weatherlens_admin_password_input").set_value("test-secret")
    app.form_submit_button[0].click().run()

    assert not app.exception
    assert any("Signed in as admin" in item.value for item in app.success)
