# Querycraft SQL Analyst

**Natural Language to SQL using Googlt-Gemini, FastAPI, React, and SQLite**
### Your Data. Your Language. One Query Away.

Querycraft SQL Analyst is an AI-powered application that converts natural-language questions into validated, read-only SQL queries and displays the results through an interactive React dashboard.

The application uses the Google Gemini API to generate SQL, SQLGlot to validate queries, SQLite to execute them safely, and FastAPI to connect the backend with the React frontend.

The dashboard provides SQL explanations, interactive data visualizations, dynamic KPI cards, data exports, and query history.

## Features

### AI-Powered SQL Generation
- Convert natural-language questions into SQL queries.
- Use the Google Gemini API.
- Generate schema-aware SQL using database metadata.
- Automatically correct invalid SQL queries with error-aware retries.

### SQL Validation and Security
- Validate SQL queries using SQLGlot.
- Allow only SELECT queries.
- Check table and column authorization.
- Reject multiple statements and unauthorized database operations.
- Execute queries in read-only SQLite mode.
- Apply a five-second query timeout.
- Limit query results to 1,000 rows.

### Chat-Style Workspace and Results
- Start from a dark, chat-style workspace with recent queries in the sidebar.
- Enter the API access key through the connection settings when required.
- Use example questions or start a fresh query from the composer.
- Display generated SQL queries.
- Explain SQL operations in understandable language.
- Display query results in paginated interactive tables (25, 50, or 100 rows
  per page).
- Calculate KPIs from numeric result columns.
- Generate interactive bar, line, and pie charts.
- Display query execution time.

### Data Export
- Export query results as CSV.
- Export query results as Excel.
- Download results directly from the dashboard.
- Clearly mark CSV and Excel downloads when the 1,000-row execution cap was
  reached; exports include all rows returned by the query.

### Query History
- Store query history in browser storage.
- Reuse previous questions with one click.
- Run previous queries again without manually entering them.
- Clear the stored history from the sidebar.
- Delete individual history entries.
- Export query history as CSV, including saved chart settings.
- Save and restore chart type, metric, and category preferences per query.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React |
| Programming Language | TypeScript |
| Frontend Build Tool | Vite |
| Styling | CSS |
| Backend | Python, FastAPI |
| API Server | Uvicorn |
| Large Language Model | Google Gemini |
| Default Model | Gemini 3.5 Flash Lite |
| SQL Validation | SQLGlot |
| Database | SQLite |
| Data Processing | Pandas |
| Data Visualization | Plotly |

## System Architecture

```text
                 User
                  |
                  v
       React + TypeScript + Vite
                  |
                  | HTTP / JSON
                  v
             FastAPI
                  |
                  v
          Python SQL Pipeline
                  |
          +-------+-------+
          |               |
          v               v
     Gemini API       SQLGlot
     SQL Generation   Validation
          |               |
          +-------+-------+
                  |
                  v
          SQLite Database
          Read-only Execution
                  |
                  v
           Query Results
                  |
                  v
             FastAPI
                  |
                  v
          React Dashboard
                  |
          +-------+-------+
          |       |       |
          v       v       v
        KPIs   Charts   Exports
```

## Application Workflow

1. The user enters a natural-language question in the React dashboard.
2. React sends a POST request to the FastAPI `/api/query` endpoint.
3. FastAPI validates the incoming request and invokes the existing Python SQL pipeline.
4. The pipeline retrieves database schema information and sends the question to Gemini.
5. Gemini generates an SQL query.
6. SQLGlot validates the generated query against the database schema and security rules.
7. If SQL generation, validation, or execution fails, the pipeline can request up to two SQL correction attempts.
8. SQLite executes the validated query in read-only mode.
9. The backend returns the generated SQL, explanation, result columns, rows, and execution metadata.
10. React displays the results through tables, KPI cards, and interactive charts.
11. Users can export results and reuse previous queries through browser-persisted history.

## Project Structure

```text
querycraft-sql-analyst/
│
├── backend/
│   └── ...
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   └── ...
│   ├── package.json
│   └── vite.config.ts
│
├── database/
│   ├── chinook.db
│   ├── schema.py
│   └── executor.py
│
├── llm/
│   ├── client.py
│   └── prompt.py
│
├── sql/
│   ├── validator.py
│   └── explanation.py
│
├── evaluation/
│   ├── test_questions.json
│   └── evaluate.py
│
├── visualization/
│
├── app.py
├── pipeline.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

## Requirements

- Python 3.11 or newer
- Node.js 20.19 or newer
- npm
- A Google Gemini API key
- Git (optional, for version control)

## Installation and Setup

### 1. Clone the Repository

```powershell
git clone https://github.com/akxhai/Querycraft.git
cd Querycraft
```

### 2. Create a Python Virtual Environment

```powershell
python -m venv venv
```

Activate the environment:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Backend Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure Gemini

Create a Gemini API key in Google AI Studio, then add it to `.env`.

### 5. Configure Environment Variables

Copy `.env.example` to `.env` in the project root and adjust the values:

```env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
DATABASE_PATH=database/chinook.db
API_HOST=127.0.0.1
API_PORT=8000
API_KEY=
CORS_ALLOWED_ORIGINS=http://localhost:5173
```

Relative database paths are resolved from the project root. The backend reads
these settings from `.env`; values already set in the process environment take
precedence.

`API_KEY` may be left blank for a loopback-only local server. To bind to a
non-loopback address, configure an API key of at least 32 characters; the
server refuses to start without one. Generate a key with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Keep the key only in the backend `.env`. The dashboard asks for it and keeps it
in page memory; it is not embedded in the frontend build or saved by the
browser. `CORS_ALLOWED_ORIGINS` is a comma-separated allowlist for a separately
hosted frontend. Keep `GEMINI_API_KEY` only in the backend `.env`; never expose
it in the frontend or frontend build.

### 6. Start the FastAPI Backend

From the project root, start the configured backend with:

```powershell
python run.py
```

The API will be available at the configured `API_HOST` and `API_PORT`
(by default):

```text
http://127.0.0.1:8000
```

FastAPI documentation:

```text
http://127.0.0.1:8000/docs
```

### 7. Start the React Frontend

Open another terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open the Vite URL displayed in the terminal, usually:

```text
http://localhost:5173
```

The development server proxies API requests to the FastAPI backend.

If the backend uses a different address or port, configure the Vite proxy target before starting the frontend:

```powershell
$env:VITE_API_TARGET = "http://127.0.0.1:8001"
npm run dev
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check API health |
| POST | `/api/query` | Generate SQL and execute a natural-language question |
| POST | `/api/export/excel` | Export query results to Excel |

Interactive API documentation is available at `/docs`.

All API endpoints, including health diagnostics, require the bearer key when
`API_KEY` is configured. Query and Excel-export requests are limited to
10 requests per minute per client IP; health checks are limited to 60 per
minute. For remote deployment, terminate HTTPS at a trusted reverse proxy and
do not expose the Uvicorn development server directly to the public internet.

## Example Usage

**User question:**

```text
List the top 5 customers by spending
```

**Generated SQL:**

```sql
SELECT
    c.CustomerId,
    c.FirstName,
    c.LastName,
    SUM(i.Total) AS TotalSpent
FROM Customer AS c
JOIN Invoice AS i
    ON c.CustomerId = i.CustomerId
GROUP BY
    c.CustomerId,
    c.FirstName,
    c.LastName
ORDER BY TotalSpent DESC
LIMIT 5;
```

**Example query results:**

| Customer | Total Spent |
|---|---:|
| Helena Holý | 49.62 |
| Richard Cunningham | 47.62 |
| Luis Rojas | 46.62 |
| Ladislav Kovács | 45.62 |
| Hugh O'Reilly | 45.62 |

The dashboard also displays the SQL explanation, execution time, and other applicable analytics.

## Evaluation

### Automated tests (offline)

From the project root, install the test dependencies and run the test suite:

```powershell
python -m pip install -r requirements-test.txt
python -m unittest discover -v
```

These tests cover the API contract, SQL validation, database schema, and
evaluation-result comparisons. They mock SQL generation and do not require a
running Gemini API key and network access.

### Live Gemini evaluation

With `GEMINI_API_KEY` configured, run the full
30-question evaluation:

```powershell
python -m evaluation.evaluate
```

This command calls the live model and returns a nonzero exit code if any
question fails.

The project includes a 30-question evaluation dataset for testing natural-language-to-SQL generation.

The evaluation checks:
- Expected table coverage.
- SQL validation.
- Query execution.
- Semantic correctness against the evaluation criteria.

**Recorded evaluation results:**

| Metric | Result |
|---|---:|
| Total Questions | 30 |
| Expected-table Coverage | 30/30 |
| Semantic Checks | 30/30 |
| Semantic Coverage | 30/30 |

These results represent the current evaluation dataset and its checking criteria.

## Production Build

Build the React frontend:

```powershell
Set-Location frontend
npm run build
```

Return to the project root:

```powershell
Set-Location ..
```

Start the backend:

```powershell
python run.py
```

The backend uses `API_HOST` and `API_PORT` from `.env` and serves the built
React application and API endpoints from the same origin.

## Deployment

QueryCraft AI is deployed using Render.

Live application: https://querycraft-1-zgrl.onrender.com

The deployed application uses:

Render for hosting the web application.

FastAPI for backend processing.

SQLite for database storage.

## Future Scope

QueryCraft AI can be extended with several advanced features to improve its intelligence, usability, scalability, and practical applications.

- **Multi-Database Support:** Extend compatibility beyond SQLite to PostgreSQL, MySQL, and other relational database systems.
- **Advanced LLM Integration:** Support multiple language models and compare their SQL generation accuracy, execution success, and response times.
- **Improved Query Accuracy:** Implement advanced prompt engineering, schema linking, query refinement, and context-aware SQL generation.
- **Multi-Turn Conversations:** Enable users to ask follow-up questions using previous queries and results as context.
- **Role-Based Access Control:** Introduce user authentication, database permissions, and role-based access to improve security.
- **Advanced Data Visualization:** Provide more interactive charts, customizable dashboards, and automated visualization recommendations.
- **Query Optimization:** Analyze generated SQL queries and suggest improvements for better execution performance.
- **Cloud Deployment:** Deploy the application to a cloud platform to support remote access and multiple users.
- **Database Schema Visualization:** Provide interactive database schema diagrams to help users understand table relationships.
- **Automated Evaluation:** Expand the evaluation framework with larger datasets and metrics to continuously measure SQL generation accuracy and reliability.

These enhancements can transform QueryCraft AI into a more powerful, scalable, and intelligent database analytics platform.
---

**Querycraft SQL Analyst**  
*Ask questions. Generate SQL. Explore your data.*
