"""Unit tests for the first-administrator command."""

from contextlib import redirect_stdout
import io
import unittest
from unittest.mock import MagicMock, patch

import bootstrap_admin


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


if __name__ == "__main__":
    unittest.main()
