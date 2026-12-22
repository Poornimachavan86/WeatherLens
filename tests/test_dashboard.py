
from pathlib import Path


def test_dashboard_exists():
    assert Path("streamlit_app.py").exists()


def test_dashboard_has_five_pages():
    pages = list(Path("app_pages").glob("[1-5]_*.py"))
    assert len(pages) == 5


def test_navigation_hides_internal_pages_without_admin_session():
    app = Path("streamlit_app.py").read_text(encoding="utf-8")
    assert "st.navigation" in app
    assert "Demo role" not in app
    assert "current_admin_session()" in app
    assert "if admin_session:" in app
    assert "pages.extend(" in app
    assert '"app_pages/3_Forecast_Trust.py"' in app
    assert '"app_pages/4_Weather_Intelligence.py"' in app
    assert '"app_pages/5_System_Health.py"' in app


def test_internal_pages_check_authentication_server_side():
    for path in (
        "app_pages/3_Forecast_Trust.py",
        "app_pages/4_Weather_Intelligence.py",
        "app_pages/5_System_Health.py",
    ):
        page = Path(path).read_text(encoding="utf-8")
        assert "current_admin_session()" in page
        assert "if not admin_session:" in page
        assert "st.stop()" in page


def test_public_pages_do_not_expose_model_evaluation_or_alert_tables():
    overview = Path("app_pages/1_Overview.py").read_text(encoding="utf-8")
    place = Path("app_pages/2_Place_Details.py").read_text(encoding="utf-8")
    assert "load_processed_csv" not in overview
    assert "weather_alerts.csv" not in overview
    assert "FORECAST_MODELS" not in place
    assert "fetch_model_forecast" not in place
