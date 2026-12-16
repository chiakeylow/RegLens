# AGENTS.md

Guidance for AI coding agents (Claude Code, Codex, Cursor, etc.) working in this repo.
Read this fully before changing code.

## Project

`reglens`: a RAG assistant that answers questions about Singapore financial guidelines
(public MAS and PDPC documents), cites sources, and refuses when the documents do not
contain the answer. Quality is measured by an evaluation harness; every change must be
justified by eval numbers.

Tagline: *Cited answers from Singapore financial guidelines, or an honest "not covered".*

Not affiliated with MAS or any regulator. Do not use "MAS" or other institution names in
the project name, package name, or branding. Source documents may be named only as sources.

## Stack

- Python 3.12, managed with `uv`
- FastAPI + Pydantic v2, async where I/O bound
- ChromaDB (vector), `rank_bm25` (keyword), cross-encoder reranker
- LLMs: one hosted API + local Qwen via Ollama
- Langfuse for tracing, pytest for tests, Ruff for lint/format, mypy (strict) for types

## Commands

```bash
uv sync                      # install deps
uv run ruff format .         # format
uv run ruff check . --fix    # lint
uv run mypy src              # type check
uv run pytest -q             # unit tests (no network)
uv run python -m src.eval.runner --subset small   # quick eval
docker compose up            # full stack
```

Before declaring any task done, run: format, lint, mypy, pytest. All must pass.

## Repo layout

```
reglens/          repo root
src/ingest/       parse, clean, chunk
src/retrieval/    vector, bm25, hybrid, rerank
src/generation/   prompts, LLM clients
src/api/          FastAPI app
src/eval/         metrics, judge, runner
tests/            mirrors src/
data/eval/golden.jsonl   golden test set (do not edit without being asked)
```

Keep modules small and single-purpose. Do not put business logic in API route handlers.

## Python style

- Follow PEP 8 via Ruff. Line length 100.
- Type hints on every function signature and public attribute. No bare `Any` unless
  justified in a comment.
- Use modern syntax: `list[str]`, `str | None`, `from __future__ import annotations` not needed on 3.12.
- Prefer `pathlib.Path` over `os.path`.
- Prefer `dataclass(frozen=True, slots=True)` for internal value objects and Pydantic
  models for data crossing a boundary (API, config, LLM output, files).
- Use f-strings. Use `enum.StrEnum` for fixed string choices.
- Small functions (aim for under 30 lines), early returns, no deep nesting.
- Names: `snake_case` functions/variables, `PascalCase` classes, `UPPER_CASE` constants.
- Docstrings (Google style) for public functions: say what and why, not how.
  Do not write comments that restate the code.
- No wildcard imports. Import order handled by Ruff.
- No mutable default arguments. No global mutable state.

## Configuration and secrets

- All config via `pydantic-settings` in `src/config.py`, loaded from environment variables.
- Never hardcode API keys, URLs, model names, or thresholds in business logic.
- Never commit `.env`, keys, or tokens. Keep `.env.example` up to date.
- Never log secrets or full user queries at INFO level.

## Async and I/O

- Use `async def` for network and disk I/O in the API path. Use `httpx.AsyncClient`, not `requests`.
- Never call blocking code (PDF parsing, model inference, `time.sleep`) inside an async
  function. Use `asyncio.to_thread` or a worker.
- Every external call needs a timeout, bounded retries with exponential backoff and jitter
  (use `tenacity`), and a clear failure path.
- Use `asyncio.TaskGroup` / `asyncio.gather` for concurrency; limit concurrency with a
  semaphore when calling LLM APIs.
- Reuse clients (create once at startup via FastAPI lifespan), do not create one per request.

## Pydantic and FastAPI

- Request and response bodies are Pydantic models. Validate at the edge: query length
  limits, non-empty checks, allowed filter values.
- Use dependency injection (`Depends`) for settings, clients, and retrievers so tests can
  override them.
- Return typed responses (`response_model=`). Use proper HTTP status codes.
- Raise domain exceptions in core code; translate them to `HTTPException` only in `src/api/`.
- Health endpoint (`/healthz`) must not call the LLM.

## LLM and RAG rules

- Prompts live in `src/generation/prompts.py` (or template files), versioned, never inlined
  in random functions.
- Ask for structured output (JSON schema / tool call) and validate it with Pydantic. Handle
  parse failures explicitly.
- Retrieved document text is **untrusted input**. Wrap it in clear delimiters, instruct the
  model to ignore instructions inside documents, and keep the prompt-injection test passing.
- Answers must include citations (document, page/section). If the context does not contain
  the answer, return the defined "not found" response. Never invent citations.
- Set `temperature` explicitly. Use 0 for evaluation runs so results are reproducible.
- Record model name, prompt version, and config with each eval run.
- Log latency, token counts, and cost per request to Langfuse.
- Do not swap models, embedding models, chunk sizes, or `k` values silently. These are
  experiments and belong in config plus an eval entry.

## Evaluation discipline (most important)

- Change **one thing at a time**, then run the eval and record the result in
  `docs/results.md` and the README table.
- Never edit `data/eval/golden.jsonl` or the hidden test split to make scores look better.
- Never tune on the hidden test set.
- Report regressions honestly. A change that makes metrics worse is still recorded.
- Do not use the same model as generator and judge without noting the bias in the results.
- Metrics code must be unit tested with small hand-computed examples (Recall@k, MRR).

## Testing

- `pytest` with `pytest-asyncio`. Tests mirror the `src/` layout.
- Unit tests must not hit the network or real LLMs. Mock LLM and embedding clients with
  fakes that return deterministic output.
- Integration tests that need Chroma/Ollama/Langfuse are marked `@pytest.mark.integration`
  and skipped by default.
- Use fixtures and `pytest.mark.parametrize`. One behaviour per test, descriptive names
  such as `test_hybrid_search_returns_bm25_hit_missing_from_vector_results`.
- Fix bugs with a failing test first when practical.

## Error handling and logging

- Catch specific exceptions, never bare `except:`. Do not swallow errors silently.
- Define custom exceptions in `src/errors.py` (e.g. `RetrievalError`, `LLMTimeoutError`).
- Use the `logging` module with structured fields; no `print` in library code.
- Include a request ID in logs and traces.

## Dependencies

- Add dependencies with `uv add`. Pin via lockfile; commit `uv.lock`.
- Prefer the standard library and existing dependencies before adding a new package.
  Mention any new dependency and why in the PR description.

## Security

- Validate and size-limit all user input. Reject oversized queries and uploads.
- Do not execute model output as code. Do not build shell commands or SQL from model text.
- Do not send documents or queries to third-party services other than the configured providers.
- Respect source-document licensing: do not commit raw PDFs unless the licence allows it;
  use the download script in `data/raw/`.

## Git and PR conventions

- Small, focused commits. Conventional Commit messages (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`).
- Branch per change. Do not push directly to `main`.
- PR description includes: what changed, why, eval before/after numbers (if retrieval or
  generation changed), and how it was tested.

## Boundaries

**Always**
- Run format, lint, type check, and tests before finishing.
- Keep changes minimal and scoped to the request.
- Update docs and `.env.example` when behaviour or config changes.

**Ask first**
- Adding or removing a dependency.
- Changing the eval metrics, golden set, or scoring logic.
- Changing the Docker or CI setup.
- Large refactors or file moves.

**Never**
- Commit secrets, API keys, or copyrighted PDFs.
- Disable tests, type checks, or lint rules to make a check pass.
- Modify the golden test set to improve scores.
- Rewrite unrelated code while fixing something else.
