import unittest
from unittest.mock import patch

import pipeline
from llm.client import InvalidSQLResponseError


class ProcessQuestionTests(unittest.TestCase):

    @patch("pipeline.execute_sql")
    @patch("pipeline.validate_sql", return_value=(True, "valid"))
    @patch("pipeline.generate_sql")
    def test_retries_a_non_sql_model_response(
        self,
        generate_sql,
        validate_sql,
        execute_sql
    ):
        invalid_response = "Here is the SQL: SELECT Name FROM Genre"
        generate_sql.side_effect = [
            InvalidSQLResponseError(
                invalid_response,
                "Gemini must return one standalone SQLite SELECT query."
            ),
            "SELECT Name FROM Genre"
        ]
        execute_sql.return_value = {
            "columns": ["Name"],
            "rows": [("Rock",)],
            "truncated": False
        }

        result = pipeline.process_question("List genres")

        self.assertEqual(result["sql"], "SELECT Name FROM Genre")
        self.assertEqual(result["correction_attempts"], 1)
        self.assertEqual(generate_sql.call_count, 2)
        self.assertEqual(
            generate_sql.call_args.kwargs["invalid_sql"],
            invalid_response
        )
        self.assertEqual(validate_sql.call_count, 1)


if __name__ == "__main__":
    unittest.main()
