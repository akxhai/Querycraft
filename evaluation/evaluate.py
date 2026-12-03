import json
from itertools import combinations
import math
from numbers import Real
from pathlib import Path
import sys
from database.executor import execute_sql
from pipeline import process_question
from sqlglot import parse_one, exp


DATASET_PATH = Path(__file__).parent / "evaluation.json"


def extract_tables(query):
    parsed = parse_one(query, read="sqlite")

    return {
        table.name.casefold()
        for table in parsed.find_all(exp.Table)
    }


def results_match(
    actual,
    expected,
    order_matters=False
):
    actual_rows = [tuple(row) for row in actual["rows"]]
    expected_rows = [tuple(row) for row in expected["rows"]]

    if not actual_rows and not expected_rows:
        return True

    expected_column_count = len(expected["columns"])
    if len(actual["columns"]) < expected_column_count:
        return False

    column_indexes = _matching_column_indexes(
        actual["columns"],
        expected["columns"]
    )
    if column_indexes is not None:
        projected_rows = [
            tuple(row[index] for index in column_indexes)
            for row in actual_rows
        ]

        if _result_rows_match(
            projected_rows,
            expected_rows,
            order_matters
        ):
            return True

    for column_indexes in combinations(
        range(len(actual["columns"])),
        expected_column_count
    ):
        projected_rows = [
            tuple(row[index] for index in column_indexes)
            for row in actual_rows
        ]

        if _result_rows_match(
            projected_rows,
            expected_rows,
            order_matters
        ):
            return True

    return False


def _matching_column_indexes(actual_columns, expected_columns):
    actual_indexes = {}

    for index, column in enumerate(actual_columns):
        key = _normalize_column_name(column)
        actual_indexes.setdefault(key, []).append(index)

    matched_indexes = []
    for column in expected_columns:
        indexes = actual_indexes.get(_normalize_column_name(column), [])

        if not indexes:
            return None

        matched_indexes.append(indexes.pop(0))

    return matched_indexes


def _normalize_column_name(column):
    normalized = "".join(
        character
        for character in column.casefold()
        if character.isalnum()
    )
    return normalized.replace("highest", "max").replace("lowest", "min")


def _result_rows_match(actual_rows, expected_rows, order_matters):
    if order_matters:
        return (
            len(actual_rows) == len(expected_rows)
            and all(
                _rows_equal(actual_row, expected_row)
                for actual_row, expected_row in zip(
                    actual_rows,
                    expected_rows
                )
            )
        )

    unmatched_rows = expected_rows.copy()

    for actual_row in actual_rows:
        matching_index = next(
            (
                index
                for index, expected_row in enumerate(unmatched_rows)
                if _rows_equal(actual_row, expected_row)
            ),
            None
        )

        if matching_index is None:
            return False

        unmatched_rows.pop(matching_index)

    return not unmatched_rows


def _rows_equal(actual, expected):
    if len(actual) != len(expected):
        return False

    for actual_value, expected_value in zip(actual, expected):
        if (
            isinstance(actual_value, Real)
            and not isinstance(actual_value, bool)
            and isinstance(expected_value, Real)
            and not isinstance(expected_value, bool)
        ):
            if not math.isclose(
                actual_value,
                expected_value,
                rel_tol=1e-9,
                abs_tol=1e-9
            ):
                return False
        elif actual_value != expected_value:
            return False

    return True


def evaluate() -> int:

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        questions = json.load(file)

    structure_passed = 0
    semantic_passed = 0
    semantic_total = sum(
        "reference_sql" in test
        for test in questions
    )
    failures = 0

    print("\nSQL ANALYST EVALUATION")
    print("=" * 50)

    for test in questions:

        question = test["question"]
        expected = {
            table.casefold()
            for table in test["expected_tables"]
        }

        try:
            processed = process_question(question)
            generated_sql = processed["sql"]
            print("Generated SQL:", generated_sql)

            actual = extract_tables(generated_sql)
            structure_matches = expected.issubset(actual)

            if structure_matches:
                structure_passed += 1
            
            dataframe = processed["dataframe"]
            result = {
                "columns": list(dataframe.columns),
                "rows": list(
                    dataframe.itertuples(index=False, name=None)
                )
            }
            print("Execution: SUCCESS")
            print("Rows returned:", len(result["rows"]))

            if "reference_sql" in test:
                reference_result = execute_sql(test["reference_sql"])
                semantic_matches = results_match(
                    result,
                    reference_result,
                    order_matters=test.get("order_matters", False)
                )

                if structure_matches and semantic_matches:
                    print(f"\nTest {test['id']}: PASSED (semantic)")
                    semantic_passed += 1
                else:
                    failures += 1
                    print(f"\nTest {test['id']}: FAILED (semantic)")
                    if not structure_matches:
                        print("Missing expected tables:", expected - actual)
                    if not semantic_matches:
                        print("Expected columns:", reference_result["columns"])
                        print("Actual columns:", result["columns"])
                        print("Expected rows:", reference_result["rows"])
                        print("Actual rows:", result["rows"])
            else:
                print(f"\nTest {test['id']}: STRUCTURE ONLY")
                if not structure_matches:
                    failures += 1
                    print("Expected tables:", expected)
                    print("Generated tables:", actual)

        except Exception as error:
            failures += 1
            print(f"\nTest {test['id']}: ERROR")
            print(error)

    total = len(questions)
    print("\n" + "=" * 50)
    print(f"Total Questions: {total}")
    structure_accuracy = (
        structure_passed / total
    ) * 100 if total else 0
    semantic_accuracy = (
        semantic_passed / semantic_total
    ) * 100 if semantic_total else 0
    print(
        f"Expected-table coverage: {structure_passed}/{total} "
        f"({structure_accuracy:.2f}%)"
    )
    print(
        f"Semantic checks: {semantic_passed}/{semantic_total} "
        f"({semantic_accuracy:.2f}%)"
    )
    print(f"Semantic coverage: {semantic_total}/{total}")
    print(f"Failed questions: {failures}")
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(evaluate())