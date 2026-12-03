
import sqlglot
from sqlglot import exp

queries = [
    "SELECT readfile('test.txt') FROM Customer",
    "SELECT writefile('test.txt', 'hello') FROM Customer",
    "SELECT random() FROM Customer",
    "SELECT COUNT(*) FROM Customer",
    "SELECT load_extension('test') FROM Customer"
]

for query in queries:

    print("\n" + "=" * 60)
    print("QUERY:", query)

    parsed = sqlglot.parse_one(query, read="sqlite")

    for node in parsed.walk():

        if isinstance(node, exp.Func):

            print("Expression type:", type(node).__name__)
            print("SQL name:", node.sql_name())
            print("Function name:", node.name)
