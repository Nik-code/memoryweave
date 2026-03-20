# MemoryWeave

Turn exported chats into searchable memories, structured notes, and local embeddings.

MemoryWeave takes chat exports you already own and turns them into a local memory workspace. Drop `.txt` exports into one folder, run one command, and it builds a clean SQLite message archive, a Chroma embedding index, and an organized `memories.md` file.

It works only with exported chat files. There is no WhatsApp Web automation, no live scraping, and no unofficial messaging API dependency.

## What It Does

- Imports exported chats into a normalized SQLite database
- Cleans timestamps and message metadata
- Builds local embeddings for retrieval and semantic search
- Extracts organized memory notes into markdown
- Includes an optional local Streamlit Q&A viewer

## Output

Running the pipeline creates these local artifacts inside `data/`:

- `messages.db` - normalized message archive
- `chroma/` - local vector index
- `memories.md` - structured memory summary generated from the chats

Raw exports and generated outputs are gitignored by default.

## Quick Start

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
```

Add your key:

```bash
OPENROUTER_API_KEY=your_key_here
```

Then:

1. Put exported WhatsApp `.txt` files in `exports/`
2. Run `python build_archive.py`

That is the main workflow.

## Model Configuration

You can override the default models in `.env`:

```bash
OPENROUTER_MODEL=google/gemini-2.0-flash-001
OPENROUTER_MEMORY_MODEL=google/gemini-2.0-flash-001
OPENROUTER_EMBED_MODEL=openai/text-embedding-3-small
```

## Optional Commands

Import one chat manually:

```bash
python import_chat.py /path/to/_chat.txt --name "Optional label"
```

Rebuild embeddings only:

```bash
python embed.py
```

Regenerate the memory notes only:

```bash
python memories.py
```

Open the local Q&A app:

```bash
streamlit run app.py
```

## Repo Layout

```text
memoryweave/
├── exports/         # raw .txt exports, gitignored
├── data/            # generated outputs, gitignored
├── build_archive.py # one-command workflow
├── import_chat.py   # single-export importer
├── embed.py         # embedding rebuild step
├── memories.py      # markdown memory extraction
└── app.py           # optional Streamlit viewer
```

## Privacy

This repository is intended to stay code-only.

Do not commit:

- raw chat exports
- `.env`
- generated databases
- generated embeddings
- generated memory summaries
