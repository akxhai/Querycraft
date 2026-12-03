import sqlglot
from sqlglot import exp


def explain_sql(query):

    try:
        parsed = sqlglot.parse_one(query, read="sqlite")

        explanation = []
        
        # Extract table names
        tables = {
            table.name
            for table in parsed.find_all(exp.Table)
        }

        if tables:
            explanation.append(
                f"Tables Used: {', '.join(sorted(tables))}"
            )
            
        # Extract selected columns
        select_columns = []

        for column in parsed.find_all(exp.Column):
            if column.name not in select_columns:
                select_columns.append(column.name)

        if select_columns:
            explanation.append(
                f"Columns Used: {', '.join(select_columns)}"
            )
            
        # Extract WHERE conditions
        where_clause = parsed.find(exp.Where)

        if where_clause:
            explanation.append(
                f"Conditions Applied: {where_clause.this.sql(dialect='sqlite')}"
            )

        if parsed.find(exp.Select):
            explanation.append(
                "SELECT: Retrieves the requested columns from the database."
            )

        if parsed.find(exp.From):
            explanation.append(
                "FROM: Specifies the table from which data is retrieved."
            )

        # Extract JOIN information
        joins = parsed.find_all(exp.Join)

        for join in joins:
            join_type = join.args.get("kind") or "INNER"
            table = join.this.sql(dialect="sqlite")

            explanation.append(
                f"JOIN: {join_type} JOIN with {table}."
            )
        if parsed.find(exp.Where):
            explanation.append(
                "WHERE: Filters records based on specified conditions."
            )

        # Extract GROUP BY columns
        group_clause = parsed.find(exp.Group)

        if group_clause:
            group_columns = [
                column.sql(dialect="sqlite")
                for column in group_clause.expressions
            ]

            explanation.append(
                f"Grouped By: {', '.join(group_columns)}"
            )

        # Extract aggregate functions
        aggregate_functions = {
            "COUNT": "Counts the number of records.",
            "SUM": "Calculates the total value.",
            "AVG": "Calculates the average value.",
            "MAX": "Finds the maximum value.",
            "MIN": "Finds the minimum value."
        }

        aggregate_names = set()
        for function in parsed.find_all(exp.AggFunc):
            function_name = function.sql_name().upper()

            if function_name in aggregate_functions and function_name not in aggregate_names:
                aggregate_names.add(function_name)
                explanation.append(
                    f"{function_name}: {aggregate_functions[function_name]}"
                )
        # Extract ALIAS informations
        alias_mapping =[]
        for alias in parsed.find_all(exp.Alias):
            alias_mapping.append(
                f"{alias.alias_or_name} (from {alias.this.sql(dialect='sqlite')})"
            )
        if alias_mapping:
            explanation.append(
                f"Column Aliases: {'; '.join(alias_mapping)}"
            )
        # Extract DISTINCT information
        if parsed.find(exp.Distinct):
            explanation.append(
                "DISTINCT: Ensures that the result set contains unique records."
            )
        # Extract ORDER BY information
        order_clause = parsed.find(exp.Order)

        if order_clause:
            order_details = []

            for item in order_clause.expressions:
                column = item.this.sql(dialect="sqlite")

                direction = (
                    "DESC" if item.args.get("desc") else "ASC"
                )

                order_details.append(f"{column} ({direction})")

            explanation.append(
                f"Sorted By: {', '.join(order_details)}"
            )
        # Extract HAVING information
        having_clause = parsed.find(exp.Having)
        if having_clause:
            explanation.append(
                f"HAVING: Filters groups based on specific conditions: {having_clause.this.sql(dialect='sqlite')}"
            )
        # Extract LIMIT information
        limit_clause = parsed.find(exp.Limit)
        
        if limit_clause:
            limit_value = limit_clause.expression.sql(dialect='sqlite')
            explanation.append(
                f"LIMIT: Returns the maximum of {limit_value} records."
            )

        return explanation

    except Exception as error:
        return [f"Could not explain SQL: {error}"]
    
if __name__ == "__main__":

    query = """
        SELECT GenreId, COUNT(*) AS TotalTracks
        FROM Track
        WHERE UnitPrice > 0.99
        GROUP BY GenreId
        HAVING COUNT(*) > 10
        ORDER BY TotalTracks DESC
        LIMIT 5;
        """
       

    explanations = explain_sql(query)

    print("\nSQL EXPLANATION")
    print("=" * 50)

    for item in explanations:
        print("-", item)