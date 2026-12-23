# RegLens

*Cited answers from Singapore financial guidelines, or an honest "not covered".*

RegLens is a retrieval-augmented generation (RAG) assistant that answers questions about public Singapore financial guidelines. Ask it what the guidelines require for a topic, and it replies with an answer and citations to the document and page. If the documents don't cover the question, it says so instead of guessing.

> Personal portfolio project. Not affiliated with MAS or any regulator, and not legal or compliance advice.

## Why I built this

Regulatory documents are long, dense, and full of tables. Compliance teams spend a lot of time searching them, and a chatbot that makes up an answer is worse than no chatbot at all.

I built RegLens to explore a practical question: **how do you know a RAG system actually works?** Instead of stopping at a demo, I wrote a golden test set by hand and measured every change, including the ones that made things worse.

## What it does

- Answers questions about a small corpus of public guideline PDFs
- Cites the source document and page for every claim
- Refuses to answer when the corpus doesn't contain the information
- Handles messy PDFs, tables, and vaguely worded questions
- Traces every request (latency, tokens, cost) for debugging and cost control

## How it works

1. **Ingest:** parse the PDFs, clean them, split them into structure-aware chunks with metadata
2. **Retrieve:** combine keyword (BM25) and vector search, merge the results, then rerank with a cross-encoder
3. **Generate:** an LLM answers only from the retrieved context and returns citations
4. **Evaluate:** a golden test set scores retrieval, answer quality, faithfulness, and refusal behaviour

## Results

| Version | Change | Recall@5 | MRR | Correctness | Refusal acc. |
|---|---|---|---|---|---|
| v0 | Naive baseline | 0.724 | 0.523 | | |
| v1 | + Document title in every chunk | 0.897 | 0.658 | | |
| v2 | + Cross-encoder reranker (20 → 5) | 0.897 | 0.745 | | |
| v3 | + Structure-aware chunking | | | | |
| v4 | + Hybrid search | | | | |
| v5 | + Strict grounding prompt | | | | |

Dev split (29 answerable questions); retrieval metrics from `--no-llm` runs.

Full results, failed experiments, and known failures are in [`docs/results.md`](docs/results.md).

## Tech stack

Python, FastAPI, Pydantic, ChromaDB, BM25, BGE embeddings and reranker, a hosted LLM API plus local Qwen via Ollama, Langfuse, Docker, GitHub Actions.

## Getting started

```bash
git clone https://github.com/<your-username>/reglens.git
cd reglens
cp .env.example .env     # add your API key
docker compose up --build
```

Then open the API docs at http://localhost:8000/docs.

Source PDFs are not included. See [`data/raw/SOURCES.md`](data/raw/SOURCES.md) for the list, URLs, and download script.

### Local setup

Requires [uv](https://docs.astral.sh/uv/). Run every command from the repo root, because data paths are relative.

```bash
uv sync                                   # install Python 3.12 and dependencies
cp .env.example .env                      # add your API key (PowerShell: Copy-Item .env.example .env)

uv run pytest -q                          # run unit tests (no network)

uv run python -m src.ingest.download      # download source PDFs to data/raw/pdfs/
uv run python -m src.ingest.build_index   # parse, chunk and embed PDFs into ./chroma_db

uv run python -m src.main                 # ask a sample question (needs the index and API key)

uv run uvicorn src.api.main:app --reload  # start the API at http://localhost:8000/docs
```

`download` prints the page count and SHA-256 of each PDF; compare them with the download log in
[`data/raw/SOURCES.md`](data/raw/SOURCES.md). `build_index` stops with an error if any PDF is
missing, and rebuilds the collection from scratch on every run. The first run downloads the
embedding model from Hugging Face.

## Learn more

- [Architecture and design decisions](docs/architecture.md)
- [Evaluation method and results](docs/results.md)
- [Post-mortem: what I'd change next](docs/post-mortem.md)
- [Coding conventions](AGENTS.md)

## Limitations

Answers depend on the indexed documents and may be outdated. Always verify against the original source.

## Licence

MIT for the code. Source documents remain the property of their publishers.
