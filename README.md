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

| Version | Change | Recall@5 | MRR | Correctness | Faithfulness | Citation acc. | Refusal acc. | p50 / p95 (s) | API $ / 100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | Naive baseline | 0.724 | 0.523 | 0.759 | 0.828 | 0.333 | 1.000 | 1.916 / 13.130 | 0.000 |
| v1 | + Document title in every chunk | 0.897 | 0.658 | 0.966 | 1.000 | 0.250 | 1.000 | 2.640 / 8.918 | 0.000 |
| v2 | + Cross-encoder reranker (20 candidates to 5) | 0.897 | 0.743 | 0.897 | 0.931 | 0.278 | 1.000 | 7.588 / 12.456 | 0.000 |
| v3 | + Numbered-paragraph chunks (up to 250 tokens) | 0.931 | 0.754 | 0.862 | 0.897 | 0.222 | 1.000 | 6.342 / 9.786 | 0.000 |
| v4 | + One chunk per page in the top 5 | 0.931 | 0.761 | 0.793 | 0.862 | 0.250 | 1.000 | 5.954 / 11.915 | 0.000 |
| v5 | + Hybrid search | | | | | | | | |
| v6 | + Strict grounding prompt | | | | | | | | |

Dev split (29 answerable, 7 unanswerable). Correctness and faithfulness use an LLM judge.
The answerer and judge were both `qwen3.5:4b` through Ollama, so judge scores may favor the
answer model's style or assumptions. Ollama API cost is $0; hardware and electricity costs
are not included. See [evaluation details](docs/results.md) and raw reports in `docs/results/`.

Run the current configured index and print the results table:

```bash
uv run python -m src.eval.runner
```

### How each version improved

**v0: naive baseline.** Each page is cut into 500-token chunks, embedded, and searched by
vector similarity. Finds the right page for 21 of 29 questions.

**v1: name the document in every chunk** (Recall@5 0.724 → 0.897)

Cleaning removes the header that repeats on every page, so a notice's name survived only on
its first page. Questions that name the notice matched page 1 instead of the page with the
answer. Every chunk now starts with its document's title.

```text
Q: How soon must a bank notify MAS after discovering a relevant incident under FSM-N05?

v0  page 3 chunk: "A Bank must ... notify the Authority ... no later than 1 hour ..."
    → never says "FSM-N05", so search returns page 1 (definitions)          ✗ miss

v1  page 3 chunk: "[mas-fsm-n05] Notice FSM-N05: Technology Risk Management (banks)
                   A Bank must ... notify the Authority ... no later than 1 hour ..."
    → matches both the notice name and the topic                            ✓ found
```

Fixed 5 questions (q03, q05, q07, q10, q12).

**v2: rerank the candidates** (MRR 0.658 → 0.743, Recall@5 unchanged)

Vector search compares two separately computed vectors, which finds pages on the right
*topic*. A cross-encoder reads the question and each chunk *together*, which judges whether
the chunk actually *answers* it. Search now fetches 20 candidates and the reranker keeps the
best 5.

```text
Q: How should an FI handle a high-risk AI use case if the AI service fails or behaves unexpectedly?

v1  answer page ("contingency plans ... fallback ... kill switch") is vector rank 11   ✗ miss
v2  reranker links "fails unexpectedly" to "contingency ... fallback"
    and moves that page into the top 5                                       ✓ found
```

Fixed 2 questions but caused 2 new misses, so recall stayed flat; the gain is that right
pages rank higher. Cost: about 8 s extra per question on CPU.

**v3: split at numbered paragraphs** (Recall@5 0.897 → 0.931)

A whole page often covers several sections, so its embedding is a blur of all of them.
Chunks now follow the documents' own numbering (`3.10`, `6.1`, ...), up to 250 tokens.

```text
Q: If an outsourcing provider is based abroad, what should the bank worry about ...?

v2  one chunk = the whole page: several outsourcing topics mixed together   ✗ miss
v3  one chunk = "3.10 Outsourcing outside Singapore ... foreign jurisdiction ..."
    → a focused chunk that matches the question                             ✓ found
```

Fixed 1 question (q37). Shorter chunks also cut reranking time from 8.1 s to 6.2 s.

**v4: one chunk per page** (MRR 0.754 → 0.761, Recall@5 unchanged)

Smaller chunks meant one page could fill several of the 5 slots (20 of 29 questions had a
duplicate). Now only the best chunk of each page is kept, so the top 5 always holds 5
different pages.

```text
Q: Can a bank just let a vendor pass customer data to another company ...?

v3  top 5: outsourcing-banks p22, faq p4, notice-658 p13, notice-658 p10, notice-658 p13
                                          └────────── same page twice ──────────┘
v4  top 5: outsourcing-banks p22, faq p4, notice-658 p13, notice-658 p10, notice-658 p12
                                                                          └ new page ┘
```

A small, expected gain: removing duplicates can only move the right page up or leave it in
place. No question changed from miss to hit, which shows wasted slots were not what caused
the remaining misses.

**Still open:** a cover-page date the PDF parser never extracted (q14), and a casually
worded question whose answer shares a chunk with another section (q34; the reranker ranks
its page 8th).

### Pros and cons of each version

| Version | Pros | Cons |
|---|---|---|
| v0: naive baseline | Simple; fast (0.04 s per search); no extra models | Chunks lose which document they came from; whole-page chunks blur several topics; misses 8 of 29 |
| v1: title in every chunk | Biggest gain for the least work (+5 questions); no extra time; the LLM also sees which document each passage is from, which should help citations | Adds about 20 tokens per chunk; every chunk of a document looks more alike, which could blur ranking within that document (not seen in the results) |
| v2: reranker | Right pages rank higher (MRR +0.085); handles different wording better (q23) | About 8 s extra per search on CPU; a 1.1 GB model to download; can make mistakes (q37 lost); can only re-order the 20 candidates, never find a page outside them |
| v3: paragraph chunks | Focused chunks match specific questions (q37); better vector ranking on its own; reranking faster (6.2 s) | Needs an index rebuild; about twice as many chunks; small sections merged up to 250 tokens can still mix topics (q34); the same page can fill several top-5 slots |
| v4: one chunk per page | Always 5 different pages; free; cannot lower Recall@5 or MRR | Small gain (MRR +0.007); when a page has two relevant chunks, the LLM sees only the better one |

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
