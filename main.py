
import pandas as pd

from llm.client import generate_sql
from sql.validator import validate_sql
from database.executor import execute_sql


def main():

    question = "Find the top 5 customers by spending"

    print("\nUser Question:")
    print(question)

    # 1. Generate SQL
    print("\nGenerating SQL using Gemini...")

    try:
        generated_sql = generate_sql(question)
    except Exception as error:
        print("SQL generation failed:", error)
        return

    print("\nGenerated SQL:")
    print(generated_sql)

    # 2. Validate SQL
    print("\nValidating SQL...")

    valid, message = validate_sql(generated_sql)

    if not valid:
        print("SQL validation failed:", message)
        return

    print(message)

    # 3. Execute SQL
    print("\nExecuting SQL...")

    try:
        result = execute_sql(generated_sql)
    except Exception as error:
        print("SQL execution failed:", error)
        return

    # 4. Convert results into DataFrame
    df = pd.DataFrame(
        result["rows"],
        columns=result["columns"]
    )

    # 5. Display results
    print("\nQuery Results:")

    print(df.to_string(index=False))

    print("\nTotal rows returned:", len(df))

    if result["truncated"]:
        print("Warning: Results were truncated.")

    # 6. Basic summary
    print("\nData Summary:")
    print(df.describe(include="all"))


if __name__ == "__main__":
    main()
