import streamlit as st

from admin_auth import current_admin_session
from ui_style import apply_style


st.set_page_config(
    page_title="WeatherLens | Weather intelligence",
    page_icon=":material/partly_cloudy_day:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

apply_style()

st.sidebar.title("WeatherLens", anchor=False)
st.sidebar.caption("Weather now. Forecasts next. Confidence always.")
st.sidebar.info(
    "Public weather dashboards are read-only.",
    icon=":material/lock:",
)

admin_session = current_admin_session()
if admin_session:
    st.sidebar.success(f"Admin session · {admin_session['username']}")

pages = [
    st.Page(
        "app_pages/home.py",
        title="WeatherLens",
        url_path="home",
        icon=":material/partly_cloudy_day:",
        help="WeatherLens overview.",
        default=True,
        visibility="hidden",
    ),
    st.Page(
        "app_pages/1_Overview.py",
        title="Overview",
        url_path="Overview",
        icon=":material/wb_sunny:",
        help="Live weather for a searched place, regions, and representative world cities.",
    ),
    st.Page(
        "app_pages/2_Place_Details.py",
        title="Place",
        icon=":material/location_on:",
        help="Explore current conditions, an interactive forecast, and weather history for any searched place.",
    ),
    st.Page("app_pages/10_Explore.py", title="Exact place", icon=":material/my_location:"),
    st.Page("app_pages/11_Compare.py", title="Compare", icon=":material/compare_arrows:"),
    st.Page("app_pages/8_Accuracy.py", title="Accuracy", icon=":material/verified:"),
    st.Page(
        "app_pages/6_Admin_Login.py",
        title="Admin sign-in",
        url_path="Admin",
        icon=":material/lock:",
        help="Sign in with the server-configured WeatherLens Admin credentials.",
    ),
]

if admin_session:
    pages.extend(
        [
            st.Page(
                "app_pages/7_Weather_Analytics.py",
                title="Analytics studio",
                icon=":material/analytics:",
                help=(
                    "Private interactive dashboards for historical climate, "
                    "forecast performance, alerts, and anomalies."
                ),
            ),
            st.Page(
                "app_pages/3_Forecast_Trust.py",
                title="Forecast evaluation",
                icon=":material/monitoring:",
                help=(
                    "Private model evaluation against ERA5 reanalysis, with "
                    "MAE, bias, trust scores, and sample counts."
                ),
            ),
            st.Page(
                "app_pages/4_Weather_Intelligence.py",
                title="Alerts & intelligence",
                icon=":material/warning:",
                help=(
                    "Private review of seasonal anomaly signals, saved alerts, "
                    "and threshold checks."
                ),
            ),
            st.Page(
                "app_pages/5_System_Health.py",
                title="System health",
                icon=":material/settings:",
                help=(
                    "Private operations console for database, pipeline, API, "
                    "and processed-data health."
                ),
            ),
        ]
    )

if admin_session:
    pages.append(st.Page("app_pages/9_Audit_Workflow.py", title="Audit and workflow",
                         icon=":material/account_tree:"))

page = st.navigation(pages, position="top")
page.run()
