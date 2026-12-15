"""Answers as employees read them: questions whose answer is one case of a list, or all of it.

    docker compose exec ai-service python scripts/35_eval_list_answers.py [--only l01 l09] [--runs 2]

The benchmark of scripts/25 runs without an LLM and accepts an answer that cites
the right passage. It cannot see "Kết hôn được nghỉ mấy ngày?" answered with the
line about a child's wedding. Here the configured LLM answers through the agent,
as in the chat, and the answer must state every fact of the question (each fact:
any of its wordings, accents ignored); an out-of-scope question must be refused.
The facts were read in the documents (field "source"), not in earlier answers.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.api.v1.chat import get_agent  # noqa: E402
from app.embedding_service import fold_text  # noqa: E402

QUESTIONS = ROOT / "data/eval/eval_questions_lists.json"


def verdict(item: dict, response) -> list:
    """What is missing from the answer; empty when it is right."""
    refused = not response.citations
    if item.get("refuse"):
        return [] if refused else ["phải từ chối"]
    text = " ".join(fold_text(response.answer).split())
    return ["bị từ chối"] if refused else [fact[0] for fact in item["facts"] if not any(way in text for way in fact)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--runs", type=int, default=1, help="LLM answers vary: ask each question this many times")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    items = [item for item in json.loads(QUESTIONS.read_text(encoding="utf-8"))
             if not args.only or item["id"] in args.only]
    agent = get_agent()
    right, rows = {}, []
    for item in items:
        for _ in range(args.runs):
            response = agent.ask(item["question"], allowed_roles=["EMPLOYEE"])
            missing = verdict(item, response)
            right.setdefault(item["group"], []).append(not missing)
            rows.append({"id": item["id"], "question": item["question"], "missing": missing, "answer": response.answer,
                         "model": response.model_used, "ms": response.execution_time_ms,
                         "tokens": response.llm_usage, "cited": [c.chunk_id for c in response.citations]})
            print(("OK  " if not missing else "SAI ") + item["id"], item["question"],
                  f"| thiếu: {', '.join(missing)} | {response.answer[:200]!r}" if missing else "", flush=True)
    for group, marks in right.items():
        print(f"{group}: {sum(marks)}/{len(marks)}")
    print(f"trung bình {sum(row['ms'] for row in rows) / len(rows) / 1000:.1f} giây")
    if args.out:
        args.out.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
