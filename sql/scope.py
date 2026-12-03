
import sqlglot
from sqlglot.optimizer.scope import traverse_scope

queries = {
    "CTE": """
        WITH CustomerData AS (
            SELECT CustomerId
            FROM Invoice
        )
        SELECT Total
        FROM CustomerData
    """,

    "Nested Query": """
        SELECT *
        FROM (
            SELECT CustomerId, Total
            FROM Invoice
        ) AS temp
    """,

    "JOIN": """
        SELECT c.CustomerId, i.Total
        FROM Customer c
        JOIN Invoice i
        ON c.CustomerId = i.CustomerId
    """
}

for name, query in queries.items():

    print("\n" + "=" * 60)
    print("QUERY:", name)

    expression = sqlglot.parse_one(query, read="sqlite")

    for index, scope in enumerate(traverse_scope(expression), start=1):

        print(f"\nScope {index}")
        print("Expression:", scope.expression)
        print("Sources:", scope.sources)
        print("Columns:", scope.columns)
        print("Selected sources:", scope.selected_sources)
