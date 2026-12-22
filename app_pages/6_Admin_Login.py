import streamlit as st

from admin_auth import (
    AUTH_NOTICE_KEY,
    AUTH_SESSION_KEY,
    AdminAuthError,
    authenticate_admin,
    current_admin_session,
    get_auth_configuration,
    sign_out_admin,
)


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
        st.success(f"Signed in as {session['email']}.")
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
        if st.button(
            "Sign out",
            icon=":material/logout:",
            key="weatherlens_admin_sign_out",
        ):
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

    try:
        get_auth_configuration()
    except AdminAuthError as error:
        with st.card(
            "Admin access is locked",
            icon=":material/lock:",
            elevated=True,
        ):
            st.warning(str(error))
            st.caption(
                "Configure Supabase Auth and the server-side admin email allowlist "
                "before signing in."
            )
    else:
        with st.card(
            "Authorized administrators",
            icon=":material/admin_panel_settings:",
            caption="Credentials are verified by Supabase Auth and are not persisted by WeatherLens.",
            elevated=True,
        ):
            with st.form("weatherlens_admin_login"):
                email = st.text_input(
                    "Admin email",
                    autocomplete="email",
                    key="weatherlens_admin_email_input",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    autocomplete="current-password",
                    key="weatherlens_admin_password_input",
                )
                submitted = st.form_submit_button(
                    "Sign in securely",
                    type="primary",
                    icon=":material/login:",
                    width="stretch",
                )

        if submitted:
            try:
                session = authenticate_admin(email, password)
            except AdminAuthError as error:
                st.session_state["weatherlens_admin_login_error"] = str(error)
                st.session_state["weatherlens_clear_admin_password"] = True
                st.rerun()
            else:
                st.session_state[AUTH_SESSION_KEY] = session
                st.session_state.pop("weatherlens_admin_login_error", None)
                st.session_state["weatherlens_clear_admin_password"] = True
                st.rerun()

        login_error = st.session_state.pop("weatherlens_admin_login_error", None)
        if login_error:
            st.error(login_error)

        st.caption(
            "Admin accounts must already exist in Supabase Auth and their email "
            "must be included in WEATHERLENS_ADMIN_EMAILS."
        )
