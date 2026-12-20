"""Offline integration tests and an opt-in, read-only MySQL check."""

import os
import unittest
from contextlib import closing
from unittest.mock import Mock, patch

if __package__:
    from . import database, run_server
else:
    import database
    import run_server


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"DB_PORT": "3307"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        file = patch.object(database, "ENV_FILE").start()
        self.addCleanup(patch.stopall)
        file.read_text.return_value = (
            "DB_HOST=localhost\nDB_NAME=sample\nDB_USER=test\n"
            "DB_PASSWORD='mock=#value'\nDB_PORT=3306\n"
        )
        self.driver = patch.object(database.mysql.connector, "connect").start()
        self.raw = self.driver.return_value

    def test_configuration_and_overrides(self):
        with closing(database.connect()):
            options = self.driver.call_args.kwargs
            self.assertEqual(options["port"], 3307)
            self.assertEqual(options["password"], "mock=#value")
            self.assertEqual(options["database"], "sample")
            self.assertFalse(options["autocommit"])
            self.assertEqual(options["time_zone"], "+00:00")
        self.raw.rollback.assert_called_once()
        self.raw.close.assert_called_once()

    def test_bad_port_stops_before_connect(self):
        os.environ["DB_PORT"] = "invalid"
        with self.assertRaises(database.DatabaseError):
            database.connect()
        self.driver.assert_not_called()

    def request_logout(self):
        start = Mock()
        body = run_server.application({
            "REQUEST_METHOD": "POST", "PATH_INFO": "/api/auth/logout",
            "HTTP_AUTHORIZATION": "Bearer test-token",
        }, start)
        return start.call_args.args[0], b"".join(body)

    def test_logout_uses_prepared_cursor_and_commits(self):
        status, _ = self.request_logout()
        self.assertEqual(status, "200 OK")
        self.raw.cursor.assert_called_once_with(prepared=True)
        cursor = self.raw.cursor.return_value
        sql, params = cursor.execute.call_args.args
        self.assertEqual(sql.count("?"), len(params))
        self.raw.commit.assert_called_once()
        cursor.close.assert_called_once()
        self.raw.close.assert_called_once()

    def test_commit_and_rollback_failure_still_close_resources(self):
        self.raw.commit.side_effect = database.mysql.connector.Error("private")
        self.raw.rollback.side_effect = database.mysql.connector.Error("private")
        status, body = self.request_logout()
        self.assertTrue(status.startswith("500"))
        self.assertNotIn(b"private", body)
        self.raw.rollback.assert_called()
        self.raw.cursor.return_value.close.assert_called_once()
        self.raw.close.assert_called_once()

    def test_connection_failure_is_sanitized(self):
        self.driver.side_effect = database.mysql.connector.Error("private")
        status, body = self.request_logout()
        self.assertTrue(status.startswith("500"))
        self.assertNotIn(b"private", body)
        self.assertFalse(self.raw.cursor.called)


@unittest.skipUnless(os.getenv("RUN_MYSQL_CHECK") == "1", "opt-in local MySQL check")
class MySQLCheck(unittest.TestCase):
    def test_prepared_read(self):
        with closing(database.connect()) as connection, closing(connection.cursor()) as cursor:
            cursor.execute("SELECT ?, '?'", (42,))
            self.assertEqual(cursor.fetchall(), [(42, "?")])
            cursor.execute("SELECT role_name FROM roles WHERE role_name = ?", ("Volunteer",))
            self.assertEqual(cursor.fetchall(), [("Volunteer",)])


if __name__ == "__main__":
    unittest.main()
