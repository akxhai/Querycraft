import json
import unittest
from unittest.mock import patch

from llm.client import (
    InvalidSQLResponseError,
    check_gemini_connection,
    generate_sql,
    normalize_sql_response
)
from sql.validator import validate_sql


class NormalizeSQLResponseTests(unittest.TestCase):

    @patch("llm.client.GEMINI_API_KEY", "test-gemini-key")
    @patch("llm.client.GEMINI_MODEL", "gemini-3.5-flash-lite")
    @patch("llm.client.urllib.request.urlopen")
    def test_health_check_sends_gemini_api_key(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = (
            b'{"name":"models/gemini-3.5-flash-lite"}'
        )

        result = check_gemini_connection()

        request = urlopen.call_args.args[0]
        headers = {
            name.lower(): value
            for name, value in request.header_items()
        }
        self.assertEqual(headers["x-goog-api-key"], "test-gemini-key")
        self.assertTrue(result["model_available"])

    @patch("llm.client.GEMINI_API_KEY", "test-gemini-key")
    @patch("llm.client.GEMINI_MODEL", "gemini-3.5-flash-lite")
    @patch("llm.client.urllib.request.urlopen")
    def test_generate_sql_sends_gemini_api_key(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = (
            b'{"candidates":[{"content":{"parts":[{"text":"SELECT Name FROM Genre"}]}}]}'
        )

        generate_sql("List all genres")

        request = urlopen.call_args.args[0]
        headers = {
            name.lower(): value
            for name, value in request.header_items()
        }
        self.assertEqual(
            headers["x-goog-api-key"],
            "test-gemini-key"
        )

    @patch("llm.client.GEMINI_API_KEY", "test-gemini-key")
    @patch("llm.client.GEMINI_MODEL", "gemini-3.5-flash-lite")
    @patch("llm.client.urllib.request.urlopen")
    def test_generate_sql_uses_deterministic_options(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = (
            b'{"candidates":[{"content":{"parts":[{"text":"SELECT Name FROM Genre"}]}}]}'
        )

        self.assertEqual(generate_sql("List all genres"), "SELECT Name FROM Genre")

        request = urlopen.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(
            payload["generationConfig"],
            {"temperature": 0, "maxOutputTokens": 2048}
        )

    def test_accepts_plain_select(self):
        sql = "SELECT Name FROM Genre"

        self.assertEqual(normalize_sql_response(sql), sql)

    def test_unwraps_a_complete_sql_markdown_fence(self):
        self.assertEqual(
            normalize_sql_response("```sql\nSELECT Name FROM Genre;\n```"),
            "SELECT Name FROM Genre"
        )

    def test_removes_surrounding_explanations_and_markdown(self):
        response = (
            "Here is the SQL query:\n"
            "```sql\n"
            "SELECT Name FROM Genre;\n"
            "```\n"
            "This query returns every genre."
        )

        self.assertEqual(
            normalize_sql_response(response),
            "SELECT Name FROM Genre"
        )

    def test_extracts_sql_between_explanation_lines(self):
        response = (
            "The query is:\n"
            "SELECT Name FROM Genre\n"
            "It returns the genre names."
        )

        self.assertEqual(
            normalize_sql_response(response),
            "SELECT Name FROM Genre"
        )

    def test_extracts_inline_sql_after_a_label(self):
        self.assertEqual(
            normalize_sql_response("SQL query: SELECT Name FROM Genre"),
            "SELECT Name FROM Genre"
        )

    def test_strips_explanation_after_a_terminated_query(self):
        self.assertEqual(
            normalize_sql_response(
                "SELECT Name FROM Genre; This lists all genres."
            ),
            "SELECT Name FROM Genre"
        )

    def test_extracted_statement_passes_to_validator(self):
        sql = normalize_sql_response(
            "Here is the query:\n"
            "```sql\n"
            "SELECT Name FROM Genre;\n"
            "```\n"
            "This lists all genres."
        )

        valid, _ = validate_sql(sql)

        self.assertTrue(valid)

    def test_rejects_multiple_statements(self):
        with self.assertRaises(InvalidSQLResponseError):
            normalize_sql_response(
                "SELECT Name FROM Genre; SELECT Name FROM Artist"
            )

    def test_rejects_non_select_statements(self):
        with self.assertRaises(InvalidSQLResponseError):
            normalize_sql_response("DELETE FROM Genre")


if __name__ == "__main__":
    unittest.main()
