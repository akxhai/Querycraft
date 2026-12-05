import unittest
from io import BytesIO
from uuid import uuid4
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app import app
from backend.main import app as backend_app
from config import CORS_ALLOWED_ORIGINS


class APIContractTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._api_key_override = patch("app.API_KEY", None)
        cls._api_key_override.start()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls._api_key_override.stop()

    def test_backend_entrypoint_reuses_the_protected_api(self):
        self.assertIs(backend_app, app)

    def test_all_api_routes_require_a_bearer_key_when_configured(self):
        api_key = "x" * 32
        excel_payload = {"columns": ["Name"], "rows": [["Rock"]]}

        with (
            patch("app.API_KEY", api_key),
            patch(
                "app.check_database_connection",
                return_value={"status": "connected"}
            ),
            patch(
                "app.check_gemini_connection",
                return_value={
                    "status": "connected",
                    "model": "gemini-3.5-flash-lite",
                    "model_available": True
                }
            )
        ):
            responses = (
                self.client.get("/api/health"),
                self.client.post(
                    "/api/query",
                    json={"question": "List genres"}
                ),
                self.client.post("/api/export/excel", json=excel_payload)
            )

            for response in responses:
                self.assertEqual(response.status_code, 401)
                self.assertEqual(
                    response.headers["www-authenticate"],
                    "Bearer"
                )

            invalid = self.client.get(
                "/api/health",
                headers={"Authorization": f"Bearer {'y' * 32}"}
            )
            authorized = self.client.get(
                "/api/health",
                headers={"Authorization": f"Bearer {api_key}"}
            )

        self.assertEqual(invalid.status_code, 401)
        self.assertEqual(authorized.status_code, 200)

    def test_query_endpoint_enforces_rate_limit(self):
        client = TestClient(
            app,
            client=(f"rate-limit-{uuid4().hex}", 12345)
        )
        result = {
            "sql": "SELECT Name FROM Genre",
            "dataframe": pd.DataFrame({"Name": ["Rock"]}),
            "truncated": False,
            "execution_time": 0.01
        }

        with patch("app.process_question", return_value=result):
            responses = [
                client.post("/api/query", json={"question": "List genres"})
                for _ in range(11)
            ]

        self.assertEqual(
            [response.status_code for response in responses],
            [200] * 10 + [429]
        )

    def test_cors_preflight_allows_authorization_header(self):
        if not CORS_ALLOWED_ORIGINS:
            self.skipTest("No cross-origin frontend origins are configured.")

        origin = CORS_ALLOWED_ORIGINS[0]
        response = self.client.options(
            "/api/query",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            origin
        )
        self.assertIn(
            "authorization",
            response.headers["access-control-allow-headers"].lower()
        )

    @patch("app.check_gemini_connection")
    @patch("app.check_database_connection")
    def test_health_endpoint_returns_dependency_status(
        self, check_database, check_gemini
    ):
        check_database.return_value = {"status": "connected"}

        check_gemini.return_value = {
            "status": "connected",
            "model": "gemini-3.5-flash-lite",
            "model_available": True
        }

        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["status"], "healthy")
        self.assertEqual(result["checks"]["database"]["status"], "connected")
        self.assertTrue(result["checks"]["gemini"]["model_available"])

    @patch("app.process_question")
    def test_query_endpoint_returns_result_contract(self, process_question):
        process_question.return_value = {
            "sql": "SELECT Name FROM Genre",
            "dataframe": pd.DataFrame({"Name": ["Rock", "Jazz"]}),
            "truncated": False,
            "execution_time": 0.01
        }

        response = self.client.post(
            "/api/query",
            json={"question": "  List genres  "}
        )
        result = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(result["question"], "List genres")
        self.assertEqual(result["sql"], "SELECT Name FROM Genre")
        self.assertTrue(result["explanation"])
        self.assertEqual(result["columns"], ["Name"])
        self.assertEqual(result["rows"], [["Rock"], ["Jazz"]])
        self.assertEqual(result["row_count"], 2)
        self.assertFalse(result["truncated"])
        self.assertEqual(result["execution_time"], 0.01)
        process_question.assert_called_once_with("List genres")

    def test_query_endpoint_rejects_empty_question(self):
        response = self.client.post(
            "/api/query",
            json={"question": " "}
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"],
            "Enter a question before running a query."
        )

    @patch("app.process_question", side_effect=RuntimeError("LLM unavailable"))
    def test_query_endpoint_reports_processing_errors(self, process_question):
        with self.assertLogs("app", level="ERROR"):
            response = self.client.post(
                "/api/query",
                json={"question": "List genres"}
            )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"], "Query processing failed.")
        process_question.assert_called_once_with("List genres")

    def test_excel_export_returns_a_workbook(self):
        response = self.client.post(
            "/api/export/excel",
            json={
                "columns": ["Name"],
                "rows": [["Rock"], ["Jazz"]]
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["content-type"],
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
        workbook = load_workbook(BytesIO(response.content), read_only=True)
        worksheet = workbook["Query Results"]
        self.assertEqual(
            list(worksheet.values),
            [("Name",), ("Rock",), ("Jazz",)]
        )
        workbook.close()

    def test_excel_export_rejects_mismatched_row_width(self):
        response = self.client.post(
            "/api/export/excel",
            json={
                "columns": ["Name"],
                "rows": [["Rock", "Unexpected"]]
            }
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"],
            "Every row must have the same number of values as columns."
        )


if __name__ == "__main__":
    unittest.main()
