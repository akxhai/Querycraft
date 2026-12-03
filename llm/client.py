
import json
import re
import urllib.request
import urllib.error

from config import OLLAMA_API_KEY, OLLAMA_MODEL as MODEL, OLLAMA_URL
from llm.prompt import build_sql_prompt, build_sql_correction_prompt
from sqlglot import Tokenizer, exp, parse
from sqlglot.errors import ParseError
from sqlglot.tokens import TokenType
from database.executor import check_database_connection


def _ollama_headers(content_type=None):
    headers = {}
    if content_type:
        headers["Content-Type"] = content_type
    if OLLAMA_API_KEY:
        headers["Authorization"] = f"Bearer {OLLAMA_API_KEY}"
    return headers


def check_ollama_connection():
    """Check Ollama connectivity and model availability."""

    request = urllib.request.Request(
        f"{OLLAMA_URL}/api/tags",
        headers=_ollama_headers(),
        method="GET"
    )

    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            result = json.loads(response.read().decode("utf-8"))

        models = result.get("models", [])

        model_available = any(
            model.get("name", "").split(":")[0] == MODEL.split(":")[0]
            and model.get("name", "").split(":")[-1] == MODEL.split(":")[-1]
            for model in models
        )

        return {
            "status": "connected",
            "model": MODEL,
            "model_available": model_available
        }

    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return {
            "status": "unavailable",
            "model": MODEL,
            "model_available": False
        }

class InvalidSQLResponseError(ValueError):

    def __init__(self, response, message):
        super().__init__(message)
        self.response = response


def normalize_sql_response(response):
    """Extract one read-only SELECT from an Ollama response."""
    response = response.strip()
    if not response:
        raise InvalidSQLResponseError(
            response,
            "Ollama returned an empty SQL response."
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
            "Ollama response did not contain a SQLite SELECT query."
        )

    candidates.sort(key=lambda candidate: candidate[0])
    first_candidate = candidates[0]

    if any(start >= first_candidate[1] for start, _, _ in candidates[1:]):
        raise InvalidSQLResponseError(
            response,
            "Ollama response contained more than one SQL statement."
        )

    return first_candidate[2].sql(dialect="sqlite")


def generate_sql(question, invalid_sql=None, error_message=None):
    """
    Generate SQL using a locally running Ollama model.
    """

    # Build schema-aware prompt
    if invalid_sql is not None:
        prompt = build_sql_correction_prompt(
            question,
            invalid_sql,
            error_message or "The SQL is invalid."
        )
    else:
        prompt = build_sql_prompt(question)

    # Prepare request data
    data = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,
            "seed": 0
        }
    }

    # Convert Python dictionary to JSON
    request_data = json.dumps(data).encode("utf-8")

    # Create HTTP request
    request = urllib.request.Request(
        f"{OLLAMA_URL}/api/generate",
        data=request_data,
        headers=_ollama_headers("application/json"),
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

        sql_response = result["response"]

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Could not connect to Ollama. "
            "Make sure Ollama is running."
        ) from error
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise RuntimeError("Ollama returned an invalid response.") from error

    if not isinstance(sql_response, str):
        raise RuntimeError("Ollama returned an invalid response.")

    return normalize_sql_response(sql_response)
def fix_sql(question, invalid_sql, error_message):
    """
    Attempt to fix invalid SQL using the Ollama model.
    """
    return generate_sql(
        question,
        invalid_sql=invalid_sql,
        error_message=error_message
    )
if __name__ == "__main__":
    print("\nOllama Health:")
    print(check_ollama_connection())
    print("\nDatabase Health:")
    print(check_database_connection())
    
    question = "Find the top 5 customers by spending"

    print("Generating SQL using Ollama...")

    result = generate_sql(question)

    print("\nGenerated SQL:")
    print(result)
