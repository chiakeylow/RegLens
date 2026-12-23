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
| v2 | + Cross-encoder reranker (20 → 5) | 0.897 | 0.743 | 3 |

**Eval fix, 2026-12-23 (re-scored):** `load_golden` read `golden.jsonl` without
`encoding="utf-8"`, so on Windows the curly apostrophe in four dev questions (q17, q32, q37,
q45) was garbled into three characters before search. It now reads UTF-8 and v0-v2 were
re-run with their original settings. v0 and v1 are unchanged; v2 MRR moved from 0.745 to
0.743 (one question's rank shifted slightly). The same questions are missed. The numbers in
this file are the re-scored ones.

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

## v2: cross-encoder reranker

- **Date:** 2026-12-23
- **Change (one thing):** vector search fetches 20 candidates; `BAAI/bge-reranker-base`
  scores each (question, chunk) pair and keeps the top 5. Index unchanged (`reglens_v1`).
- **Why:** in v1 only 14 of 29 answerable questions had the gold page at rank 1, and two of
  the three misses (q17, q23) were already in the top 20.
- **Config:** `RERANK_ENABLED=true`, `RERANK_MODEL=BAAI/bge-reranker-base`,
  `RERANK_CANDIDATES=20`. Reproduce v1 with `RERANK_ENABLED=false`.
- **Command:** `uv run python -m src.eval.runner --version v2 --no-llm`
- **Result:** Recall@5 **0.897** (26/29, unchanged), MRR **0.743** (+0.085).
- **Cost:** retrieval median **8.1 s** per question on CPU (v1: 0.04 s). This is the main
  trade-off on this machine.
- **LLM stage:** not run yet.

### What changed

| ID | v1 | v2 | Note |
|---|---|---|---|
| q17 | miss | hit | Was rank 8 in vector search; the reranker lifted it into the top 5. |
| q23 | miss | hit | Was rank 11; reranker matched "fails or behaves unexpectedly" to the contingency-plan page. |
| q34 | miss | miss | Gold page not in the top 20 vector candidates, so the reranker never sees it. Needs better candidates (hybrid search or query rewriting). |
| q14 | hit | **miss** | Regression, but a parsing problem: the TRM cover page (gold p1) has only 142 characters of text and no date, so the date was never extracted. v1 found p1 only because of the title match. The reranker correctly judged the page does not answer the question. |
| q37 | hit | **miss** | Genuine reranker error: gold p20 is section 3.10 "Outsourcing outside Singapore", but the reranker preferred Annex 1 (p22) and other pages. |

Recall is flat because two fixes were cancelled by two new misses. The gain is in ranking:
the right page moves up for most questions. Also seen: two chunks of the same page can take
two of the five slots (`mas-outsourcing-banks` p22 twice in q34 and q37); de-duplicating by
page is a candidate future change.

**Decision:** keep the reranker for answer quality, but the 8 s cost matters on CPU. Options to
test separately: fewer candidates (10) or a smaller reranker model.
