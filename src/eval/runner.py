"""Run the golden set through RegLens and print a results table."""

import argparse
import asyncio
import json
import time
from pathlib import Path

from src.eval.metrics import mrr, percentile, recall_at_k
from src.generation.answer import SYSTEM, build_user_prompt
from src.generation.llm import LLMClient
from src.retrieval.pipeline import retrieve

GOLDEN = Path("data/eval/golden.jsonl")
RESULTS_DIR = Path("docs/results")


def load_golden(split: str, path: Path = GOLDEN) -> list[dict]:
    """Return the golden rows for one split.

    The file is read as UTF-8 explicitly: the Windows default (cp1252) garbles curly quotes.
    """
    text = path.read_text(encoding="utf-8")
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return [r for r in rows if r["split"] == split]


def gold_pages(row: dict) -> set[tuple[str, int]]:
    """Return the (doc_id, page) pairs a golden row cites as evidence."""
    return {(e["doc"], e["page"]) for e in row["evidence"]}


def find_misses(
    rows: list[dict],
    ranked: list[list[tuple[str, int]]],
    gold: list[set[tuple[str, int]]],
) -> list[dict]:
    """Return questions whose gold pages are all absent from the retrieved results.

    These are the failures to read by hand: the LLM cannot answer them whatever it does.
    """
    return [
        {"id": r["id"], "question": r["question"], "gold": sorted(g), "got": ranks}
        for r, ranks, g in zip(rows, ranked, gold, strict=True)
        if not g & set(ranks)
    ]


def eval_retrieval(rows: list[dict], k: int = 5) -> dict:
    answerable = [r for r in rows if r["answerable"]]
    ranked, gold = [], []
    for r in answerable:
        hits = retrieve(r["question"], k)
        ranked.append([(h["doc_id"], h["page"]) for h in hits])
        gold.append(gold_pages(r))
    return {
        "n_answerable": len(answerable),
        f"recall@{k}": recall_at_k(ranked, gold, k),
        "mrr": mrr(ranked, gold, k),
        "misses": find_misses(answerable, ranked, gold),
    }


async def eval_answers(rows: list[dict], k: int = 5) -> dict:
    llm = LLMClient()
    latencies, tokens, outputs = [], 0, []
    for r in rows:
        start = time.perf_counter()
        hits = retrieve(r["question"], k)
        result = await llm.complete(SYSTEM, build_user_prompt(r["question"], hits))
        latencies.append(time.perf_counter() - start)
        tokens += result.prompt_tokens + result.completion_tokens
        outputs.append(
            {"id": r["id"], "answer": result.text, "found": result.text.strip() != "NOT_FOUND"}
        )

    unanswerable = {r["id"] for r in rows if not r["answerable"]}
    refused = sum(1 for o in outputs if o["id"] in unanswerable and not o["found"])
    wrongly_refused = sum(1 for o, r in zip(outputs, rows) if r["answerable"] and not o["found"])
    return {
        "refusal_accuracy": refused / len(unanswerable) if unanswerable else None,
        "false_refusals": wrongly_refused,
        "p50_latency_s": percentile(latencies, 50),
        "p95_latency_s": percentile(latencies, 95),
        "total_tokens": tokens,
        "outputs": outputs,  # keep these so you can read the failures
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True, help="label, e.g. v0")
    parser.add_argument("--split", default="dev", choices=["dev", "test"])
    parser.add_argument("--no-llm", action="store_true", help="retrieval metrics only")
    args = parser.parse_args()

    rows = load_golden(args.split)
    report = {
        "version": args.version,
        "split": args.split,
        "n_questions": len(rows),
        **eval_retrieval(rows),
    }
    if not args.no_llm:
        report.update(asyncio.run(eval_answers(rows)))

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / f"{args.version}-{args.split}.json").write_text(json.dumps(report, indent=2))

    for key, value in report.items():
        if key not in ("outputs", "misses"):
            print(f"{key:20} {round(value, 3) if isinstance(value, float) else value}")

    print(f"\nRetrieval misses ({len(report['misses'])}):")
    for miss in report["misses"]:
        print(f"  {miss['id']}: {miss['question']}")
        print(f"    gold: {miss['gold']}")
        print(f"    got:  {miss['got']}")


if __name__ == "__main__":
    main()
