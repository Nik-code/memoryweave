#!/usr/bin/env python3
"""
Import a WhatsApp `.txt` export into SQLite.

Usage (from this directory):
  python import_chat.py /path/to/_chat.txt
  python import_chat.py /path/to/_chat.txt --name "Family group"
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

from database import create_chat, init_db, insert_messages, message_count
from whatsapp_parse import WhatsAppTxtParser


def import_txt_file(txt_path: Path, chat_name: str = "") -> tuple[int, int, str]:
    """Parse one export file and insert it into SQLite."""
    path = txt_path.expanduser().resolve()
    if not path.is_file():
        raise SystemExit(f"File not found: {path}")

    init_db()
    label = chat_name.strip() or path.stem
    parser = WhatsAppTxtParser()
    msgs = parser.parse_file(path)
    if not msgs:
        raise SystemExit("No messages parsed; check export format (UTF-8).")

    rows = [
        (m["ts"], m["sender"], m["body"], m["msg_type"])
        for m in msgs
        if m["body"].strip()
    ]
    cid = create_chat(label, str(path))
    n = insert_messages(cid, rows)
    return cid, n, label


def import_txt_files(paths: Iterable[Path]) -> list[tuple[int, int, str]]:
    """Import a sequence of exported chat files."""
    imported: list[tuple[int, int, str]] = []
    for path in paths:
        imported.append(import_txt_file(path))
    return imported


def main() -> None:
    """CLI entry: parse file, insert chat + messages."""
    p = argparse.ArgumentParser(description="Import WhatsApp txt export to SQLite.")
    p.add_argument("txt_path", type=Path, help="Path to exported _chat.txt")
    p.add_argument(
        "--name",
        type=str,
        default="",
        help="Chat label (default: filename without extension)",
    )
    args = p.parse_args()
    cid, n, label = import_txt_file(args.txt_path, args.name)
    total = message_count()
    print(f"Imported chat #{cid} '{label}': {n} messages (DB total {total}).")


if __name__ == "__main__":
    main()
