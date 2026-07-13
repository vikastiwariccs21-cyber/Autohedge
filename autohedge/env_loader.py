"""
Load .env from project root so API keys work when running from any directory.
"""

import os
from pathlib import Path

from dotenv import load_dotenv


def find_project_env() -> Path | None:
    """Find .env by walking up from cwd (so CLI/scripts work from any subdir)."""
    cwd = Path(os.getcwd()).resolve()
    for parent in [cwd, *cwd.parents]:
        env_file = parent / ".env"
        if env_file.is_file():
            return env_file
    return None


def load_env() -> None:
    """Load .env from project root; fall back to cwd. Does not override existing env."""
    env_path = find_project_env()
    if env_path:
        load_dotenv(env_path, override=False)
    else:
        load_dotenv()


def get_openai_api_key() -> str | None:
    """Return the configured OpenAI-compatible key used for Gemini."""
    key = os.getenv("OPENAI_API_KEY")
    if key and key.strip():
        return key.strip()

    legacy_key = os.getenv("DEFAULT_GEMINI_API_KEY")
    if legacy_key and legacy_key.strip():
        return legacy_key.strip()

    return None


def get_openai_api_base() -> str:
    """Return the OpenAI-compatible Gemini endpoint."""
    return os.getenv(
        "OPENAI_API_BASE",
        os.getenv(
            "GEMINI_OPENAI_BASE_URL",
            "https://generativelanguage.googleapis.com/v1beta/openai/",
        ),
    )


def get_gemini_model_name() -> str:
    """Return the configured Gemini model name."""
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def require_openai_key() -> bool:
    """Return True if an OpenAI-compatible key is configured."""
    return bool(get_openai_api_key())
