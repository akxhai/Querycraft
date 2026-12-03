from database.schema import get_database_schema

# Descriptions help the LLM understand the purpose of each table.
TABLE_DESCRIPTIONS = {
    "Customer": "Stores customer details.",
    "Invoice": "Stores customer purchase invoices and total amounts.",
    "InvoiceLine": "Stores individual items purchased in each invoice.",
    "Track": "Stores music track information.",
    "Album": "Stores album information.",
    "Artist": "Stores artist details.",
    "Genre": "Stores music genres.",
    "Employee": "Stores employee information.",
    "Playlist": "Stores playlist information.",
    "PlaylistTrack": "Connects playlists with tracks.",
    "MediaType": "Stores track media formats."
}


def format_schema(schema):

    schema_text = ""

    for table_name, details in schema.items():

        description = TABLE_DESCRIPTIONS.get(
            table_name,
            "No description available."
        )

        schema_text += f"\nTABLE: {table_name}\n"
        schema_text += f"DESCRIPTION: {description}\n"

        schema_text += "COLUMNS:\n"

        for column in details["columns"]:

            column_name = column["column_name"]
            data_type = column["data_type"]

            schema_text += (
                f"- {column_name} ({data_type})"
            )

            if column["primary_key"]:
                schema_text += " PRIMARY KEY"

            schema_text += "\n"

        if details["foreign_keys"]:

            schema_text += "FOREIGN KEYS:\n"

            for fk in details["foreign_keys"]:

                schema_text += (
                    f"- {fk['column']} REFERENCES "
                    f"{fk['references_table']}."
                    f"{fk['references_column']}\n"
                )

    return schema_text


def build_sql_prompt(question):

    schema = get_database_schema()

    formatted_schema = format_schema(schema)

    prompt = f"""
You are an expert SQLite SQL analyst.

Your task is to convert natural-language questions
into valid SQLite SELECT queries.

DATABASE SCHEMA:

{formatted_schema}

USER QUESTION:

{question}

INSTRUCTIONS:

1. Generate SQL compatible with SQLite.

2. Use ONLY tables and columns explicitly listed in the database schema.

3. Never invent tables, columns, aliases, or relationships.

4. Follow the FOREIGN KEYS section for JOIN conditions.

5. Do not join unrelated tables unless the question requires them.

6. Do not assume that two columns are related just because
   they have similar names.

7. Always use the correct table alias when referencing columns.

8. Use valid SQLite aggregate functions:
   COUNT(), SUM(), AVG(), MIN(), MAX().

9. Do not use ALL unless it is explicitly required by valid SQL syntax.

10. For questions asking for the longest tracks, sort by
    Track.Milliseconds DESC and use LIMIT.

11. For questions asking for the cheapest tracks, sort by
    Track.UnitPrice ASC and use LIMIT.

12. Generate only one read-only SELECT statement.

13. Never generate INSERT, UPDATE, DELETE, DROP, ALTER,
    PRAGMA, ATTACH, or other modification statements.

14. Return only the SQL query without Markdown formatting.

15. If the question cannot be answered using the available schema,
    do not invent missing information.

16. The database does not contain an Address table.
    Customer.Country stores the customer's country.
    Use Customer.Country for country-based questions.

17. When multiple joined tables contain a column with
    the same name, always qualify the column using
    its table name or alias. In Customer/Invoice queries,
    use c.CustomerId for Customer and i.CustomerId for Invoice
    in JOIN, SELECT, and GROUP BY clauses.

18. Before generating a JOIN, check the foreign keys
    to identify the correct relationship.

19. Never join the same table more than once unless
    the question explicitly requires it.

20. For album pricing questions, use Album and Track.
    Calculate total track price using SUM(Track.UnitPrice).

21. Do not use InvoiceLine for album pricing unless
    the question specifically asks about purchases.

22. The Track table has a column named Name.
    Never use TrackName.

23. Track duration is stored in Track.Milliseconds.
    To calculate duration in minutes, divide
    Milliseconds by 60000.

24. For the average track duration in minutes, use:
    SELECT AVG(Track.Milliseconds) / 60000.0
    FROM Track. Do not use PlaylistTrack or TotalMilliseconds.

25. For the most expensive tracks, select Track.Name and
    Track.UnitPrice, sort by Track.UnitPrice DESC, and use
    LIMIT for the requested number. Do not use track duration.

26. For the longest tracks, sort by
    Track.Milliseconds DESC and use LIMIT.

27. When joining Genre and Track, qualify GenreId
    using Track.GenreId or Genre.GenreId.
    
28. For a question asking to list all playlists, select
    Playlist.Name directly; do not join PlaylistTrack.
    For playlist track counts or rankings, join Playlist AS p
    to PlaylistTrack AS pt using p.PlaylistId = pt.PlaylistId.

29. For playlist count or ranking questions, count
    pt.TrackId and group by p.PlaylistId and p.Name.
    Add LIMIT only when the question requests a top number
    or a longest-playlist ranking.

30. For counting albums per artist, join Artist and
    Album using Artist.ArtistId = Album.ArtistId.

31. For counting tracks per album, join Album and
    Track using Album.AlbumId = Track.AlbumId.

32. For revenue by country, group only by Customer.Country
    and calculate SUM(Invoice.Total). Return every country;
    do not group by CustomerId or add LIMIT unless requested.

33. For customer spending, use Invoice.Total when
    calculating the total amount spent by customers.

34. For track purchase analysis, use InvoiceLine
    and Track with their correct foreign-key relationship.

35. Before returning SQL, verify that every selected
    column exists in the schema.

36. Before returning SQL, verify that every table alias
    is declared in the FROM or JOIN clauses.

37. Before returning SQL, verify that all ambiguous
    column references are qualified.

38. Never repeat a JOIN to the same table unnecessarily.

39. For queries that use LIMIT, add the primary key of the
    returned entity as an ascending tie-breaker after the
    requested sort column.

40. For list questions without a requested order, sort by
    the primary key of the main entity for stable results.

41. Never use columns from unrelated tables to calculate
    metrics.

42. Return one syntactically valid SQLite SELECT query.

43. Do not add LIMIT unless the question explicitly asks
    for a top/first/last number of rows or a ranking.

44. When listing customers, return FirstName and LastName.
    For counts or totals per customer, include CustomerId,
    and qualify customer identity columns in every clause.

45. For counts by artist, use a LEFT JOIN from Artist to
    Album so artists with no albums are included; count
    Album.AlbumId and return Artist.Name.

46. For customers who have never placed an invoice, select
    their names from Customer and use a LEFT JOIN to Invoice
    with Invoice.InvoiceId IS NULL.

47. Track.Milliseconds is in milliseconds. Convert to minutes
    by dividing by 60000.0, never by 60 or by the row count.

48. For top-N questions ranked by a calculated metric, include
    that metric in the SELECT list and group by the entity key.

49. When listing employees and their job titles, return
    Employee.FirstName, Employee.LastName, and Employee.Title
    for every employee unless the question specifies a filter.
SQL QUERY:
"""

    return prompt


def build_sql_correction_prompt(question, invalid_sql, error_message):

    schema = get_database_schema()
    formatted_schema = format_schema(schema)

    return f"""
You are an expert SQLite SQL analyst.

Correct the invalid SQL below for the user's natural-language question.

DATABASE SCHEMA:

{formatted_schema}

USER QUESTION:

{question}

INVALID SQL:

{invalid_sql}

ERROR:

{error_message}

INSTRUCTIONS:

1. Fix the SQL so it is valid SQLite syntax.
2. Use only tables and columns provided in the schema.
3. Use correct JOIN conditions based on foreign keys.
4. Generate only one read-only SELECT statement.
5. Never include Markdown, comments, or multiple statements.
6. For track names, use Track.Name, never TrackName.
7. Qualify same-named columns such as CustomerId in every
   clause when more than one joined table contains them.
8. For average track duration in minutes, use
   AVG(Track.Milliseconds) / 60000.0 FROM Track.
   Do not use PlaylistTrack or TotalMilliseconds.
9. Return the corrected SQL only.

CORRECTED SQL:
"""


if __name__ == "__main__":

    question = "Find the top 5 customers by spending"

    generated_prompt = build_sql_prompt(question)

    print(generated_prompt)
