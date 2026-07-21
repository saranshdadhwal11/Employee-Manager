import os
import tempfile
import unittest

import main


class AuthFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_auth.db")
        main.DB_FILE = self.db_path

    def test_register_and_authenticate_user(self):
        user = main.register_user("test@example.com", "mypassword", "Test User")
        self.assertEqual(user["email"], "test@example.com")

        authenticated = main.authenticate_user("test@example.com", "mypassword")
        self.assertIsNotNone(authenticated)
        self.assertEqual(authenticated["email"], "test@example.com")

        wrong_password = main.authenticate_user("test@example.com", "wrong")
        self.assertIsNone(wrong_password)


if __name__ == "__main__":
    unittest.main(verbosity=2)
