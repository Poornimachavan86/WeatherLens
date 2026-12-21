
from pathlib import Path


def test_dashboard_exists():

    assert Path("streamlit_app.py").exists()


def test_dashboard_pages_folder():

    assert Path("pages").is_dir()


def test_dashboard_has_five_pages():

    pages = list(
        Path("pages").glob("*.py")
    )

    assert len(pages) == 5
