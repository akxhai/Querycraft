
import sqlite3

from config import DATABASE_PATH


def get_database_schema():

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Retrieve all table names
    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """)

    tables = cursor.fetchall()

    schema = {}

    for table in tables:

        table_name = table[0]

        # Retrieve column information
        cursor.execute(f'PRAGMA table_info("{table_name}")')

        columns = cursor.fetchall()

        column_details = []

        for column in columns:

            column_name = column[1]
            data_type = column[2]
            is_primary_key = column[5]

            column_details.append({
                "column_name": column_name,
                "data_type": data_type,
                "primary_key": bool(is_primary_key)
            })

        # Retrieve foreign key information
        cursor.execute(f'PRAGMA foreign_key_list("{table_name}")')

        foreign_keys = cursor.fetchall()

        foreign_key_details = []

        for fk in foreign_keys:

            foreign_key_details.append({
                "column": fk[3],
                "references_table": fk[2],
                "references_column": fk[4]
            })

        # Store table information
        schema[table_name] = {
            "columns": column_details,
            "foreign_keys": foreign_key_details
        }

    connection.close()

    return schema


if __name__ == "__main__":

    database_schema = get_database_schema()

    for table_name, details in database_schema.items():

        print(f"\nTABLE: {table_name}")

        print("COLUMNS:")

        for column in details["columns"]:

            print(
                f"  {column['column_name']} "
                f"({column['data_type']})"
                f" - Primary Key: {column['primary_key']}"
            )

        print("FOREIGN KEYS:")

        for fk in details["foreign_keys"]:

            print(
                f"  {fk['column']} -> "
                f"{fk['references_table']}."
                f"{fk['references_column']}"
            )
