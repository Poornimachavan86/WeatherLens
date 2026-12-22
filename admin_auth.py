from dataclasses import dataclass
from time import time
from urllib.parse import urlparse

import requests
import streamlit as st

from database.db import get_setting


AUTH_SESSION_KEY = "weatherlens_admin_session"
AUTH_NOTICE_KEY = "weatherlens_admin_notice"
_AUTH_TIMEOUT_SECONDS = 10


class AdminAuthError(Exception):
    """A safe, user-facing authentication or authorization error."""


class AdminAuthConfigurationError(AdminAuthError):
    """Required server-side Supabase Auth configuration is missing or invalid."""


@dataclass(frozen=True)
class SupabaseAuthConfig:
    url: str
    anon_key: str
    admin_emails: frozenset[str]


def get_auth_configuration():
    url = str(get_setting("SUPABASE_URL", "") or "").strip().rstrip("/")
    anon_key = str(get_setting("SUPABASE_ANON_KEY", "") or "").strip()
    allowlist_value = str(
        get_setting("WEATHERLENS_ADMIN_EMAILS", "") or ""
    ).strip()
    admin_emails = frozenset(
        email.strip().casefold()
        for email in allowlist_value.split(",")
        if email.strip()
    )

    try:
        parsed_url = urlparse(url)
        hostname = parsed_url.hostname
    except ValueError as error:
        raise AdminAuthConfigurationError(
            "Set SUPABASE_URL to the HTTPS URL of your Supabase project."
        ) from error
    local_http = parsed_url.scheme == "http" and parsed_url.hostname in {
        "localhost",
        "127.0.0.1",
    }
    if (
        not hostname
        or (parsed_url.scheme != "https" and not local_http)
        or parsed_url.path not in ("", "/")
        or parsed_url.query
        or parsed_url.fragment
        or parsed_url.username
        or parsed_url.password
    ):
        raise AdminAuthConfigurationError(
            "Set SUPABASE_URL to the HTTPS URL of your Supabase project."
        )
    if not anon_key or not admin_emails:
        raise AdminAuthConfigurationError(
            "Set SUPABASE_ANON_KEY and WEATHERLENS_ADMIN_EMAILS in server-side "
            "environment variables or Streamlit secrets."
        )

    return SupabaseAuthConfig(url, anon_key, admin_emails)


def _request_json(config, method, endpoint, data=None, access_token=None):
    headers = {
        "apikey": config.anon_key,
        "Content-Type": "application/json",
    }
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    try:
        response = requests.request(
            method,
            f"{config.url}/auth/v1/{endpoint}",
            headers=headers,
            json=data,
            timeout=_AUTH_TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        raise AdminAuthError(
            "Supabase authentication is temporarily unavailable."
        ) from error

    if response.status_code == 429:
        raise AdminAuthError(
            "Too many sign-in attempts. Wait a little and try again."
        )
    if (
        response.status_code in (400, 401)
        and endpoint == "token?grant_type=password"
    ):
        raise AdminAuthError("Email or password was not accepted.")
    if response.status_code == 401:
        raise AdminAuthError("The Admin session is no longer valid.")
    if not response.ok:
        raise AdminAuthError(
            "Supabase authentication could not complete the request."
        )
    if not response.content:
        return {}

    try:
        payload = response.json()
    except ValueError as error:
        raise AdminAuthError(
            "Supabase returned an unreadable authentication response."
        ) from error
    if not isinstance(payload, dict):
        raise AdminAuthError(
            "Supabase returned an invalid authentication response."
        )
    return payload


def _verified_user(config, access_token):
    user = _request_json(
        config,
        "GET",
        "user",
        access_token=access_token,
    )
    email = str(user.get("email", "")).strip().casefold()
    if not email:
        raise AdminAuthError("Supabase did not return a verified account email.")
    return user, email


def authenticate_admin(email, password):
    """Authenticate through Supabase and enforce the server-side email allowlist."""

    if not isinstance(email, str) or not email.strip():
        raise AdminAuthError("Enter your Admin email address.")
    if not isinstance(password, str) or not password:
        raise AdminAuthError("Enter your password.")

    config = get_auth_configuration()
    tokens = _request_json(
        config,
        "POST",
        "token?grant_type=password",
        data={"email": email.strip(), "password": password},
    )
    access_token = tokens.get("access_token")
    refresh_token = tokens.get("refresh_token")
    if not isinstance(access_token, str) or not isinstance(refresh_token, str):
        raise AdminAuthError("Supabase returned an incomplete sign-in response.")

    user, verified_email = _verified_user(config, access_token)
    if verified_email not in config.admin_emails:
        raise AdminAuthError(
            "This Supabase account is not on the WeatherLens Admin allowlist."
        )

    try:
        expires_in = max(60, int(tokens.get("expires_in", 3600)))
    except (TypeError, ValueError):
        expires_in = 3600

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_at": time() + expires_in,
        "user_id": str(user.get("id", "")),
        "email": verified_email,
    }


def current_admin_session():
    """Return a valid server-side Admin session, refreshing it when necessary."""

    session = st.session_state.get(AUTH_SESSION_KEY)
    if not isinstance(session, dict):
        return None

    try:
        config = get_auth_configuration()
        email = str(session.get("email", "")).casefold()
        if email not in config.admin_emails:
            raise AdminAuthError("This account is no longer authorized.")
        if float(session.get("expires_at", 0)) > time() + 60:
            return session

        tokens = _request_json(
            config,
            "POST",
            "token?grant_type=refresh_token",
            data={"refresh_token": session.get("refresh_token", "")},
        )
        access_token = tokens.get("access_token")
        refresh_token = tokens.get("refresh_token")
        if not isinstance(access_token, str) or not isinstance(refresh_token, str):
            raise AdminAuthError("Supabase returned an incomplete refresh response.")
        user, verified_email = _verified_user(config, access_token)
        if verified_email not in config.admin_emails:
            raise AdminAuthError("This account is no longer authorized.")

        try:
            expires_in = max(60, int(tokens.get("expires_in", 3600)))
        except (TypeError, ValueError):
            expires_in = 3600
        session = {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": time() + expires_in,
            "user_id": str(user.get("id", "")),
            "email": verified_email,
        }
        st.session_state[AUTH_SESSION_KEY] = session
        return session
    except (AdminAuthConfigurationError, AdminAuthError, TypeError, ValueError):
        st.session_state.pop(AUTH_SESSION_KEY, None)
        st.session_state[AUTH_NOTICE_KEY] = (
            "Your Admin session expired or could not be verified. Please sign in again."
        )
        return None


def sign_out_admin():
    """Clear the local Admin session and ask Supabase to revoke its access token."""

    session = st.session_state.pop(AUTH_SESSION_KEY, None)
    if not isinstance(session, dict):
        return True

    try:
        config = get_auth_configuration()
        _request_json(
            config,
            "POST",
            "logout",
            access_token=session.get("access_token"),
        )
    except AdminAuthError:
        return False
    return True
