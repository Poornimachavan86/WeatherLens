import hmac
from dataclasses import dataclass
from time import time

import streamlit as st

from database.db import get_setting


AUTH_SESSION_KEY = "weatherlens_admin_session"
AUTH_NOTICE_KEY = "weatherlens_admin_notice"
_AUTH_SESSION_TTL_SECONDS = 8 * 60 * 60


class AdminAuthError(Exception):
    """A safe, user-facing authentication or authorization error."""


class AdminAuthConfigurationError(AdminAuthError):
    """Required server-side Admin credentials are missing."""


@dataclass(frozen=True)
class AdminAuthConfig:
    admin_username: str
    admin_password: str


def get_auth_configuration():
    admin_username = str(
        get_setting("WEATHERLENS_ADMIN_USERNAME", "") or ""
    ).strip()
    admin_password = str(get_setting("WEATHERLENS_ADMIN_PASSWORD", "") or "")
    if not admin_username or not admin_password:
        raise AdminAuthConfigurationError(
            "Set WEATHERLENS_ADMIN_USERNAME and WEATHERLENS_ADMIN_PASSWORD in "
            "your local .env file or Streamlit secrets."
        )

    return AdminAuthConfig(admin_username, admin_password)


def authenticate_admin(username, password):
    """Authenticate the configured Admin credentials without storing the password."""

    if not isinstance(username, str) or not username.strip():
        raise AdminAuthError("Enter your Admin username.")
    if not isinstance(password, str) or not password:
        raise AdminAuthError("Enter your password.")

    config = get_auth_configuration()
    username_matches = hmac.compare_digest(
        username.strip().casefold(),
        config.admin_username.casefold(),
    )
    password_matches = hmac.compare_digest(password, config.admin_password)
    if not (username_matches and password_matches):
        raise AdminAuthError("Username or password was not accepted.")

    return {
        "username": config.admin_username,
        "expires_at": time() + _AUTH_SESSION_TTL_SECONDS,
    }


def current_admin_session():
    """Return the configured, unexpired Admin session."""

    session = st.session_state.get(AUTH_SESSION_KEY)
    if not isinstance(session, dict):
        return None

    try:
        config = get_auth_configuration()
        username = str(session.get("username", ""))
        username_matches = hmac.compare_digest(
            username.casefold(),
            config.admin_username.casefold(),
        )
        if not username_matches or float(session.get("expires_at", 0)) <= time():
            raise AdminAuthError("The Admin session expired or is no longer valid.")
        return session
    except (AdminAuthConfigurationError, AdminAuthError, TypeError, ValueError):
        st.session_state.pop(AUTH_SESSION_KEY, None)
        st.session_state[AUTH_NOTICE_KEY] = (
            "Your Admin session expired or could not be verified. Please sign in again."
        )
        return None


def sign_out_admin():
    """Clear the server-side Admin session."""

    st.session_state.pop(AUTH_SESSION_KEY, None)
    return True
