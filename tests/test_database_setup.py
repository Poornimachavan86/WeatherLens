from unittest.mock import MagicMock

from database import create_tables


def test_create_tables_uses_configured_database_and_reports_success(monkeypatch, capsys):
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = MagicMock()
    connection_args = []

    def fake_get_connection(*args, **kwargs):
        connection_args.append((args, kwargs))
        return connection

    monkeypatch.setattr(create_tables, "get_connection", fake_get_connection)

    create_tables.main()

    assert connection_args == [((), {})]
    assert capsys.readouterr().out == (
        "SUPABASE DATABASE SETUP\n\n"
        "Connection successful!\n"
        "Tables created successfully!\n"
    )
