
import unittest

from sql.validator import validate_sql


class SecurityValidationTests(unittest.TestCase):

    def test_only_read_only_selects_are_accepted(self):
        cases = (
            (
                "SELECT * FROM Customer; DELETE FROM Customer",
                False
            ),
            ("SELECT * INTO NewTable FROM Customer", False),
            ("SELECT load_extension('test') FROM Customer", False),
            ("SELECT * FROM Customer WHERE 1=1", True),
            ("PRAGMA table_info(Customer)", False),
            ("ATTACH DATABASE 'test.db' AS test", False)
        )

        for query, expected_valid in cases:
            with self.subTest(query=query):
                valid, message = validate_sql(query)
                self.assertEqual(valid, expected_valid, message)


if __name__ == "__main__":
    unittest.main()
