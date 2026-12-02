"""Quality gate: the KB benchmark must not fall below the agreed floor.

    docker compose exec ai-service python scripts/26_quality_gate.py
    docker compose exec ai-service python scripts/26_quality_gate.py --report data/eval/results/quality_gate.json

Runs data/eval/eval_questions_kb.json through the rule-based agent without the
LLM (extractive answers: deterministic, no API quota), the same configuration
as scripts/25_eval_by_group.py's "agent" run, and compares the pass rate per
question group with data/eval/quality_gate.json. Exit code 1 when any floor is
missed, so it can block a release. It needs the running stack with the indexed
corpus; GitHub CI runs the unit tests only (see .github/workflows/ci.yml and
docs/engineering/release-process.md).

A question passes when the answer cites a gold chunk and contains the required
facts, or, for an out-of-scope question, when it refuses (app/eval_framework.py).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.agent import RuleBasedAgent  # noqa: E402
from app.api.v1.chat import get_rag_service  # noqa: E402
from app.config import settings  # noqa: E402
from app.eval_framework import OUT_OF_SCOPE, EvalConfig, RAGEvaluator  # noqa: E402

QUESTIONS = ROOT / "data/eval/eval_questions_kb.json"
FLOORS = ROOT / "data/eval/quality_gate.json"


def failure_kind(result) -> str:
    if result.is_passed:
        return "pass"
    if result.category == OUT_OF_SCOPE:
        return "answered_out_of_scope"
    if result.refused:
        return "refused_gold_in_top10" if result.retrieval_rank > 0 else "refused_gold_not_in_top10"
    return "wrong_citation" if not result.citation_hit else "missing_facts"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--report", help="write the per-question results as JSON")
    args = parser.parse_args()

    floors = json.loads(FLOORS.read_text(encoding="utf-8"))
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    group_of = {item["id"]: item["group"] for item in questions}

    settings.ANSWER_DOMAIN_RULES = False  # the generic policy, as in production
    config = EvalConfig(run_name="quality_gate", architecture="hybrid_rag", use_llm=False)
    summary = RAGEvaluator(rag_service=RuleBasedAgent(rag=get_rag_service())).evaluate_benchmark(questions, config)

    groups = defaultdict(lambda: [0, 0])
    kinds = Counter()
    rows = []
    for result in summary.questions:
        group = group_of[result.question_id]
        groups[group][0] += 1
        groups[group][1] += int(result.is_passed)
        kind = failure_kind(result)
        kinds[kind] += 1
        rows.append({"id": result.question_id, "group": group, "kind": kind, "question": result.question})

    total = sum(n for n, _ in groups.values())
    passed = sum(ok for _, ok in groups.values())
    misses = []
    print(f"{'group':20s} {'pass':>9s} {'rate':>6s} {'floor':>6s}")
    for group, (n, ok) in sorted(groups.items()):
        floor = floors["min_group"].get(group)
        rate = ok / n
        verdict = "" if floor is None or rate >= floor else "  <-- below floor"
        if verdict:
            misses.append(group)
        print(f"{group:20s} {ok:4d}/{n:<4d} {rate:6.2f} {'' if floor is None else f'{floor:6.2f}'}{verdict}")
    overall = passed / total
    if overall < floors["min_overall"]:
        misses.append("overall")
    print(f"{'overall':20s} {passed:4d}/{total:<4d} {overall:6.2f} {floors['min_overall']:6.2f}"
          f"{'  <-- below floor' if overall < floors['min_overall'] else ''}")
    print("failures:", {kind: count for kind, count in kinds.items() if kind != "pass"})
    for row in rows:
        if row["kind"] != "pass":
            print(f"  - {row['id']} [{row['group']}] {row['kind']}: {row['question'][:90]}")

    if args.report:
        Path(args.report).write_text(json.dumps({"overall": overall, "groups": groups, "rows": rows},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    if misses:
        print(f"\nQUALITY GATE FAILED: {', '.join(misses)}")
        return 1
    print("\nQUALITY GATE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
