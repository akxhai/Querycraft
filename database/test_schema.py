
import unittest

from database.schema import get_database_schema


class DatabaseSchemaTests(unittest.TestCase):

    def test_customer_table_has_expected_columns(self):
        schema = get_database_schema()

        self.assertIn("Customer", schema)
        customer_columns = {
            column["column_name"]
            for column in schema["Customer"]["columns"]
        }
        self.assertTrue({"CustomerId", "FirstName", "LastName"}.issubset(
            customer_columns
        ))

    def test_invoice_schema_includes_customer_foreign_key(self):
        schema = get_database_schema()

        self.assertIn(
            {
                "column": "CustomerId",
                "references_table": "Customer",
                "references_column": "CustomerId"
            },
            schema["Invoice"]["foreign_keys"]
        )


if __name__ == "__main__":
    unittest.main()
