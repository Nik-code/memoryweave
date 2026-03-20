"""Paths and environment for chat_memory."""

from __future__ import annotations

import os
from pathlib import Path

ROOT: Path = Path(__file__).resolve().parent
EXPORTS_DIR: Path = ROOT / "exports"
DATA_DIR: Path = ROOT / "data"
DB_PATH: Path = DATA_DIR / "messages.db"
CHROMA_DIR: Path = DATA_DIR / "chroma"
MEMORIES_PATH: Path = DATA_DIR / "memories.md"

OPENROUTER_API_BASE: str = "https://openrouter.ai/api/v1"
EMBED_BATCH: int = 64
MEMORY_CHUNK_MESSAGES: int = 120
MEMORY_CHUNK_CHARS: int = 12000
MEMORY_MIN_MESSAGES: int = 8


def embed_model_name() -> str:
    """Embedding model id on OpenRouter (env OPENROUTER_EMBED_MODEL or default)."""
    return os.getenv(
        "OPENROUTER_EMBED_MODEL", "openai/text-embedding-3-small"
    ).strip()


def chat_model_name() -> str:
    """Chat model id for local Q&A over the archive."""
    return os.getenv("OPENROUTER_MODEL", "google/gemini-2.0-flash-001").strip()


def memory_model_name() -> str:
    """Chat model id for memory extraction and organization."""
    return os.getenv(
        "OPENROUTER_MEMORY_MODEL",
        os.getenv("OPENROUTER_MODEL", "google/gemini-2.0-flash-001"),
    ).strip()


def openrouter_headers() -> dict:
    """
    Optional OpenRouter attribution headers.

    Returns:
        Dict suitable for LangChain OpenAI clients (chat and embeddings).
    """
    headers: dict = {}
    referer = os.getenv("OPENROUTER_HTTP_REFERER", "").strip()
    title = os.getenv("OPENROUTER_APP_TITLE", "chat_memory").strip()
    if referer:
        headers["HTTP-Referer"] = referer
    if title:
        headers["X-Title"] = title
    return headers


def require_openrouter_key() -> str:
    """
    Return OPENROUTER_API_KEY or raise.

    Returns:
        API key string.

    Raises:
        RuntimeError: If the key is missing or blank.
    """
    from dotenv import load_dotenv

    load_dotenv()
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set (use .env or the shell)."
        )
    return key
