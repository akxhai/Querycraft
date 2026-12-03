
import sqlglot
from sqlglot.optimizer.scope import traverse_scope

query = """
WITH CustomerData AS (
    SELECT CustomerId
    FROM Invoice
)
SELECT Total
FROM CustomerData
"""

expression = sqlglot.parse_one(query, read="sqlite")

for index, scope in enumerate(traverse_scope(expression), start=1):

    print(f"\nScope {index}")
    print("Selected expressions:")

    for item in scope.expression.selects:
        print("SQL:", item.sql())
        print("Alias or name:", item.alias_or_name)
        print("Expression type:", type(item).__name__)

    print("\nSources:")

    for alias, source in scope.sources.items():
        print("Alias:", alias)
        print("Source type:", type(source).__name__)
