import sqlite3
import time

from config import DATABASE_PATH as DB_PATH

MAX_ROWS = 1000
QUERY_TIMEOUT = 5

def check_database_connection():
    """Check whether the SQLite database is accessible."""

    if not DB_PATH.exists():
        return {
            "status": "unavailable",
            "message": "Database file not found."
        }

    try:
        connection = sqlite3.connect(
            DB_PATH.as_uri() + "?mode=ro",
            uri=True,
            timeout=2
        )

        try:
            connection.execute("SELECT 1").fetchone()
        finally:
            connection.close()

        return {"status": "connected"}

    except sqlite3.Error:
        return {
            "status": "unavailable",
            "message": "Could not connect to the database."
        }


def execute_sql(query):
    """
    Execute a validated SQL query using a read-only connection.
    """

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    # Open SQLite in read-only mode
    connection = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True,
        timeout=5
    )

    try:
        # Enforce read-only mode
        connection.execute("PRAGMA query_only = ON")

        # Set a query execution time limit
        start_time = time.monotonic()

        def timeout_check():
            return int(
                time.monotonic() - start_time > QUERY_TIMEOUT
            )

        connection.set_progress_handler(timeout_check, 1000)

        cursor = connection.cursor()

        # Execute SQL
        cursor.execute(query)

        # Retrieve column names
        columns = [
            description[0]
            for description in cursor.description
        ]

        # Retrieve at most MAX_ROWS + 1 records
        rows = cursor.fetchmany(MAX_ROWS + 1)

        truncated = len(rows) > MAX_ROWS
        rows = rows[:MAX_ROWS]

        return {
            "columns": columns,
            "rows": rows,
            "truncated": truncated
        }

    finally:
        connection.close()


if __name__ == "__main__":
    
    print("\nDatabase Health:")
    print(check_database_connection())

    test_query = """
        SELECT
            c.CustomerId,
            c.FirstName,
            c.LastName,
            SUM(i.Total) AS TotalSpending
        FROM Customer c
        JOIN Invoice i
            ON c.CustomerId = i.CustomerId
        GROUP BY c.CustomerId
        ORDER BY TotalSpending DESC
        LIMIT 5
    """

    result = execute_sql(test_query)

    print("\nColumns:")
    print(result["columns"])

    print("\nResults:")
    for row in result["rows"]:
        print(row)

    print("\nTruncated:", result["truncated"])

