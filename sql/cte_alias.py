
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

query = """
WITH CustomerData (CustomerCode) AS (
    SELECT CustomerId
    FROM Customer
)
SELECT CustomerCode
FROM CustomerData
"""

expression = sqlglot.parse_one(query, read="sqlite")

print("=" * 60)
print("CTE DETAILS")
print("=" * 60)

for cte in expression.find_all(exp.CTE):

    print("CTE:", cte)
    print("CTE name:", cte.alias_or_name)
    print("CTE alias:", cte.args.get("alias"))
    print("CTE alias columns:", cte.alias_column_names)
    print("CTE query:", cte.this)

print("\n" + "=" * 60)
print("SCOPE DETAILS")
print("=" * 60)

for index, scope in enumerate(traverse_scope(expression), start=1):

    print(f"\nScope {index}")
    print("Expression:", scope.expression)
    print("Sources:", scope.sources)

    for alias, (node, source) in scope.selected_sources.items():

        print("\nSource alias:", alias)
        print("Source node:", node)
        print("Source type:", type(source).__name__)

        if hasattr(source, "expression"):
            print("Source expression:", source.expression)
