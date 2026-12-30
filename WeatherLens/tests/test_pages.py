"""Runs every page with generated service responses; no network or database."""
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

import admin_auth

ROOT = Path(__file__).resolve().parents[1]
DAYS = [f"2026-12-{d}" for d in range(10, 26)]
HOURS = [f"{d}T{h:02d}:00" for d in DAYS for h in range(24)]


class Fake:
    def __init__(self, url, params):
        self.url, self.params, self.status_code = url, params or {}, 200

    def raise_for_status(self):
        pass

    def json(self):
        if "nominatim" in self.url:
            return [{"display_name": "Test place", "lat": "17.4", "lon": "78.6"}]
        if "metar" in self.url:
            return []
        out = {"latitude": 17.4, "longitude": 78.6, "timezone": "Asia/Kolkata", "results": []}
        for block, times in (("current", None), ("hourly", HOURS), ("daily", DAYS)):
            names = self.params.get(block, "")
            names = names.split(",") if isinstance(names, str) else names
            values = {"time": times or HOURS[0]}
            for name in filter(None, names):
                value = HOURS[7] if name in ("sunrise", "sunset") else 20
                values[name] = [value] * len(times) if times else value
            out[block] = values
        out["current"].update(us_aqi=50, pm2_5=10, pm10=20)
        return out


@pytest.mark.parametrize("page", sorted(p.name for p in (ROOT / "app_pages").glob("[0-9]*.py")))
def test_page_runs(page, monkeypatch):
    fake = lambda self, url, params=None, **k: Fake(url, params)
    monkeypatch.setattr(requests.Session, "get", fake)
    monkeypatch.setattr(requests, "get", lambda url, params=None, **k: Fake(url, params))
    monkeypatch.setattr(admin_auth, "current_admin_session",
                        lambda: {"username": "admin", "role": "admin"})
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60)
    app.run()
    app.switch_page(f"app_pages/{page}").run()
    assert not app.exception, [e.value for e in app.exception]
