from pathlib import Path
from time import time
from unittest.mock import patch

import requests
from streamlit.testing.v1 import AppTest

import admin_auth
import weather_service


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
    assert '"app_pages/7_Weather_Analytics.py"' in app
    assert '"app_pages/3_Forecast_Trust.py"' in app
    assert '"app_pages/4_Weather_Intelligence.py"' in app
    assert '"app_pages/5_System_Health.py"' in app


def test_internal_pages_check_authentication_server_side():
    for path in (
        "app_pages/3_Forecast_Trust.py",
        "app_pages/4_Weather_Intelligence.py",
        "app_pages/5_System_Health.py",
        "app_pages/7_Weather_Analytics.py",
    ):
        page = Path(path).read_text(encoding="utf-8")
        assert "current_admin_session()" in page
        assert "if not admin_session:" in page
        assert "st.stop()" in page


def test_admin_analytics_dashboards_render_and_switch_views(monkeypatch):
    settings = {
        "WEATHERLENS_ADMIN_USERNAME": "admin",
        "WEATHERLENS_ADMIN_PASSWORD": "test-secret",
    }
    monkeypatch.setattr(
        admin_auth,
        "get_setting",
        lambda key, default=None: settings.get(key, default),
    )

    def disable_forecast_requests(*args, **kwargs):
        raise requests.ConnectionError("Network requests disabled in this test.")

    monkeypatch.setattr(weather_service, "fetch_forecast", disable_forecast_requests)
    app = AppTest.from_file(
        Path(__file__).resolve().parents[1] / "streamlit_app.py",
        default_timeout=15,
    ).run()
    app.session_state[admin_auth.AUTH_SESSION_KEY] = {
        "username": "admin",
        "expires_at": time() + 3600,
    }
    app.run()
    app.switch_page("app_pages/7_Weather_Analytics.py").run()

    assert not app.exception
    assert len(app.echarts_chart) == 2
    app.segmented_control(key="admin_analytics_dashboard").set_value(
        "Forecast performance"
    ).run()
    assert not app.exception
    assert len(app.echarts_chart) == 2
    app.segmented_control(key="admin_analytics_dashboard").set_value(
        "Weather events"
    ).run()
    assert not app.exception
    assert len(app.echarts_chart) == 3


def test_public_pages_do_not_expose_model_evaluation_or_alert_tables():
    overview = Path("app_pages/1_Overview.py").read_text(encoding="utf-8")
    place = Path("app_pages/2_Place_Details.py").read_text(encoding="utf-8")
    assert "load_processed_csv" not in overview
    assert "weather_alerts.csv" not in overview
    assert "FORECAST_MODELS" not in place
    assert "fetch_model_forecast" not in place


def test_location_search_network_failure_does_not_report_no_matches():
    script = (
        "from app_pages.shared import render_location_search\n"
        "render_location_search()\n"
    )
    with patch(
        "app_pages.shared.search_locations",
        side_effect=requests.ConnectionError("DNS lookup failed"),
    ):
        app = AppTest.from_string(script).run()
        app.text_input(key="global_weather_location_query").set_value(
            "north korea"
        )
        app.form_submit_button[0].click().run()

    assert not app.exception
    assert any("Location search failed" in item.value for item in app.error)
    assert not any("No matching places" in item.value for item in app.warning)


def test_location_search_empty_results_still_report_no_matches():
    script = (
        "from app_pages.shared import render_location_search\n"
        "render_location_search()\n"
    )
    with patch("app_pages.shared.search_locations", return_value=[]):
        app = AppTest.from_string(script).run()
        app.text_input(key="global_weather_location_query").set_value("Atlantis")
        app.form_submit_button[0].click().run()

    assert not app.exception
    assert not app.error
    assert any("No matching places" in item.value for item in app.warning)
