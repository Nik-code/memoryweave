#!/usr/bin/env python3
"""Generate an organized markdown memory file from imported chats."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from config import (
    MEMORIES_PATH,
    MEMORY_CHUNK_CHARS,
    MEMORY_CHUNK_MESSAGES,
    MEMORY_MIN_MESSAGES,
    OPENROUTER_API_BASE,
    memory_model_name,
    openrouter_headers,
    require_openrouter_key,
)
from database import init_db, iter_chat_messages, list_chats, message_count


def build_memory_llm() -> ChatOpenAI:
    """Return the OpenRouter-backed chat model used for memory extraction."""
    key = require_openrouter_key()
    chat_kw = dict(
        model=memory_model_name(),
        openai_api_key=key,
        openai_api_base=OPENROUTER_API_BASE,
        temperature=0.1,
    )
    headers = openrouter_headers()
    if headers:
        chat_kw["default_headers"] = headers
    return ChatOpenAI(**chat_kw)


def _message_line(row) -> str:
    ts = str(row["ts"]).replace("T", " ")[:19]
    return f"[{ts}] {row['sender']}: {row['body']}"


def _chunk_messages(messages: list[str]) -> list[str]:
    """Split one chat into model-friendly text chunks."""
    chunks: list[str] = []
    current: list[str] = []
    current_chars = 0

    for line in messages:
        projected_chars = current_chars + len(line) + 1
        if current and (
            len(current) >= MEMORY_CHUNK_MESSAGES
            or projected_chars > MEMORY_CHUNK_CHARS
        ):
            chunks.append("\n".join(current))
            current = []
            current_chars = 0
        current.append(line)
        current_chars += len(line) + 1

    if current:
        chunks.append("\n".join(current))
    return chunks


def _extract_chunk_memories(llm: ChatOpenAI, chat_name: str, chunk_text: str) -> str:
    """Extract candidate memories from one chunk of chat history."""
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You extract durable memories from private chat logs. "
                "Keep only facts grounded in the messages. "
                "Ignore routine filler, greetings, and logistics unless they reveal "
                "something persistent or important. "
                "Write concise markdown bullets.",
            ),
            (
                "human",
                "Chat name: {chat_name}\n\n"
                "Messages:\n{chunk_text}\n\n"
                "Extract memory candidates under these headings:\n"
                "## People\n"
                "## Preferences\n"
                "## Important events\n"
                "## Projects and plans\n"
                "## Places\n"
                "## Memorable quotes or phrases\n\n"
                "If a heading has nothing useful, write `- None noted.`",
            ),
        ]
    )
    chain = prompt | llm
    result = chain.invoke({"chat_name": chat_name, "chunk_text": chunk_text})
    return result.content.strip() if hasattr(result, "content") else str(result).strip()


def _reduce_chat_memories(
    llm: ChatOpenAI,
    chat_name: str,
    source_name: str,
    chunk_notes: list[str],
) -> str:
    """Combine chunk-level notes into one organized section per chat."""
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are building a clean markdown memory document from extracted "
                "chat notes. Deduplicate aggressively. Keep only grounded facts and "
                "clearly label uncertainty when needed.",
            ),
            (
                "human",
                "Chat name: {chat_name}\n"
                "Source file: {source_name}\n\n"
                "Chunk memory notes:\n{chunk_notes}\n\n"
                "Produce one markdown section with this exact structure:\n"
                "## Summary\n"
                "## People\n"
                "## Preferences\n"
                "## Important events\n"
                "## Projects and plans\n"
                "## Places\n"
                "## Memorable quotes or phrases\n\n"
                "Use bullets. If nothing durable exists for a section, write "
                "`- None noted.`",
            ),
        ]
    )
    chain = prompt | llm
    result = chain.invoke(
        {
            "chat_name": chat_name,
            "source_name": source_name,
            "chunk_notes": "\n\n".join(chunk_notes),
        }
    )
    return result.content.strip() if hasattr(result, "content") else str(result).strip()


def build_memories_markdown(output_path: Path = MEMORIES_PATH) -> Path:
    """Create the organized markdown memory export from all chats in SQLite."""
    load_dotenv()
    init_db()
    if message_count() == 0:
        raise SystemExit(
            "No messages in DB. Run build_archive.py or import_chat.py first."
        )

    llm = build_memory_llm()
    sections: list[str] = [
        "# Chat Memories",
        "",
        "Auto-generated from local WhatsApp text exports.",
        f"Generated at: {datetime.now(timezone.utc).isoformat()}",
    ]

    for chat in list_chats():
        message_lines = [
            _message_line(row) for row in iter_chat_messages(int(chat["id"]))
        ]
        if len(message_lines) < MEMORY_MIN_MESSAGES:
            continue
        chunks = _chunk_messages(message_lines)
        chunk_notes = [
            _extract_chunk_memories(llm, str(chat["name"]), chunk_text)
            for chunk_text in chunks
        ]
        final_section = _reduce_chat_memories(
            llm=llm,
            chat_name=str(chat["name"]),
            source_name=Path(str(chat["source_file"] or "")).name or "unknown",
            chunk_notes=chunk_notes,
        )
        sections.extend(["", f"# {chat['name']}", "", final_section])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(sections).strip() + "\n", encoding="utf-8")
    return output_path


def main() -> None:
    """CLI entry for markdown memory generation."""
    path = build_memories_markdown()
    print(f"Wrote memories markdown to {path}")


if __name__ == "__main__":
    main()
