import pytest

from database import db


def test_read_connection_never_falls_back_to_database_owner_credentials(
    monkeypatch,
):
    settings = {
        "PGHOST": "db.example.supabase.co",
        "PGPORT": "5432",
        "PGDATABASE": "postgres",
        "PGUSER": "postgres",
        "PGPASSWORD": "owner-password",
    }
    monkeypatch.setattr(
        db,
        "get_setting",
        lambda key, default=None: settings.get(key, default),
    )

    with pytest.raises(ValueError, match="Read-only app database"):
        db.get_read_connection()


def test_read_connection_uses_app_role_and_read_only_transaction(monkeypatch):
    settings = {
        "PGHOST": "db.example.supabase.co",
        "PGPORT": "5432",
        "PGDATABASE": "postgres",
        "APP_PGUSER": "weatherlens_reader",
        "APP_PGPASSWORD": "reader-password",
        "PGSSLMODE": "require",
    }
    connect_args = {}
    monkeypatch.setattr(
        db,
        "get_setting",
        lambda key, default=None: settings.get(key, default),
    )
    monkeypatch.setattr(
        db.psycopg,
        "connect",
        lambda **kwargs: connect_args.update(kwargs) or "connection",
    )

    connection = db.get_read_connection(connect_timeout=3)

    assert connection == "connection"
    assert connect_args["user"] == "weatherlens_reader"
    assert connect_args["password"] == "reader-password"
    assert connect_args["options"] == "-c default_transaction_read_only=on"
    assert connect_args["connect_timeout"] == 3
