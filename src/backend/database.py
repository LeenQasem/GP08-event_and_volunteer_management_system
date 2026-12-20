"""MySQL connection boundary for the Increment 1 services."""

import os
from contextlib import suppress
from pathlib import Path

import mysql.connector


ENV_FILE = Path(__file__).resolve().parents[1] / "database" / ".env"


class DatabaseError(RuntimeError):
    """Safe to display without exposing connector or configuration details."""


def _settings():
    values = {}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            key, separator, value = line.partition("=")
            if separator and key.strip().startswith("DB_"):
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                    value = value[1:-1]
                values[key.strip()] = value
    values.update(os.environ)
    port = int(values["DB_PORT"])
    if not 1 <= port <= 65535 or not all(
        values[key] for key in ("DB_HOST", "DB_USER", "DB_NAME", "DB_PASSWORD")
    ):
        raise ValueError
    return dict(host=values["DB_HOST"], port=port, database=values["DB_NAME"],
                user=values["DB_USER"], password=values["DB_PASSWORD"])


class Connection:
    """Expose the services' DB-API subset with native ? parameter binding."""

    def __init__(self, raw):
        self._raw = raw

    def cursor(self):
        return self._raw.cursor(prepared=True)

    def commit(self):
        self._raw.commit()

    def rollback(self):
        self._raw.rollback()

    def close(self):
        # Writes are committed by services. End any remaining read or failed
        # transaction without masking the request's original result.
        try:
            with suppress(mysql.connector.Error):
                self.rollback()
        finally:
            with suppress(mysql.connector.Error):
                self._raw.close()


def connect():
    try:
        settings = _settings()
    except (OSError, KeyError, ValueError):
        raise DatabaseError("Check the DB_* configuration.") from None
    try:
        return Connection(mysql.connector.connect(
            **settings, autocommit=False, time_zone="+00:00",
            charset="utf8mb4", connection_timeout=5,
        ))
    except (mysql.connector.Error, OSError, ValueError):
        raise DatabaseError("Database connection failed.") from None
