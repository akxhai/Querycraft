import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import mock_open, patch

from database.executor import execute_sql
from evaluation.evaluate import (
    DATASET_PATH,
    evaluate,
    extract_tables,
    results_match
)
from sql.validator import validate_sql


class EvaluationTests(unittest.TestCase):

    def test_live_evaluation_fails_when_question_processing_fails(self):
        dataset = json.dumps([
            {
                "id": 1,
                "question": "List genres",
                "expected_tables": ["Genre"]
            }
        ])

        with (
            patch("builtins.open", mock_open(read_data=dataset)),
            patch(
                "evaluation.evaluate.process_question",
                side_effect=RuntimeError("Ollama unavailable")
            ),
            redirect_stdout(StringIO())
        ):
            self.assertEqual(evaluate(), 1)

    def test_all_questions_have_valid_executable_references(self):
        questions = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

        self.assertEqual(len(questions), 30)

        for question in questions:
            with self.subTest(question_id=question["id"]):
                self.assertIn("reference_sql", question)
                query = question["reference_sql"]
                valid, message = validate_sql(query)

                self.assertTrue(valid, message)
                self.assertTrue(
                    {
                        table.casefold()
                        for table in question["expected_tables"]
                    }.issubset(extract_tables(query))
                )
                execute_sql(query)

    def test_unordered_results_ignore_row_order(self):
        actual = {
            "columns": ["GenreId", "Name"],
            "rows": [(1, "Rock"), (2, "Jazz")]
        }
        expected = {
            "columns": ["genreid", "name"],
            "rows": [(2, "Jazz"), (1, "Rock")]
        }

        self.assertTrue(results_match(actual, expected))

    def test_ordered_results_preserve_row_order(self):
        actual = {
            "columns": ["Name"],
            "rows": [("First",), ("Second",)]
        }
        expected = {
            "columns": ["Name"],
            "rows": [("Second",), ("First",)]
        }

        self.assertFalse(results_match(actual, expected, order_matters=True))

    def test_result_comparison_includes_duplicate_rows(self):
        actual = {"columns": ["Name"], "rows": [("Rock",), ("Rock",)]}
        expected = {"columns": ["Name"], "rows": [("Rock",)]}

        self.assertFalse(results_match(actual, expected))

    def test_result_comparison_allows_different_aliases(self):
        actual = {"columns": ["count(*)"], "rows": [(3503,)]}
        expected = {"columns": ["TrackCount"], "rows": [(3503,)]}

        self.assertTrue(results_match(actual, expected))

    def test_result_comparison_checks_column_count(self):
        actual = {"columns": ["Name"], "rows": [("Rock",)]}
        expected = {
            "columns": ["GenreId", "Name"],
            "rows": [(1, "Rock")]
        }

        self.assertFalse(results_match(actual, expected))

    def test_empty_results_match_despite_different_columns(self):
        actual = {"columns": ["CustomerId"], "rows": []}
        expected = {
            "columns": ["FirstName", "LastName"],
            "rows": []
        }

        self.assertTrue(results_match(actual, expected))

    def test_numeric_results_allow_floating_point_rounding(self):
        actual = {"columns": ["Total"], "rows": [(2328.6000000001,)]}
        expected = {"columns": ["Total"], "rows": [(2328.6,)]}

        self.assertTrue(results_match(actual, expected))

    def test_detects_reversed_top_customer_sort(self):
        questions = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
        reference_sql = next(
            test["reference_sql"]
            for test in questions
            if test["id"] == 3
        )

        expected = execute_sql(reference_sql)
        reversed_sql = reference_sql.replace(
            "SUM(i.Total) DESC",
            "SUM(i.Total) ASC",
            1
        )
        self.assertNotEqual(reversed_sql, reference_sql)
        actual = execute_sql(reversed_sql)

        self.assertFalse(
            results_match(actual, expected, order_matters=True)
        )


if __name__ == "__main__":
    unittest.main()
