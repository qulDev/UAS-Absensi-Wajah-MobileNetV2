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
        self.assertEqual(ready(), {"status": "ok"})
        connect.return_value.__enter__.return_value.execute.assert_called_once()

    @patch("backend.app.main.psycopg.connect", side_effect=psycopg.Error("secret"))
    def test_unavailable(self, connect):
        with self.assertRaises(HTTPException) as error:
            ready()
        self.assertEqual(error.exception.status_code, 503)
        self.assertNotIn("secret", error.exception.detail)
