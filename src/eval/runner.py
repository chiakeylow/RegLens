"""Run the golden set through RegLens and print a results table."""

import argparse
import asyncio
import json
import time
from pathlib import Path

from src.config import get_settings
from src.eval.judge import judge_answer
from src.eval.metrics import (
    citation_accuracy,
    estimate_cost_usd,
    mean_score,
    mrr,
    percentile,
    recall_at_k,
)
from src.generation.answer import SYSTEM, build_user_prompt
from src.generation.llm import LLMClient
from src.retrieval.pipeline import retrieve

GOLDEN = Path("data/eval/golden.jsonl")
RESULTS_DIR = Path("docs/results")


def load_golden(split: str, path: Path = GOLDEN) -> list[dict]:
    """Return the golden rows for one split, decoded as UTF-8."""
    text = path.read_text(encoding="utf-8")
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return [row for row in rows if row["split"] == split]


def gold_pages(row: dict) -> set[tuple[str, int]]:
    """Return the (doc_id, page) pairs a golden row cites as evidence."""
    return {(evidence["doc"], evidence["page"]) for evidence in row["evidence"]}


def find_misses(
    rows: list[dict],
    ranked: list[list[tuple[str, int]]],
    gold: list[set[tuple[str, int]]],
) -> list[dict]:
    """Return questions whose gold pages are absent from the retrieved results."""
    return [
        {"id": row["id"], "question": row["question"], "gold": sorted(expected), "got": hits}
        for row, hits, expected in zip(rows, ranked, gold, strict=True)
        if not expected & set(hits)
    ]


def eval_retrieval(rows: list[dict], k: int = 5) -> dict:
    """Score retrieved page rankings against answerable golden evidence."""
    answerable = [row for row in rows if row["answerable"]]
    ranked, gold = [], []
    for row in answerable:
        hits = retrieve(row["question"], k)
        ranked.append([(hit["doc_id"], hit["page"]) for hit in hits])
        gold.append(gold_pages(row))
    return {
        "n_answerable": len(answerable),
        f"recall@{k}": recall_at_k(ranked, gold, k),
        "mrr": mrr(ranked, gold, k),
        "misses": find_misses(answerable, ranked, gold),
    }


async def eval_answers(rows: list[dict], k: int = 5) -> dict:
    """Generate and judge answers, then compute answer, citation and operations metrics."""
    settings = get_settings()
    llm = LLMClient(settings)
    latencies: list[float] = []
    prompt_tokens = completion_tokens = judge_prompt_tokens = judge_completion_tokens = 0
    outputs = []
    correct_scores: list[bool] = []
    faithful_scores: list[bool] = []

    for row in rows:
        start = time.perf_counter()
        hits = retrieve(row["question"], k)
        result = await llm.complete(SYSTEM, build_user_prompt(row["question"], hits))
        latencies.append(time.perf_counter() - start)
        prompt_tokens += result.prompt_tokens
        completion_tokens += result.completion_tokens
        answer = result.text.strip()
        output = {
            "id": row["id"],
            "answer": answer,
            "found": answer != "NOT_FOUND",
            "model": result.model,
        }

        if row["answerable"]:
            context = "\n\n".join(
                f"[{hit['doc_id']} p.{hit['page']}]\n{hit['text']}" for hit in hits
            )
            assessment, judge_in, judge_out = await judge_answer(
                llm, row["question"], row["answer"], answer, context
            )
            judge_prompt_tokens += judge_in
            judge_completion_tokens += judge_out
            correct_scores.append(assessment.correct)
            faithful_scores.append(assessment.faithful)
            output["correct"] = assessment.correct
            output["faithful"] = assessment.faithful
            output["judge_reason"] = assessment.reason
        outputs.append(output)

    answers = [output["answer"] for output in outputs]
    correctness = [row["answerable"] for row in rows]
    citation_score = citation_accuracy(answers, [gold_pages(row) for row in rows], correctness)
    unanswerable = [row for row in rows if not row["answerable"]]
    output_by_id = {output["id"]: output for output in outputs}
    refusals = sum(output_by_id[row["id"]]["answer"].strip() == "NOT_FOUND" for row in unanswerable)
    answer_cost = estimate_cost_usd(
        prompt_tokens,
        completion_tokens,
        settings.llm_input_cost_per_million_usd,
        settings.llm_output_cost_per_million_usd,
    )
    judge_cost = estimate_cost_usd(
        judge_prompt_tokens,
        judge_completion_tokens,
        settings.llm_input_cost_per_million_usd,
        settings.llm_output_cost_per_million_usd,
    )
    return {
        "correctness": mean_score(correct_scores),
        "faithfulness": mean_score(faithful_scores),
        "citation_accuracy": citation_score,
        "refusal_accuracy": refusals / len(unanswerable) if unanswerable else None,
        "false_refusals": sum(
            row["answerable"] and not output_by_id[row["id"]]["found"] for row in rows
        ),
        "p50_latency_s": percentile(latencies, 50),
        "p95_latency_s": percentile(latencies, 95),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "judge_prompt_tokens": judge_prompt_tokens,
        "judge_completion_tokens": judge_completion_tokens,
        "total_tokens": prompt_tokens
        + completion_tokens
        + judge_prompt_tokens
        + judge_completion_tokens,
        "answer_cost_usd": answer_cost,
        "judge_cost_usd": judge_cost,
        "cost_per_100_queries_usd": answer_cost * 100 / len(rows) if rows else 0.0,
        "answer_model": llm.model,
        "judge_model": llm.model,
        "outputs": outputs,
    }


def print_results(report: dict) -> None:
    """Print retrieval, answer-quality and operational metrics as one table."""
    rows = [
        ("Recall@5", f"{report.get('recall@5', float('nan')):.3f}"),
        ("MRR", f"{report.get('mrr', float('nan')):.3f}"),
    ]
    for key in (
        "correctness",
        "faithfulness",
        "citation_accuracy",
        "refusal_accuracy",
        "p50_latency_s",
        "p95_latency_s",
        "total_tokens",
        "cost_per_100_queries_usd",
    ):
        value = report.get(key)
        rows.append(
            (
                key,
                "n/a"
                if value is None
                else f"{value:.3f}"
                if isinstance(value, float)
                else str(value),
            )
        )
    width = max(len(label) for label, _ in rows)
    print(f"Results: {report['version']} / {report['split']} ({report['n_questions']} questions)")
    print(f"{'Metric':<{width}}  Value")
    print(f"{'-' * width}  -----")
    for label, value in rows:
        print(f"{label:<{width}}  {value}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="current", help="label for this run")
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
    (RESULTS_DIR / f"{args.version}-{args.split}.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print_results(report)


if __name__ == "__main__":
    main()
