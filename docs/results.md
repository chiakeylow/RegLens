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
| v3 | + Numbered-paragraph chunking (≤250 tokens) | 0.931 | 0.754 | 2 |
| v4 | + One chunk per page in the top 5 | 0.931 | 0.761 | 2 |

**Eval fix, 2026-12-23 (re-scored):** `load_golden` read `golden.jsonl` without
`encoding="utf-8"`, so on Windows the curly apostrophe in four dev questions (q17, q32, q37,
q45) was garbled into three characters before search. It now reads UTF-8 and v0-v2 were
re-run with their original settings. v0 and v1 are unchanged; v2 MRR moved from 0.745 to
0.743 (one question's rank shifted slightly). The same questions are missed. The numbers in
this file are the re-scored ones.

## Answer quality and operational results (dev)

| Version | Correctness | Faithfulness | Citation accuracy | Refusal accuracy | p50 / p95 latency (s) | Tokens (answer + judge) | API cost / 100 queries |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0 | 0.759 | 0.828 | 0.333 | 1.000 | 1.916 / 13.130 | 150,901 | $0.000 |
| v1 | 0.966 | 1.000 | 0.250 | 1.000 | 2.640 / 8.918 | 148,823 | $0.000 |
| v2 | 0.897 | 0.931 | 0.278 | 1.000 | 7.588 / 12.456 | 156,310 | $0.000 |
| v3 | 0.862 | 0.897 | 0.222 | 1.000 | 6.342 / 9.786 | 91,732 | $0.000 |
| v4 | 0.793 | 0.862 | 0.250 | 1.000 | 5.954 / 11.915 | 95,252 | $0.000 |

- Correctness and faithfulness use the LLM judge against the golden answer and retrieved
  context. Both answerer and judge were `qwen3.5:4b` through Ollama, so judge scores may be
  biased toward the answer model's style and assumptions.
- Citation accuracy is the share of questions with citations that all match the golden
  `(document, page)` evidence; answerable answers need a citation and unanswerable answers
  must have none.
- p50 and p95 include retrieval plus answer generation, but exclude the judge call. Token
  totals include both answer and judge calls.
- Ollama has no provider API charge. The $0 figures exclude electricity and hardware costs.
- Run the current configured index and print the table with
  `uv run python -m src.eval.runner`; the default version label is `current`. `--version`
  changes only the report label, so set the matching index and retrieval environment values
  when reproducing a historical version.

The hand-computed metric test uses reciprocal ranks 1, 3, and not found: MRR is
`(1 + 1/3 + 0) / 3 = 0.44`. Correctness and faithfulness are judge labels, not deterministic
unit-test metrics.

## v0: naive baseline

- **Date:** 2026-12-23
- **Config:** pypdf page text, header/footer removal, fixed 500-token chunks (50 overlap)
  within each page, `BAAI/bge-small-en-v1.5` embeddings (no query instruction), ChromaDB
  cosine, vector search only, k=5. Collection `reglens_v0`.
- **Command:** `uv run python -m src.eval.runner --version v0 --no-llm`
- **Result:** Recall@5 0.724 (21/29), MRR 0.523.
- **LLM stage:** correctness 0.759, faithfulness 0.828, citation accuracy 0.333, refusal
  accuracy 1.000; p50 1.916 s, p95 13.130 s. Full token and cost details are in
  `docs/results/v0-dev.json`.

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
- **LLM stage:** correctness 0.966, faithfulness 1.000, citation accuracy 0.250, refusal
  accuracy 1.000; p50 2.640 s, p95 8.918 s. Full token and cost details are in
  `docs/results/v1-dev.json`.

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
- **LLM stage:** correctness 0.897, faithfulness 0.931, citation accuracy 0.278, refusal
  accuracy 1.000; p50 7.588 s, p95 12.456 s. Full results: `docs/results/v2-dev.json`.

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

## v3: numbered-paragraph chunking

- **Date:** 2026-12-23
- **Change (one thing):** within each page, text is split before every numbered-paragraph
  line (`6.`, `6.1`, `3.10.1 ...`), then consecutive paragraphs are merged up to 250 tokens
  (title line included) so a heading stays with its first paragraph. Oversized paragraphs are
  split with the fixed-size chunker. Pages with no numbered lines (the FAQs) keep fixed
  500-token chunks. Chunks still never cross a page. Title prefix and reranker as in v2.
- **Why:** v1/v2 chunks were whole pages (median 416 tokens); TRM chunks held 8 numbered
  paragraphs on average, so their embeddings blended several topics. q34's gold page was
  vector rank 21, just outside the reranker's 20 candidates.
- **Config:** `CHUNK_STRATEGY=paragraph`, `CHUNK_MAX_TOKENS=250`,
  `CHROMA_COLLECTION=reglens_v3` (399 chunks, median 199 tokens; v1 index: 213 chunks).
  Reproduce v2 with `CHUNK_STRATEGY=fixed CHROMA_COLLECTION=reglens_v1`.
- **Command:** `uv run python -m src.ingest.build_index` then
  `uv run python -m src.eval.runner --version v3 --no-llm`
- **Result:** Recall@5 **0.931** (27/29, +1 question), MRR **0.754** (+0.011, within noise).
- **Cost:** reranker retrieval median **6.2 s** per question (v2: 8.1 s), because chunks are
  shorter.
- **LLM stage:** correctness 0.862, faithfulness 0.897, citation accuracy 0.222, refusal
  accuracy 1.000; p50 6.342 s, p95 9.786 s. Full results: `docs/results/v3-dev.json`.

### What changed

| ID | v2 | v3 | Note |
|---|---|---|---|
| q37 | miss | hit | Section 3.10 "Outsourcing outside Singapore" is now a focused chunk. |
| q34 | miss | miss | Gold page moved from vector rank 21 to 14, so the reranker now sees it, but does not rank it into the top 5. Packing merged §5.6 (third-party reliance) with §6/§6.1 (sub-contracting) because together they fit in 250 tokens, so the chunk is smaller but still mixed. |
| q14 | miss | miss | Parsing problem (cover-page date not extracted); chunking cannot fix it. |

### Diagnostics (not separate versions)

| Measurement | Value | Meaning |
|---|---|---|
| v3 index, vector search only (no reranker) | Recall@5 0.897, MRR 0.698 | v1 index vector-only: 0.897 / 0.658. Smaller chunks improve vector ranking on their own. |
| Questions with the same page twice in the top 5 | **20 / 29** | Average 4.07 distinct pages out of 5. The risk predicted in the plan is real: duplicate chunks of one page waste slots. |

**Takeaway:** a modest gain (one question; MRR change is noise). The clearest next step is to
de-duplicate results by page, so the top 5 holds five different pages. Merging across
section boundaries (q34) and cover-page parsing (q14) remain open.

## v4: one chunk per page in the top 5

- **Date:** 2026-12-23
- **Change (one thing):** after reranking all 20 candidates, keep only the highest-ranked
  chunk of each `(doc_id, page)` and return the top 5 distinct pages. Index unchanged
  (`reglens_v3`), no extra model calls.
- **Why:** in v3, 20 of 29 questions had the same page twice in the top 5 (4.07 distinct
  pages on average), so duplicates pushed other pages out.
- **Config:** `DEDUPE_PAGES=true`. Reproduce v3 with `DEDUPE_PAGES=false` (checked: gives
  0.931 / 0.754 exactly, so the pipeline refactor did not change v3 behaviour).
- **Command:** `uv run python -m src.eval.runner --version v4 --no-llm`
- **Result:** Recall@5 **0.931** (27/29, unchanged), MRR **0.761** (+0.007, within noise).
  Distinct pages in the top 5: **5.0** for every question (v3: 4.07).
- **Cost:** none measurable; de-duplication is a loop over 20 hits.
- **LLM stage:** correctness 0.793, faithfulness 0.862, citation accuracy 0.250, refusal
  accuracy 1.000; p50 5.954 s, p95 11.915 s. Full results: `docs/results/v4-dev.json`.

### What changed

No question changed between hit and miss. MRR rose slightly because removing duplicates
above a gold page moves it up. By construction this change cannot lower Recall@5 or MRR on
page-level gold labels, so a gain was expected; it was small.

| ID | v3 | v4 | Note |
|---|---|---|---|
| q34 | miss | miss | After reranking, the gold page is 8th of 16 distinct pages. Freed slots go to pages 6 and 7, not to it: the reranker does not rate the mixed §5.6/§6.1 chunk highly. |
| q14 | miss | miss | Parsing problem (cover-page date not extracted). |

**Takeaway:** the remaining retrieval misses are not caused by wasted slots. They need
better text (q14: parsing) or better matching of casual wording (q34: query rewriting, or
not merging separate numbered sections into one chunk). Retrieval is now at 27/29, so answer
quality (the LLM stage) is the bigger unknown.

A caveat the retrieval metrics cannot show: when a page had two relevant chunks, the LLM now
sees only the better one. Whether that loses useful context is a question for the LLM eval.
