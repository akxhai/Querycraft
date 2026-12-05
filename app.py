import hmac
import json
import logging
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import API_KEY, CORS_ALLOWED_ORIGINS
from database.executor import check_database_connection
from llm.client import check_gemini_connection

from pipeline import process_question
from sql.explanation import explain_sql

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

logger = logging.getLogger(__name__)
app = FastAPI(title="SQL Analyst")

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ALLOWED_ORIGINS),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

limiter = Limiter(key_func=get_remote_address)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

bearer_scheme = HTTPBearer(auto_error=False)


def require_api_key(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)
) -> None:
    if API_KEY is None:
        return

    if credentials is None or not hmac.compare_digest(
        credentials.credentials,
        API_KEY
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "Bearer"}
        )


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class ExcelExportRequest(BaseModel):
    columns: list[str] = Field(min_length=1, max_length=100)
    rows: list[list[Any]] = Field(max_length=1000)


@app.get("/api/health", dependencies=[Depends(require_api_key)])
@limiter.limit("60/minute")
@app.get("/api/health", dependencies=[Depends(require_api_key)])
@limiter.limit("60/minute")
def health_check(request: Request):
    database = check_database_connection()
    gemini = check_gemini_connection()

    healthy = (
        database["status"] == "connected"
        and gemini["status"] == "connected"
        and gemini["model_available"]
    )

    return {
        "status": "healthy" if healthy else "degraded",
        "checks": {
            "database": database,
            "gemini": gemini
        }
    }

@app.post("/api/query", dependencies=[Depends(require_api_key)])
@limiter.limit("10/minute")
def run_query(request: Request, query_request: QueryRequest):
    question = query_request.question.strip()
    if not question:
        raise HTTPException(
            status_code=422,
            detail="Enter a question before running a query."
        )

    try:
        result = process_question(question)
    except Exception as error:
        logger.exception("Question processing failed")
        raise HTTPException(
            status_code=502,
            detail="Query processing failed."
        ) from error

    dataframe = result["dataframe"]
    return {
        "question": question,
        "sql": result["sql"],
        "explanation": explain_sql(result["sql"]),
        "columns": [str(column) for column in dataframe.columns],
        "rows": json.loads(
            dataframe.to_json(
                orient="values",
                double_precision=15
            )
        ),
        "row_count": len(dataframe),
        "truncated": result["truncated"],
        "execution_time": result["execution_time"]
    }


@app.post("/api/export/excel", dependencies=[Depends(require_api_key)])
@limiter.limit("10/minute")
def export_excel(request: Request, export_request: ExcelExportRequest):
    if any(
        len(row) != len(export_request.columns)
        for row in export_request.rows
    ):
        raise HTTPException(
            status_code=422,
            detail="Every row must have the same number of values as columns."
        )

    total_cells = len(export_request.columns) * len(export_request.rows)

    if total_cells > 50000:
        raise HTTPException(
            status_code=413,
            detail="Excel export exceeds the maximum allowed data size."
        )

    MAX_CELL_LENGTH = 10000

    for row in export_request.rows:
        for value in row:
            if isinstance(value, str) and len(value) > MAX_CELL_LENGTH:
                raise HTTPException(
                    status_code=413,
                    detail="A cell exceeds the maximum allowed text length."
                )

    dataframe = pd.DataFrame(
        export_request.rows,
        columns=export_request.columns
    )

    workbook = BytesIO()

    with pd.ExcelWriter(workbook, engine="openpyxl") as writer:
        dataframe.to_excel(
            writer,
            index=False,
            sheet_name="Query Results"
        )

    workbook.seek(0)

    return StreamingResponse(
        workbook,
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": (
                'attachment; filename="query_results.xlsx"'
            )
        }
    )
    
frontend_dist = Path(__file__).parent / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=str(frontend_dist), html=True),
        name="frontend"
    )
