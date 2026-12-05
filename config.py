import ipaddress
import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434"
).rstrip("/")
OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY") or None

DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", "database/chinook.db")
)
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = PROJECT_ROOT / DATABASE_PATH
DATABASE_PATH = DATABASE_PATH.resolve()

API_HOST = os.getenv(
    "API_HOST",
    "0.0.0.0" if os.getenv("RENDER") else "127.0.0.1"
)

API_PORT = int(
    os.getenv("PORT", os.getenv("API_PORT", "8000"))
)

API_KEY = os.getenv("API_KEY") or None

CORS_ALLOWED_ORIGINS = tuple(
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173"
    ).split(",")
    if origin.strip()
)


def is_loopback_host(host):
    if host.casefold() == "localhost":
        return True

    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def validate_security_settings(api_host, api_key, ollama_url, ollama_api_key):
    if api_key and len(api_key) < 32:
        raise ValueError("API_KEY must contain at least 32 characters.")

    if not api_key and not is_loopback_host(api_host):
        raise ValueError(
            "API_KEY is required when API_HOST is not a loopback address."
        )

    if ollama_api_key:
        ollama = urlsplit(ollama_url)
        if (
            ollama.scheme != "https"
            and not is_loopback_host(ollama.hostname or "")
        ):
            raise ValueError(
                "OLLAMA_API_KEY requires HTTPS for remote Ollama URLs."
            )


validate_security_settings(
    API_HOST,
    API_KEY,
    OLLAMA_URL,
    OLLAMA_API_KEY
)
