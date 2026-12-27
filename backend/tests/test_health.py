import os
import unittest
from unittest.mock import patch

import psycopg
from fastapi import HTTPException

from backend.app.main import health, ready


class HealthTests(unittest.TestCase):
    def test_health(self):
        self.assertEqual(health(), {"status": "ok"})

    @patch("backend.app.main.psycopg.connect")
    def test_ready(self, connect):
        with patch.dict(os.environ, APP_ENV="server", REGISTRATION_DEMO="postgres"):
            self.assertEqual(ready(), {"status": "ok"})
        connect.return_value.__enter__.return_value.execute.assert_called_once()

    @patch("backend.app.main.psycopg.connect")
    def test_ready_checks_demo_schema(self, connect):
        with patch.dict(os.environ, APP_ENV="local", REGISTRATION_DEMO="postgres"):
            self.assertEqual(ready(), {"status": "ok"})
        execute = connect.return_value.__enter__.return_value.execute
        self.assertEqual(execute.call_count, 2)
        self.assertIn("demo_attendance", execute.call_args.args[0])

    @patch("backend.app.main.psycopg.connect")
    def test_ready_checks_account_schema_when_enabled(self, connect):
        with patch.dict(os.environ, APP_ENV="local", REGISTRATION_DEMO="memory", ACCOUNTS_ENABLED="1", MOBILE_ENROLLMENT_DEMO="0"):
            self.assertEqual(ready(), {"status": "ok"})
        execute = connect.return_value.__enter__.return_value.execute
        self.assertEqual(execute.call_count, 2)
        self.assertIn("account_sessions", execute.call_args.args[0])

    @patch("backend.app.main.psycopg.connect")
    def test_ready_checks_mobile_schema_only_in_local_demo(self, connect):
        with patch.dict(os.environ, APP_ENV="local", REGISTRATION_DEMO="memory", ACCOUNTS_ENABLED="1", MOBILE_ENROLLMENT_DEMO="1"):
            self.assertEqual(ready(), {"status":"ok"})
            execute=connect.return_value.__enter__.return_value.execute
            self.assertEqual(execute.call_count,3)
            self.assertIn("mobile_enrollment_demo",execute.call_args.args[0])
            execute.reset_mock()
            with patch.dict(os.environ, APP_ENV="server"):
                self.assertEqual(ready(),{"status":"ok"})
                self.assertEqual(execute.call_count,2)

    @patch("backend.app.main.psycopg.connect")
    def test_ready_checks_recognition_schema_when_enabled(self, connect):
        with patch.dict(
            os.environ,
            APP_ENV="server",
            ACCOUNTS_ENABLED="1",
            RECOGNITION_ENABLED="1",
            MOBILE_ENROLLMENT_DEMO="0",
        ):
            self.assertEqual(ready(), {"status": "ok"})
        execute = connect.return_value.__enter__.return_value.execute
        self.assertEqual(execute.call_count, 3)
        self.assertIn("face_profiles", execute.call_args.args[0])

    def test_main_does_not_import_recognition_when_disabled(self):
        import sys
        self.assertNotIn("backend.app.main.recognition", sys.modules)
        with patch.dict(os.environ, ACCOUNTS_ENABLED="0", RECOGNITION_ENABLED="0"):
            from backend.app.main import recognition_enabled
            self.assertFalse(recognition_enabled())

    @patch("backend.app.main.psycopg.connect", side_effect=psycopg.Error("secret"))
    def test_unavailable(self, connect):
        with self.assertRaises(HTTPException) as error:
            ready()
        self.assertEqual(error.exception.status_code, 503)
        self.assertNotIn("secret", error.exception.detail)
