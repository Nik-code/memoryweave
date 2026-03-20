#!/usr/bin/env python3
"""
Streamlit UI: retrieve relevant messages from Chroma, answer with OpenRouter LLM.

Run from this directory:
  streamlit run app.py
"""

from __future__ import annotations
from typing import List, Tuple

import streamlit as st
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from config import (
    CHROMA_DIR,
    OPENROUTER_API_BASE,
    chat_model_name,
    embed_model_name,
    openrouter_headers,
    require_openrouter_key,
)
from database import chat_summaries, init_db, message_count

RETRIEVER_K = 12


def load_retriever():
    """Return Chroma retriever or None if store missing."""
    if not CHROMA_DIR.is_dir() or not any(CHROMA_DIR.iterdir()):
        return None
    key = require_openrouter_key()
    _emb_kw = dict(
        model=embed_model_name(),
        openai_api_key=key,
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
    return store.as_retriever(search_kwargs={"k": RETRIEVER_K})


def build_llm() -> ChatOpenAI:
    """Chat model via OpenRouter."""
    key = require_openrouter_key()
    model = chat_model_name()
    _chat_kw = dict(
        model=model,
        openai_api_key=key,
        openai_api_base=OPENROUTER_API_BASE,
        temperature=0.2,
    )
    _hdr = openrouter_headers()
    if _hdr:
        _chat_kw["default_headers"] = _hdr
    return ChatOpenAI(**_chat_kw)


def run_rag(
    question: str,
    retriever,
    llm: ChatOpenAI,
    history: List[Tuple[str, str]],
) -> str:
    """
    Retrieve context, then answer. History is (user, assistant) pairs.

    Args:
        question: Latest user message.
        retriever: LangChain retriever.
        llm: Chat LLM.
        history: Prior turns for short multi-turn context.

    Returns:
        Assistant reply text.
    """
    docs = retriever.get_relevant_documents(question)
    context = "\n\n".join(d.page_content for d in docs)
    hist_lines = []
    for u, a in history[-6:]:
        hist_lines.append(f"User: {u}\nAssistant: {a}")
    hist_block = "\n".join(hist_lines) if hist_lines else "(none)"

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You answer questions about archived chat messages. "
                "Use only the provided context when stating facts. "
                "If the context is insufficient, say you are not sure.",
            ),
            (
                "human",
                "Prior conversation summary:\n{history}\n\n"
                "Message excerpts:\n{context}\n\n"
                "Question: {question}",
            ),
        ]
    )
    chain = prompt | llm
    msg = chain.invoke(
        {
            "history": hist_block,
            "context": context,
            "question": question,
        }
    )
    return msg.content if hasattr(msg, "content") else str(msg)


def main() -> None:
    """Streamlit entry."""
    load_dotenv()
    st.set_page_config(page_title="Chat archive Q&A", layout="wide")
    st.title("Chat archive Q&A")

    init_db()
    n_msg = message_count()
    st.caption(f"SQLite messages loaded: **{n_msg}**")

    with st.sidebar:
        st.subheader("Chats")
        for row in chat_summaries():
            st.write(f"· {row['name']} — {row['n']} msgs")
        st.divider()
        st.markdown(
            "1. Put exported `.txt` chats in `exports/`\n"
            "2. Run `python build_archive.py`\n"
            "3. Refresh this page"
        )

    retriever = load_retriever()
    if retriever is None:
        st.warning(
            "No vector index yet. Run `python embed.py` after importing chats."
        )
        return

    if "turns" not in st.session_state:
        st.session_state.turns = []

    llm = build_llm()

    for user_t, bot_t in st.session_state.turns:
        with st.chat_message("user"):
            st.markdown(user_t)
        with st.chat_message("assistant"):
            st.markdown(bot_t)

    q = st.chat_input("Ask about your archived chats…")
    if not q:
        return

    with st.chat_message("user"):
        st.markdown(q)

    hist = [(u, b) for u, b in st.session_state.turns]
    with st.spinner("Searching and answering…"):
        try:
            answer = run_rag(q, retriever, llm, hist)
        except Exception as exc:
            answer = f"Error: {exc}"

    with st.chat_message("assistant"):
        st.markdown(answer)

    st.session_state.turns.append((q, answer))


if __name__ == "__main__":
    main()
