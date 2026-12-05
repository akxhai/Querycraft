
import json
import re
import urllib.request
import urllib.error

from config import GEMINI_API_KEY, GEMINI_MODEL

from llm.prompt import build_sql_prompt, build_sql_correction_prompt
from sqlglot import Tokenizer, exp, parse
from sqlglot.errors import ParseError
from sqlglot.tokens import TokenType
from database.executor import check_database_connection




def check_gemini_connection():
    """Check Gemini API connectivity and model availability."""

    if not GEMINI_API_KEY:
        return {
            "status": "unavailable",
            "model": GEMINI_MODEL,
            "model_available": False
        }

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}"
    )

    request = urllib.request.Request(
        url,
        headers={"x-goog-api-key": GEMINI_API_KEY},
        method="GET"
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))

        return {
            "status": "connected",
            "model": result.get("name", GEMINI_MODEL),
            "model_available": True
        }

    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return {
            "status": "unavailable",
            "model": GEMINI_MODEL,
            "model_available": False
        }

class InvalidSQLResponseError(ValueError):

    def __init__(self, response, message):
        super().__init__(message)
        self.response = response


def normalize_sql_response(response):
    """Extract one read-only SELECT from a Gemini response."""
    response = response.strip()
    if not response:
        raise InvalidSQLResponseError(
            response,
            "Gemini returned an empty SQL response."
        )

    code_blocks = re.findall(
        r"```(?:sql)?[ \t]*(?:\r?\n)?(.*?)```",
        response,
        flags=re.IGNORECASE | re.DOTALL
    )

    if code_blocks:
        block_candidates = []
        for code_block in code_blocks:
            block_candidates.extend(
                _select_candidates(code_block)
            )

        if block_candidates:
            return _format_single_candidate(
                block_candidates,
                response
            )

    text = re.sub(
        r"```(?:sql)?[ \t]*(?:\r?\n)?",
        "\n",
        response,
        flags=re.IGNORECASE
    ).replace("```", "\n")
    candidates = _select_candidates(text)

    return _format_single_candidate(candidates, response)


def _select_candidates(text):
    tokens = Tokenizer().tokenize(text)
    starts = [
        token.start
        for token in tokens
        if token.token_type in (TokenType.SELECT, TokenType.WITH)
    ]
    endings = {len(text)}
    endings.update(
        match.start()
        for match in re.finditer(r"\r?\n", text)
    )
    endings.update(
        token.end + 1
        for token in tokens
        if token.token_type == TokenType.SEMICOLON
    )

    candidates = []
    for start in starts:
        for end in sorted(
            (ending for ending in endings if ending > start),
            reverse=True
        ):
            sql = text[start:end].strip()
            try:
                statements = [
                    statement
                    for statement in parse(sql, read="sqlite")
                    if statement is not None
                ]
            except ParseError:
                continue

            if len(statements) == 1 and isinstance(
                statements[0],
                exp.Select
            ):
                candidates.append((start, end, statements[0]))
                break

    return candidates


def _format_single_candidate(candidates, response):
    if not candidates:
        raise InvalidSQLResponseError(
            response,
            "Gemini response did not contain a SQLite SELECT query."
        )

    candidates.sort(key=lambda candidate: candidate[0])
    first_candidate = candidates[0]

    if any(start >= first_candidate[1] for start, _, _ in candidates[1:]):
        raise InvalidSQLResponseError(
            response,
            "Gemini response contained more than one SQL statement."
        )

    return first_candidate[2].sql(dialect="sqlite")



def generate_sql(question, invalid_sql=None, error_message=None):
    """
    Generate SQL using the Google Gemini API.
    """

    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    if invalid_sql is not None:
        prompt = build_sql_correction_prompt(
            question,
            invalid_sql,
            error_message or "The SQL is invalid."
        )
    else:
        prompt = build_sql_prompt(question)

    data = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "maxOutputTokens": 2048
        }
    }

    request_data = json.dumps(data).encode("utf-8")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/"
        f"models/{GEMINI_MODEL}:generateContent"
    )

    request = urllib.request.Request(
        url,
        data=request_data,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Gemini API request failed (HTTP {error.code}): "
            f"{error_body[:1000]}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to Gemini API: {error.reason}"
        ) from error

    except (json.JSONDecodeError, TimeoutError) as error:
        raise RuntimeError(
            "Gemini returned an invalid response or timed out."
        ) from error

    try:
        candidates = result["candidates"]
        parts = candidates[0]["content"]["parts"]

        sql_response = "\n".join(
            part["text"]
            for part in parts
            if isinstance(part.get("text"), str)
        )

    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError(
            f"Gemini returned no usable SQL response: {result}"
        ) from error

    if not sql_response.strip():
        raise RuntimeError("Gemini returned an empty response.")

    return normalize_sql_response(sql_response)

def fix_sql(question, invalid_sql, error_message):
    """
    Attempt to fix invalid SQL using Gemini.
    """
    return generate_sql(
        question,
        invalid_sql=invalid_sql,
        error_message=error_message
    )
if __name__ == "__main__":
    
    print("\nGemini Health:")
    print(check_gemini_connection())

    print("\nDatabase Health:")
    print(check_database_connection())
    
    question = "Find the top 5 customers by spending"

    print("Generating SQL using Gemini...")

    result = generate_sql(question)

    print("\nGenerated SQL:")
    print(result)
