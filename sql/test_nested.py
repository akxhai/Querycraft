
import unittest

from sql.validator import validate_sql

test_queries = [
    (
        "Valid CTE",
        """
        WITH CustomerSpending AS (
            SELECT CustomerId, SUM(Total) AS Spending
            FROM Invoice
            GROUP BY CustomerId
        )
        SELECT * FROM CustomerSpending
        """,
        True
    ),
    (
        "CTE with unauthorized table",
        """
        WITH CustomerSpending AS (
            SELECT * FROM UnknownTable
        )
        SELECT * FROM CustomerSpending
        """,
        False
    ),
    (
        "Nested query with unauthorized table",
        """
        SELECT *
        FROM (
            SELECT * FROM UnknownTable
        ) AS temp
        """,
        False
    ),
    (
        "CTE with invalid output column",
        """
        WITH CustomerData AS (
            SELECT CustomerId FROM Customer
        )
        SELECT Total FROM CustomerData
        """,
        False
    ),
    (
        "Invalid CTE output column",
        """
        WITH CustomerData AS (
            SELECT CustomerId
            FROM Invoice
        )
        SELECT Total
        FROM CustomerData
        """,
        False
    ),
    (
        "Valid CTE with SELECT *",
        """
        WITH CustomerData AS (
            SELECT *
            FROM Invoice
        )
        SELECT Total
        FROM CustomerData
        """,
        True
    ),
    (
        "Valid nested query with SELECT *",
        """
        SELECT Total
        FROM (
            SELECT *
            FROM Invoice
        ) AS InvoiceData
        """,
        True
    ),
    (
        "Valid nested query",
        """
        SELECT *
        FROM (
            SELECT CustomerId, Total
            FROM Invoice
        ) AS temp
        """,
        True
    ),
    (
        "Valid CTE with explicit column alias",
        """
        WITH CustomerData (CustomerCode) AS (
            SELECT CustomerId
            FROM Customer
        )
        SELECT CustomerCode
        FROM CustomerData
        """,
        True
    ),

    (
        "Invalid CTE reference after column alias",
        """
        WITH CustomerData (CustomerCode) AS (
            SELECT CustomerId
            FROM Customer
        )
        SELECT CustomerId
        FROM CustomerData
        """,
        False
    )
]

class NestedSQLValidationTests(unittest.TestCase):

    def test_valid_and_invalid_nested_queries(self):
        for name, query, expected in test_queries:
            with self.subTest(query=name):
                valid, message = validate_sql(query)
                self.assertEqual(valid, expected, message)


if __name__ == "__main__":
    unittest.main()