# chat_memory

Turn exported WhatsApp chats into a local memory archive.

Drop your exported `.txt` chats into one folder, run one command, and the tool
will:

- import every chat into a clean SQLite database
- normalize timestamps and message metadata
- build a local Chroma embedding index
- generate an organized `memories.md` summary from the chat history

This project works only with chat exports you create yourself. It does not use
WhatsApp Web, browser automation, or unofficial live APIs.

## What gets created

Running the pipeline creates local outputs in `data/`:

- `messages.db` - normalized SQLite archive of imported messages
- `chroma/` - vector store built from the archived messages
- `memories.md` - LLM-generated memory notes organized by chat

The raw exports and generated outputs are gitignored.

## Setup

```bash
cd chat_memory
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
```

Set at least:

```bash
OPENROUTER_API_KEY=your_key_here
```

Optional model settings:

```bash
OPENROUTER_MODEL=google/gemini-2.0-flash-001
OPENROUTER_MEMORY_MODEL=google/gemini-2.0-flash-001
OPENROUTER_EMBED_MODEL=openai/text-embedding-3-small
```

## Simple pipeline

1. Put exported WhatsApp `.txt` files in `exports/`
2. Run:

```bash
python build_archive.py
```

That is the main public workflow.

## Optional commands

Import a single chat:

```bash
python import_chat.py /path/to/_chat.txt --name "Optional label"
```

Rebuild embeddings only:

```bash
python embed.py
```

Regenerate the organized memory file only:

```bash
python memories.py
```

Open the optional local Q&A UI:

```bash
streamlit run app.py
```

## Repo structure

```text
chat_memory/
├── exports/         # your raw .txt exports (gitignored)
├── data/            # generated archive outputs (gitignored)
├── build_archive.py # one-command pipeline
├── import_chat.py   # single-file importer
├── embed.py         # embedding rebuild step
├── memories.py      # organized markdown memory extraction
└── app.py           # optional Streamlit explorer
```

## Privacy

This repo is safe to publish only if you keep it code-only.

Do not commit:

- raw chat exports
- `.env`
- generated databases
- generated embeddings
- generated memory summaries
