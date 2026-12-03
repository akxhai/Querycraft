import sqlite3

from config import DATABASE_PATH

connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

# Check database integrity
cursor.execute("PRAGMA integrity_check")
print("Database status:", cursor.fetchone()[0])

# Retrieve table names
cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name
""")

tables = cursor.fetchall()

print("\nAvailable tables:")

for table in tables:
    print("-", table[0])

# Count records
print("\nRecord counts:")

for table in tables:
    table_name = table[0]
    cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
    print(f"{table_name}: {cursor.fetchone()[0]}")

connection.close()