import streamlit as st

from admin_auth import (
    AUTH_NOTICE_KEY,
    AUTH_SESSION_KEY,
    AdminAuthError,
    authenticate_admin,
    current_admin_session,
    sign_out_admin,
)
from audit import log_event


st.title("Admin sign-in", icon=":material/lock:", anchor=False)
st.caption(
    "Weather browsing is public. Forecast evaluation, alert history, and system "
    "health are available only to authenticated, allowlisted administrators."
)

if st.session_state.pop("weatherlens_clear_admin_password", False):
    st.session_state["weatherlens_admin_password_input"] = ""

session = current_admin_session()
if session:
    st.session_state.pop("weatherlens_admin_password_input", None)
    with st.card(
        "Authenticated administrator",
        icon=":material/verified_user:",
        elevated=True,
    ):
        st.success(f"Signed in as {session['username']}.")
        admin_links = st.columns(3)
        admin_links[0].page_link(
            "app_pages/3_Forecast_Trust.py",
            label="Forecast evaluation",
            icon=":material/monitoring:",
        )
        admin_links[1].page_link(
            "app_pages/4_Weather_Intelligence.py",
            label="Alerts & intelligence",
            icon=":material/warning:",
        )
        admin_links[2].page_link(
            "app_pages/5_System_Health.py",
            label="System health",
            icon=":material/monitor_heart:",
        )
        st.page_link("app_pages/9_Audit_Workflow.py", label="Audit log and system workflow",
                     icon=":material/account_tree:")
        if st.button(
            "Sign out",
            icon=":material/logout:",
            key="weatherlens_admin_sign_out",
        ):
            log_event(session["username"], "signed out")
            if sign_out_admin():
                st.session_state[AUTH_NOTICE_KEY] = "You have been signed out."
            else:
                st.session_state[AUTH_NOTICE_KEY] = (
                    "This app session was cleared, but Supabase could not confirm "
                    "remote token revocation."
                )
            st.rerun()
else:
    notice = st.session_state.pop(AUTH_NOTICE_KEY, None)
    if notice:
        st.info(notice)

    with st.card(
        "Administrator access",
        icon=":material/admin_panel_settings:",
        caption="Sign in with the WeatherLens Admin credentials.",
        elevated=True,
    ):
        with st.form("weatherlens_admin_login"):
            username = st.text_input(
                "Admin username",
                autocomplete="username",
                key="weatherlens_admin_username_input",
            )
            password = st.text_input(
                "Password",
                type="password",
                autocomplete="current-password",
                key="weatherlens_admin_password_input",
            )
            submitted = st.form_submit_button(
                "Sign in",
                type="primary",
                icon=":material/login:",
                width="stretch",
            )

    if submitted:
        try:
            session = authenticate_admin(username, password)
        except AdminAuthError as error:
            log_event(username or "unknown", "sign-in failed")
            st.session_state["weatherlens_admin_login_error"] = str(error)
            st.session_state["weatherlens_clear_admin_password"] = True
            st.rerun()
        else:
            log_event(session["username"], "signed in")
            st.session_state[AUTH_SESSION_KEY] = session
            st.session_state.pop("weatherlens_admin_login_error", None)
            st.session_state["weatherlens_clear_admin_password"] = True
            st.rerun()

    login_error = st.session_state.pop("weatherlens_admin_login_error", None)
    if login_error:
        st.error(login_error)

    st.caption(
        "Set WEATHERLENS_ADMIN_USERNAME and WEATHERLENS_ADMIN_PASSWORD in the "
        "server-side .env file or Streamlit secrets."
    )
