
import unittest

from sql.validator import validate_sql


class SQLFunctionValidationTests(unittest.TestCase):

    def test_allowed_and_blocked_functions(self):
        test_queries = (
            (
                "readfile function",
                "SELECT readfile('test.txt') FROM Customer",
                False
            ),
            (
                "writefile function",
                "SELECT writefile('test.txt', 'hello') FROM Customer",
                False
            ),
            (
                "random function",
                "SELECT random() FROM Customer",
                True
            ),
            (
                "COUNT aggregate",
                "SELECT COUNT(*) FROM Customer",
                True
            ),
            (
                "load_extension function",
                "SELECT load_extension('test') FROM Customer",
                False
            )
        )

        for name, query, expected in test_queries:
            with self.subTest(function=name):
                valid, message = validate_sql(query)
                self.assertEqual(valid, expected, message)
