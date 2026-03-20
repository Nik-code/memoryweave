#!/usr/bin/env python3
"""One-command pipeline for chat imports, embeddings, and memory extraction."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from dotenv import load_dotenv

from config import CHROMA_DIR, DB_PATH, EXPORTS_DIR, MEMORIES_PATH
from database import message_count, reset_db
from embed import docs_from_db, rebuild_embeddings
from import_chat import import_txt_files
from memories import build_memories_markdown


def _find_exports(exports_dir: Path) -> list[Path]:
    return sorted(p for p in exports_dir.rglob("*.txt") if p.is_file())


def main() -> None:
    """Run the full archive pipeline on every txt export in one folder."""
    parser = argparse.ArgumentParser(
        description=(
            "Import all WhatsApp .txt exports from one folder, rebuild embeddings, "
            "and generate an organized memories markdown file."
        )
    )
    parser.add_argument(
        "--exports-dir",
        type=Path,
        default=EXPORTS_DIR,
        help="Folder containing exported WhatsApp .txt files.",
    )
    parser.add_argument(
        "--skip-embeddings",
        action="store_true",
        help="Import into SQLite only; do not rebuild Chroma.",
    )
    parser.add_argument(
        "--skip-memories",
        action="store_true",
        help="Import into SQLite only; do not generate memories.md.",
    )
    args = parser.parse_args()

    load_dotenv()
    exports_dir = args.exports_dir.expanduser().resolve()
    if not exports_dir.is_dir():
        raise SystemExit(f"Exports folder not found: {exports_dir}")

    exports = _find_exports(exports_dir)
    if not exports:
        raise SystemExit(f"No .txt exports found in {exports_dir}")

    reset_db()
    imported = import_txt_files(exports)
    total_messages = message_count()
    print(f"Imported {len(imported)} chats into {DB_PATH}")
    print(f"Total messages: {total_messages:,}")

    if not args.skip_embeddings:
        docs = docs_from_db()
        est_tokens = sum(len(doc.page_content.split()) for doc in docs) * 1.3
        print(
            f"Embedding {len(docs):,} messages  ~tokens {math.ceil(est_tokens):,}"
        )
        embedded = rebuild_embeddings()
        print(f"Embeddings written to {CHROMA_DIR} ({embedded:,} messages)")

    if not args.skip_memories:
        path = build_memories_markdown(MEMORIES_PATH)
        print(f"Memories written to {path}")


if __name__ == "__main__":
    main()
