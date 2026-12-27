"""Run the local API server with a database connection per request."""

from contextlib import closing
from http import HTTPStatus
from wsgiref.simple_server import make_server

if __package__:
    from .app import _respond, create_app, create_app_from_connection
    from .database import DatabaseError, connect
else:
    from app import _respond, create_app, create_app_from_connection
    from database import DatabaseError, connect


def application(environ, start_response):
    if environ.get("PATH_INFO") == "/" and environ.get("REQUEST_METHOD") == "GET":
        return create_app(None, None)(environ, start_response)
    try:
        connection = connect()
    except DatabaseError:
        return _respond(start_response, HTTPStatus.INTERNAL_SERVER_ERROR,
                        {"error": "Database unavailable"})
    with closing(connection):
        return create_app_from_connection(connection)(environ, start_response)


if __name__ == "__main__":
    try:
        with closing(connect()):
            pass
    except DatabaseError as error:
        raise SystemExit(str(error)) from None
    with make_server("127.0.0.1", 8000, application) as server:
        print("Event & Volunteer Management API listening at http://127.0.0.1:8000/")
        server.serve_forever()
