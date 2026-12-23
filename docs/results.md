# Results

Every experiment changes one thing and is scored on the **dev** split of
`data/eval/golden.jsonl` (36 questions: 29 answerable, 7 unanswerable). The 10-question
**test** split is held out for milestone checks only.

With 29 answerable questions, one question is worth about 3.4 points of Recall@5. Treat a
difference of one or two questions as noise.

Raw reports: `docs/results/<version>-<split>.json`.

## Summary (dev split, retrieval only)

| Version | Change | Recall@5 | MRR | Misses |
|---|---|---|---|---|
| v0 | Naive baseline | 0.724 | 0.523 | 8 |
| v1 | + Document title in every chunk | 0.897 | 0.658 | 3 |

## v0: naive baseline

- **Date:** 2026-12-23
- **Config:** pypdf page text, header/footer removal, fixed 500-token chunks (50 overlap)
  within each page, `BAAI/bge-small-en-v1.5` embeddings (no query instruction), ChromaDB
  cosine, vector search only, k=5. Collection `reglens_v0`.
- **Command:** `uv run python -m src.eval.runner --version v0 --no-llm`
- **Result:** Recall@5 0.724 (21/29), MRR 0.523.
- **LLM stage:** not run yet.

### Misses

All 8 gold labels were checked against the indexed text: the answer is on the gold page in
every case, so these are retrieval failures, not labelling errors.

| ID | Cause | Detail |
|---|---|---|
| q03, q05, q10, q12 | Document name only on page 1 | Questions name "FSM-N05"/"FSM-N06", but header removal strips the notice number from later pages. Search returns page 1 (definitions); the answers are on pages 3-4. Each page is one mixed-topic chunk. |
| q34, q23 | Question wording differs from document | "vendor pass customer data to another company" vs "subcontracting ... disclosure of customer information"; "fails or behaves unexpectedly" vs "contingency plans ... fallback ... kill switch". |
| q07 | A related document wins | Notice 658 FAQ pages about the outsourcing register take 4 of 5 slots; the answer is in Notice 658 p5. |
| q17 | Multi-document answer | Needs 3 gold pages across 2 documents; retrieved neighbouring pages only. |

## v1: document title in every chunk

- **Date:** 2026-12-23
- **Change (one thing):** every chunk starts with `[doc_id] title` from `sources.yaml`, in
  both the embedded and stored text. The header counts toward the 500-token budget, so chunk
  size is unchanged. Everything else as v0.
- **Why:** 4 of 8 v0 misses asked about a notice by name, but the name survived only on
  page 1 after header removal.
- **Config:** `CHUNK_TITLE_PREFIX=true`, `CHROMA_COLLECTION=reglens_v1` (213 chunks).
  Reproduce v0 with `CHUNK_TITLE_PREFIX=false CHROMA_COLLECTION=reglens_v0`.
- **Command:** `uv run python -m src.eval.runner --version v1 --no-llm`
- **Result:** Recall@5 **0.897** (26/29, +5 questions), MRR **0.658** (+0.135). No new misses.
- **LLM stage:** not run yet.

### What changed

| ID | v0 | v1 | Note |
|---|---|---|---|
| q03, q05, q10, q12 | miss | hit | As predicted: the notice name now matches pages 3-4. |
| q07 | miss | hit | Not predicted: the "Notice 658" title now outranks the FAQ pages. |
| q17 | miss | miss | Multi-document answer; still retrieves neighbouring pages. |
| q23 | miss | miss | Wording mismatch ("fails or behaves unexpectedly" vs "contingency ... fallback"). |
| q34 | miss | miss | Wording mismatch ("vendor pass customer data" vs "subcontracting ... disclosure of customer information"). |

The predicted risk (chunks of one document becoming too similar, hurting ranking) did not
show: MRR rose. The remaining misses are wording and multi-document problems, which point at
hybrid search or query rewriting rather than more chunk metadata.
