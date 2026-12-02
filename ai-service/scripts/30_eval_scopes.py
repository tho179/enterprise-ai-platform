"""Evaluation per chat tab (ADR 0009).

    docker compose exec ai-service python scripts/30_eval_scopes.py [--tag 20261128]

For each tab, with the filters the backend sets for it (mirror of ChatScope.java):

  integrity  every citation of every answer lies inside the tab        (must be 100 %)
  recall     questions whose gold passage is in the tab cite that gold (in-tab recall)
  refusal    out-of-scope questions asked in the tab are refused

Questions: data/eval/eval_questions_kb.json (100) + eval_questions_tabs.json (14
DOCX/Markdown pilot questions). The tab of a question comes from the labels of
its gold chunks in Neo4j. No LLM: answers are extractive, as in the quality gate.
Exit code 1 if integrity is below 100 %.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.agent import RuleBasedAgent  # noqa: E402
from app.config import settings  # noqa: E402
from app.knowledge_graph.service import get_store  # noqa: E402
from app.rag_service import RAGService  # noqa: E402

EVAL = ROOT / "data/eval"
RESULTS = EVAL / "results"
# Keep in step with backend ChatScope.java.
SCOPES = {
    "quy_che": {"authorities": ["noi_bo_bat_buoc"]},
    "nhan_su": {"domains": ["nhan_su"]},
    "it": {"domains": ["cong_nghe_thong_tin"]},
    "marketing": {"domains": ["kinh_doanh_marketing"]},
    "tham_khao": {"authorities": ["tham_khao_ngoai"]},
}
# Labels of chunks ingested before ADR 0003, as the retrieval filters read them.
DEFAULT_DOMAIN, DEFAULT_AUTHORITY = "chung", "noi_bo_bat_buoc"


def inside(scope: dict, domain, authority) -> bool:
    domain, authority = domain or DEFAULT_DOMAIN, authority or DEFAULT_AUTHORITY
    if "domains" in scope:
        return domain in scope["domains"]
    return authority in scope["authorities"]


def gold_labels(questions) -> dict:
    ids = sorted({gid for q in questions for gid in q.get("gold_chunk_ids") or []})
    rows = get_store()._run(
        "MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk) WHERE c.chunk_id IN $ids "
        "RETURN c.chunk_id AS id, d.domain AS domain, d.authority AS authority",
        ids=ids,
    )
    return {row["id"]: (row["domain"], row["authority"]) for row in rows}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", help="suffix for the result files")
    args = parser.parse_args()
    suffix = f"_{args.tag}" if args.tag else ""

    questions = json.loads((EVAL / "eval_questions_kb.json").read_text(encoding="utf-8"))
    questions += json.loads((EVAL / "eval_questions_tabs.json").read_text(encoding="utf-8"))
    labels = gold_labels(questions)
    settings.ANSWER_DOMAIN_RULES = False
    agent = RuleBasedAgent(rag=RAGService())

    report = {}
    for name, scope in SCOPES.items():
        rows = {"recall_n": 0, "recall_pass": 0, "refusal_n": 0, "refusal_pass": 0,
                "answers": 0, "citations": 0, "outside": 0, "misses": [], "leaks": []}
        for question in questions:
            out_of_scope = question.get("group") == "out_of_scope"
            gold = set(question.get("gold_chunk_ids") or [])
            in_tab = any(inside(scope, *labels[g]) for g in gold if g in labels)
            if not (out_of_scope or in_tab):
                continue
            response = agent.ask(query=question["question"], top_k=3, use_llm=False, scope=name, **scope)
            cited = response.citations
            rows["answers"] += 1
            rows["citations"] += len(cited)
            for citation in cited:
                if not inside(scope, citation.domain, citation.authority):
                    rows["outside"] += 1
                    rows["leaks"].append([question["id"], citation.chunk_id, citation.domain, citation.authority])
            if out_of_scope:
                rows["refusal_n"] += 1
                rows["refusal_pass"] += not cited
            else:
                rows["recall_n"] += 1
                hit = any(c.chunk_id in gold for c in cited)
                rows["recall_pass"] += hit
                if not hit:
                    rows["misses"].append(question["id"])
        rows["integrity"] = 1.0 if not rows["citations"] else 1 - rows["outside"] / rows["citations"]
        report[name] = rows
        print(name, json.dumps({k: v for k, v in rows.items() if k not in ("misses", "leaks")}), flush=True)

    def rate(passed, total):
        return "–" if not total else f"{passed}/{total} ({passed / total:.0%})"

    lines = ["| Tab | Trích dẫn trong tab | Câu có đáp án trong tab: trích đúng | Câu ngoài phạm vi: từ chối |",
             "|---|---|---|---|"]
    for name, rows in report.items():
        lines.append(f"| {name} | {rows['integrity']:.0%} ({rows['citations']} trích dẫn) | "
                     f"{rate(rows['recall_pass'], rows['recall_n'])} | {rate(rows['refusal_pass'], rows['refusal_n'])} |")
    table = "\n".join(lines)
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"scopes{suffix}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTS / f"scopes{suffix}.md").write_text(table + "\n", encoding="utf-8")
    print(table)
    for name, rows in report.items():
        if rows["misses"]:
            print(f"{name} misses: {' '.join(rows['misses'])}")
    leaked = [name for name, rows in report.items() if rows["outside"]]
    if leaked:
        print("INTEGRITY FAILED:", leaked)
        return 1
    print("INTEGRITY OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
