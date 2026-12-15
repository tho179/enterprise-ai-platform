"""Ablation with / without the knowledge base on the extended benchmark.

    docker compose exec ai-service python scripts/25_eval_by_group.py [--only flat_rag hybrid_rag]

Runs data/eval/eval_questions_kb.json (built by 24_build_kb_questions.py)
through four configurations, without the LLM (extractive answers), so the
numbers compare retrieval and the answer policy only:

  flat_rag    Qdrant vectors of the uploaded documents only: no KB
  graph_rag   Neo4j KB only (all of KB0/KB1/KB2 through the graph)
  hybrid_rag  both, fused by RRF (the default of the system)
  agent       the rule-based agent, which picks the mode per question

The summary is broken down by question group, so it shows on which kind of
question the KB makes the difference. Writes data/eval/results/kb_<run>.json
and data/eval/results/kb_ablation.md (with --tag T: kb_<run>_T.json, kb_ablation_T.md).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import settings  # noqa: E402
from app.eval_framework import OUT_OF_SCOPE, EvalConfig, RAGEvaluator  # noqa: E402
from app.rag_service import RAGService  # noqa: E402

QUESTIONS = ROOT / "data/eval/eval_questions_kb.json"
RESULTS = ROOT / "data/eval/results"
RUNS = ["flat_rag", "graph_rag", "hybrid_rag", "agent"]
GROUPS = ["goc_26_cau", "dieu_khoan_upload", "dieu_khoan_kb1", "kb2_web", "thuoc_tinh", "out_of_scope"]


def evaluate(rag, questions, run: str):
    # The generic answer policy for every run, as in production: the runs then
    # differ only in where the candidates come from.
    settings.ANSWER_DOMAIN_RULES = False
    if run == "agent":
        from app.agent import RuleBasedAgent

        service, architecture = RuleBasedAgent(rag=rag), "hybrid_rag"
    else:
        service, architecture = rag, run
    config = EvalConfig(run_name=f"kb_{run}", architecture=architecture, use_llm=False)
    return RAGEvaluator(rag_service=service).evaluate_benchmark(questions, config)


def by_group(summary, questions):
    group_of = {item["id"]: item["group"] for item in questions}
    rows = defaultdict(list)
    for result in summary.questions:
        rows[group_of[result.question_id]].append(result)
    table = {}
    for group, results in rows.items():
        n = len(results)
        if group == "out_of_scope" or all(r.category == OUT_OF_SCOPE for r in results):
            table[group] = {"n": n, "R@5": None, "MRR": None,
                            "pass": round(sum(r.is_passed for r in results) / n, 4)}
            continue
        labelled = [r for r in results if r.gold_chunk_ids]
        table[group] = {
            "n": n,
            "R@5": round(sum(1 for r in labelled if 0 < r.retrieval_rank <= 5) / len(labelled), 4) if labelled else None,
            "MRR": round(sum(1 / r.retrieval_rank for r in labelled if r.retrieval_rank) / len(labelled), 4) if labelled else None,
            "pass": round(sum(r.is_passed for r in results) / n, 4),
        }
    return table


def fmt(value):
    return "–" if value is None else f"{value:.2f}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="+", choices=RUNS)
    # Results quoted in the thesis are kept: a tagged run writes kb_<run>_<tag>.json
    # and kb_ablation_<tag>.md next to them.
    parser.add_argument("--tag", help="suffix for the result files, e.g. 20261128")
    args = parser.parse_args()
    suffix = f"_{args.tag}" if args.tag else ""

    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    rag = RAGService()
    RESULTS.mkdir(parents=True, exist_ok=True)
    tables = {}
    for run in args.only or RUNS:
        summary = evaluate(rag, questions, run)
        tables[run] = {"overall": {"n": summary.total_questions, "R@5": summary.recall_at_5,
                                   "MRR": summary.mrr, "pass": summary.pass_rate,
                                   "refusal": summary.refusal_accuracy,
                                   "false_refusal": summary.false_refusal_rate,
                                   "ms": summary.avg_latency_ms},
                       "groups": by_group(summary, questions)}
        (RESULTS / f"kb_{run}{suffix}.json").write_text(
            json.dumps({"tables": tables[run], "summary": summary.to_dict()}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        print(run, json.dumps(tables[run]["overall"]), flush=True)

    lines = ["| Nhóm câu hỏi | n | " + " | ".join(f"{r} R@5 / Pass" for r in tables) + " |",
             "|---|---|" + "---|" * len(tables)]
    counts = {g: next(iter(tables.values()))["groups"].get(g, {}).get("n", 0) for g in GROUPS}
    for group in GROUPS + ["overall"]:
        cells = []
        for run in tables:
            row = tables[run]["overall"] if group == "overall" else tables[run]["groups"].get(group)
            cells.append("–" if row is None else f"{fmt(row['R@5'])} / {fmt(row['pass'])}")
        n = len(questions) if group == "overall" else counts[group]
        lines.append(f"| {group} | {n} | " + " | ".join(cells) + " |")
    report = "\n".join(lines)
    (RESULTS / f"kb_ablation{suffix}.md").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
