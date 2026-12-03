
import unittest

from sql.validator import validate_sql


class TestSQLSecurity(unittest.TestCase):

    def test_select_query_allowed(self):
        valid, _ = validate_sql("SELECT * FROM Customer")
        self.assertTrue(valid)

    def test_delete_blocked(self):
        valid, _ = validate_sql("DELETE FROM Customer")
        self.assertFalse(valid)

    def test_multiple_statements_blocked(self):
        valid, _ = validate_sql(
            "SELECT * FROM Customer; DELETE FROM Customer"
        )
        self.assertFalse(valid)

    def test_unknown_table_blocked(self):
        valid, _ = validate_sql("SELECT * FROM UnknownTable")
        self.assertFalse(valid)

    def test_load_extension_blocked(self):
        valid, _ = validate_sql(
            "SELECT load_extension('test') FROM Customer"
        )
        self.assertFalse(valid)

    def test_readfile_blocked(self):
        valid, _ = validate_sql(
            "SELECT readfile('test.txt') FROM Customer"
        )
        self.assertFalse(valid)

    def test_writefile_blocked(self):
        valid, _ = validate_sql(
            "SELECT writefile('test.txt', 'data') FROM Customer"
        )
        self.assertFalse(valid)

    def test_select_into_blocked(self):
        valid, _ = validate_sql(
            "SELECT * INTO NewTable FROM Customer"
        )
        self.assertFalse(valid)

    def test_pragma_blocked(self):
        valid, _ = validate_sql("PRAGMA table_info(Customer)")
        self.assertFalse(valid)

    def test_attach_blocked(self):
        valid, _ = validate_sql(
            "ATTACH DATABASE 'test.db' AS test"
        )
        self.assertFalse(valid)


if __name__ == "__main__":
    unittest.main()
