
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import traverse_scope

from database.schema import get_database_schema


def validate_sql(query):

    if not query or not query.strip():
        return False, "SQL query is empty."

    try:
        statements = [
            statement
            for statement in sqlglot.parse(query, read="sqlite")
            if statement is not None
        ]

        # 1. Only one SQL statement
        if len(statements) != 1:
            return False, "Only one SQL statement is allowed."

        parsed_query = statements[0]

        # 2. Only SELECT statements
        if not isinstance(parsed_query, exp.Select):
            return False, "Only SELECT queries are allowed."

        # 3. Reject SELECT INTO
        for select_query in parsed_query.find_all(exp.Select):
            if select_query.args.get("into") is not None:
                return False, "SELECT INTO operations are not allowed."

        # 4. Reject dangerous functions
        blocked_functions = {
            "load_extension",
            "readfile",
            "writefile"
        }

        for function in parsed_query.find_all(exp.Anonymous):

            function_name = str(function.this).casefold()

            if function_name in blocked_functions:
                return False, (
                    f"The {function_name} function is not allowed."
                )

        # 5. Load database schema
        schema = get_database_schema()

        allowed_tables = {
            name.casefold(): name
            for name in schema
        }

        table_columns = {
            name.casefold(): {
                column["column_name"].casefold()
                for column in details["columns"]
            }
            for name, details in schema.items()
        }

        # Stores the output columns exposed by each query scope
        scope_outputs = {}

        # 6. Validate each SQL scope independently
        for scope in traverse_scope(parsed_query):

            selected_sources = scope.selected_sources

            # Build available columns for each source
            source_columns = {}

            for alias, (node, source) in selected_sources.items():

                alias_key = alias.casefold()

                if isinstance(source, exp.Table):

                    table_name = source.name.casefold()

                    if source.db or source.catalog:
                        return False, (
                            "External database or schema references "
                            "are not allowed."
                        )

                    if table_name not in allowed_tables:
                        return False, f"Unauthorized table: {source.name}"

                    source_columns[alias_key] = (
                        table_columns[table_name]
                    )

                else:
                    # CTE or nested query
                    source_columns[alias_key] = scope_outputs.get(
                        id(source), set()
                    )

            # 7. Validate columns belonging to this scope
            select_aliases = {
                item.alias.casefold()
                for item in scope.expression.find_all(exp.Alias)
                if item.alias
            }

            for column in scope.columns:

                column_name = column.name.casefold()

                # Allow *
                if column_name == "*":
                    continue

                # Allow SELECT aliases, for example ORDER BY TotalSpent
                if column_name in select_aliases:
                    continue

                qualifier = column.table.casefold()

                if qualifier:
                    if qualifier not in source_columns:
                        return False, (
                            f"Unknown table or alias: {column.table}"
                        )

                    if column_name not in source_columns[qualifier]:
                        return False, (
                            f"Invalid column '{column.name}' "
                            f"in source '{column.table}'."
                        )

                else:
                    matching_sources = [
                        alias
                        for alias, columns in source_columns.items()
                        if column_name in columns
                    ]

                    if len(matching_sources) == 0:
                        return False, (
                            f"Invalid or unknown column: {column.name}"
                        )

                    if len(matching_sources) > 1:
                        return False, (
                            f"Ambiguous column '{column.name}'. "
                            "Please specify the table or alias."
                        )

            # 8. Determine the columns exposed by this scope
            output_columns = set()

            for item in scope.expression.selects:

                # Case 1: SELECT *
                if isinstance(item, exp.Star):

                    for columns in source_columns.values():
                        output_columns.update(columns)

                # Case 2: SELECT alias.*
                elif (
                    isinstance(item, exp.Column)
                    and isinstance(item.this, exp.Star)
                ):

                    qualifier = item.table.casefold()

                    if qualifier not in source_columns:
                        return False, (
                            f"Unknown table or alias: {item.table}"
                        )

                    output_columns.update(
                        source_columns[qualifier]
                    )

                # Case 3: Normal columns and expressions
                else:

                    output_name = item.alias_or_name

                    if output_name:
                        output_columns.add(output_name.casefold())

                        # 9. Apply explicit CTE column aliases
            parent_cte = scope.expression.parent

            if isinstance(parent_cte, exp.CTE):

                cte_columns = parent_cte.alias_column_names

                if cte_columns:
                    if len(cte_columns) != len(output_columns):
                        return False, (
                            "CTE column count does not match "
                            "the number of selected columns."
                        )

                    output_columns = {
                        name.casefold()
                        for name in cte_columns
                    }

            scope_outputs[id(scope)] = output_columns

        return True, (
            "SQL query is valid and uses authorized tables "
            "and columns."
        )

    except sqlglot.errors.ParseError as error:
        return False, f"SQL syntax error: {error}"

    except Exception as error:
        return False, f"SQL validation error: {error}"


if __name__ == "__main__":

    test_queries = [
        "SELECT * FROM Customer",

        "SELECT CustomerId, FirstName FROM Customer",

        "SELECT c.CustomerId FROM Customer c",

        """
        SELECT c.CustomerId, i.Total
        FROM Customer c
        JOIN Invoice i ON c.CustomerId = i.CustomerId
        """,

        """
        WITH CustomerData AS (
            SELECT CustomerId
            FROM Invoice
        )
        SELECT CustomerId
        FROM CustomerData
        """,

        """
        WITH CustomerData AS (
            SELECT CustomerId
            FROM Invoice
        )
        SELECT Total
        FROM CustomerData
        """,

        "SELECT * FROM UnknownTable",

        "DELETE FROM Customer",

        "SELECT load_extension('test') FROM Customer",

        "SELECT * INTO NewTable FROM Customer"
    ]

    for query in test_queries:

        print("\nQuery:", query)

        valid, message = validate_sql(query)

        print("Valid:", valid)
        print("Message:", message)
