"""Run the local API server with a database connection per request."""

from contextlib import closing
from http import HTTPStatus
import logging
import os

if __package__:
    from .app import STATIC_ASSETS, _respond, create_app, create_app_from_connection
    from .database import DatabaseError, connect
else:
    from app import STATIC_ASSETS, _respond, create_app, create_app_from_connection
    from database import DatabaseError, connect


def application(environ, start_response):
    # Pages and their assets must load even when the database is unavailable.
    if environ.get("REQUEST_METHOD") == "GET" and environ.get("PATH_INFO") in {"/", *STATIC_ASSETS}:
        return create_app(None, None)(environ, start_response)
    try:
        connection = connect()
    except DatabaseError:
        return _respond(start_response, HTTPStatus.INTERNAL_SERVER_ERROR,
                        {"error": "Database unavailable"})
    with closing(connection):
        return create_app_from_connection(connection)(environ, start_response)


def _server_settings():
    port_text = os.environ.get("PORT", "8000")
    try:
        port = int(port_text)
    except ValueError as error:
        raise ValueError("PORT must be a valid TCP port.") from error
    if not 1 <= port <= 65535:
        raise ValueError("PORT must be between 1 and 65535.")
    host = os.environ.get("HOST")
    if not host:
        host = "0.0.0.0" if "HOST" in os.environ or "PORT" in os.environ else "127.0.0.1"
    return host, port


if __name__ == "__main__":
    try:
        with closing(connect()):
            pass
    except DatabaseError as error:
        raise SystemExit(str(error)) from None
    try:
        host, port = _server_settings()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    from waitress import serve

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    print(f"Event & Volunteer Management API listening at http://{host}:{port}/")
    serve(application, host=host, port=port)
