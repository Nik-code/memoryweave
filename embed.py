#!/usr/bin/env python3
"""
Embed all SQLite messages into Chroma via OpenRouter embeddings.

Usage:
  python embed.py
"""

from __future__ import annotations

import math
import shutil
from typing import List

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from tqdm import tqdm

from config import (
    CHROMA_DIR,
    EMBED_BATCH,
    OPENROUTER_API_BASE,
    embed_model_name,
    openrouter_headers,
    require_openrouter_key,
)
from database import init_db, iter_message_documents, message_count


def docs_from_db() -> List[Document]:
    """Build LangChain documents from SQLite rows."""
    docs: List[Document] = []
    for row in iter_message_documents():
        rid = int(row["id"])
        chat_id = int(row["chat_id"])
        ts = str(row["ts"])
        sender = str(row["sender"])
        body = str(row["body"])
        mtype = str(row["msg_type"])
        text = f"[{ts[:19]}] {sender}: {body}"
        docs.append(
            Document(
                page_content=text,
                metadata={
                    "message_id": rid,
                    "chat_id": chat_id,
                    "ts": ts,
                    "sender": sender,
                    "msg_type": mtype,
                },
            )
        )
    return docs


def rebuild_embeddings() -> int:
    """Rebuild Chroma index from SQLite and return embedded document count."""
    init_db()
    if message_count() == 0:
        raise SystemExit("No messages in DB. Run import_chat.py first.")

    api_key = require_openrouter_key()
    docs = docs_from_db()
    if CHROMA_DIR.exists():
        shutil.rmtree(CHROMA_DIR)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    _emb_kw = dict(
        model=embed_model_name(),
        openai_api_key=api_key,
        openai_api_base=OPENROUTER_API_BASE,
    )
    _hdr = openrouter_headers()
    if _hdr:
        _emb_kw["default_headers"] = _hdr
    emb = OpenAIEmbeddings(**_emb_kw)
    store = Chroma(
        collection_name="messages",
        embedding_function=emb,
        persist_directory=str(CHROMA_DIR),
    )
    for i in tqdm(range(0, len(docs), EMBED_BATCH), unit="batch"):
        store.add_documents(docs[i : i + EMBED_BATCH])
    return len(docs)


def main() -> None:
    """Rebuild Chroma index from SQLite."""
    load_dotenv()
    n = message_count()
    if n == 0:
        init_db()
        n = message_count()
    if n == 0:
        raise SystemExit("No messages in DB. Run import_chat.py first.")

    docs = docs_from_db()
    est_tokens = sum(len(d.page_content.split()) for d in docs) * 1.3
    print(
        f"Messages: {len(docs):,}  ~tokens {math.ceil(est_tokens):,} "
        "(billed on OpenRouter)"
    )

    embedded = rebuild_embeddings()
    print(f"Done. Vectors at {CHROMA_DIR}")
    print(f"Embedded {embedded:,} messages.")


if __name__ == "__main__":
    main()
