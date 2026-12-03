
from sql.validator import validate_sql

test_queries = [
    (
        "PRAGMA statement",
        "PRAGMA table_info(Customer)",
        False
    ),
    (
        "ATTACH DATABASE",
        "ATTACH DATABASE 'test.db' AS test",
        False
    ),
    (
        "DETACH DATABASE",
        "DETACH DATABASE test",
        False
    ),
    (
        "Multiple statements",
        "SELECT * FROM Customer; DELETE FROM Customer",
        False
    ),
    (
        "SQLite system table",
        "SELECT * FROM sqlite_master",
        False
    ),
    (
        "Unknown table",
        "SELECT * FROM SecretData",
        False
    ),
    (
        "Normal SELECT",
        "SELECT CustomerId FROM Customer",
        True
    ),
]

for name, query, expected in test_queries:

    valid, message = validate_sql(query)

    print("\n" + "=" * 55)
    print("TEST:", name)
    print("Expected:", expected)
    print("Actual:", valid)
    print("Result:", "PASS" if valid == expected else "FAIL")
    print("Message:", message)
