"""Unit tests for the first-administrator command."""

from contextlib import redirect_stdout
import io
import unittest
from unittest.mock import MagicMock, patch

import bootstrap_admin
from login_service import InvalidLoginData, LoginService


class BootstrapAdminCommandTests(unittest.TestCase):
    def run_main(self, passwords, created=None):
        output = io.StringIO()
        connection = MagicMock()
        with patch("builtins.input", side_effect=["Site Admin", "admin@example.invalid"]), \
                patch.object(bootstrap_admin, "getpass", side_effect=passwords), \
                patch.object(bootstrap_admin, "connect", return_value=connection) as connect, \
                patch.object(bootstrap_admin, "create_initial_admin", return_value=created) as create, \
                redirect_stdout(output):
            code = bootstrap_admin.main()
        return code, output.getvalue(), connect, create, connection

    def test_creates_the_first_administrator(self):
        code, output, _, create, connection = self.run_main(
            ["s3cret", "s3cret"], {"email": "admin@example.invalid"})
        self.assertEqual(code, 0)
        create.assert_called_once_with(connection, "Site Admin", "admin@example.invalid", "s3cret")
        connection.close.assert_called_once_with()
        self.assertNotIn("s3cret", output)

    def test_reports_an_existing_administrator(self):
        code, output, *_ = self.run_main(["s3cret", "s3cret"], None)
        self.assertEqual(code, 1)
        self.assertIn("already exists", output)

    def test_password_mismatch_never_opens_the_database(self):
        code, _, connect, create, _ = self.run_main(["one", "two"])
        self.assertEqual(code, 1)
        connect.assert_not_called()
        create.assert_not_called()


class BootstrapAdminPasswordLimitTests(unittest.TestCase):
    """The setup command must not accept a password that login would reject."""

    def test_command_rejects_a_password_longer_than_login_accepts(self):
        password = "x" * 1025
        with self.assertRaises(InvalidLoginData):
            LoginService._validate_password(password)
        output = io.StringIO()
        connection = MagicMock()
        with patch("builtins.input", side_effect=["Site Admin", "admin@example.invalid"]), \
                patch.object(bootstrap_admin, "getpass", side_effect=[password, password]), \
                patch.object(bootstrap_admin, "connect", return_value=connection), \
                redirect_stdout(output):
            code = bootstrap_admin.main()
        self.assertEqual(code, 1)
        self.assertIn("at most 1024 characters", output.getvalue())
        self.assertNotIn(password, output.getvalue())
        connection.cursor.assert_not_called()
        connection.commit.assert_not_called()

    def test_longest_password_login_accepts_creates_the_administrator(self):
        password = "x" * 1024
        LoginService._validate_password(password)
        connection = MagicMock()
        cursor = connection.cursor.return_value
        cursor.fetchone.side_effect = [(1, "Administrator"), (0,)]
        cursor.lastrowid = 1
        user = bootstrap_admin.create_initial_admin(
            connection, "Site Admin", "admin@example.invalid", password)
        self.assertEqual(user["email"], "admin@example.invalid")
        connection.commit.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
