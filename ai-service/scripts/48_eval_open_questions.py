"""Broad questions as users type them, answered through the agent with the configured LLM.

    docker compose cp ai-service/data/eval/eval_questions_open.json ai-service:/tmp/open.json
    docker compose exec -T -e QUESTIONS=/tmp/open.json ai-service python - < ai-service/scripts/48_eval_open_questions.py > out.json

scripts/26 (quality gate) runs without an LLM, so the LLM rescue below the evidence gate and the
way passages are handed to the model are not measured there. This set is: framed questions
("chính sách thưởng", "quy định về mật khẩu"), questions whose answer sits next to a similar item
of the same document (where a model may move a condition from one item to the other), documents
without detected headings, and out-of-scope questions with the same framing words.

A question passes when the answer cites a document of `gold_titles`, contains every fact of
`answer_facts` and none of `forbidden_facts` (accent- and case-insensitive); an out-of-scope
question passes when it is refused with no source. One line per question goes to stderr; the JSON
goes to stdout. EVAL_PAUSE spaces the questions out for free LLM plans (10 s by default).
"""
import json
import os
import sys
import time

sys.path.insert(0, "/app")
from app.api.v1.chat import get_agent                 # noqa: E402
from app.embedding_service import fold_text           # noqa: E402
from app.eval_framework import fact_recall            # noqa: E402
from app.llm_client import resolve_llm, resting_members  # noqa: E402

items = json.load(open(os.environ.get("QUESTIONS", "data/eval/eval_questions_open.json"), encoding="utf-8"))
only = os.environ.get("EVAL_GROUP")
items = [item for item in items if not only or item["group"] == only]
agent = get_agent()
agent.ask("Thời giờ làm việc trong một tuần?", allowed_roles=["EMPLOYEE"])   # loads the models; not counted
pause = float(os.environ.get("EVAL_PAUSE", "10"))
members = resolve_llm().members or [1]
queue = [(item, 1) for item in items]
rows = []
while queue:
    item, attempt = queue.pop(0)
    time.sleep(pause)
    for _ in range(60):                                   # until a hosted model is ready again
        if len(resting_members()) < len(members):
            break
        time.sleep(10)
    started = time.perf_counter()
    response = agent.ask(item["question"], allowed_roles=["ADMIN"])
    seconds = time.perf_counter() - started
    if ("fallback" in str(response.model_used) or response.model_used == "llm-unavailable") and attempt < 3:
        queue.append((item, attempt + 1))
        print("LAI", item["id"], f"{seconds:5.1f}s", response.model_used, file=sys.stderr, flush=True)
        continue
    titles = [fold_text(c.title or "") for c in response.citations]
    refused = not response.citations
    folded = fold_text(response.answer)
    if item.get("category") == "out_of_scope":
        passed, reason = refused, "" if refused else "answered"
        recall, mixed, gold = None, [], False
    else:
        gold = any(g in t for g in item.get("gold_titles", []) for t in titles)
        recall = fact_recall(response.answer, item.get("answer_facts") or [])
        mixed = [f for f in item.get("forbidden_facts") or [] if fold_text(f) in folded]
        reason = ("refused" if refused else "wrong_document" if not gold
                  else "missing_fact" if recall is not None and recall < 1.0 else "mixed" if mixed else "")
        passed = not reason
    rows.append({"id": item["id"], "group": item["group"], "question": item["question"], "passed": passed,
                 "reason": reason, "refused": refused, "gold_cited": gold, "fact_recall": recall, "mixed": mixed,
                 "model": response.model_used, "attempt": attempt, "seconds": round(seconds, 2),
                 "cited": [c.title for c in response.citations], "answer": response.answer})
    print("OK " if passed else "SAI", item["id"], f"{seconds:5.1f}s", reason, response.model_used,
          file=sys.stderr, flush=True)

groups = {}
for row in rows:
    group = groups.setdefault(row["group"], [0, 0])
    group[0] += row["passed"]
    group[1] += 1
summary = {group: f"{ok}/{total}" for group, (ok, total) in groups.items()}
summary["overall"] = f"{sum(r['passed'] for r in rows)}/{len(rows)}"
print(json.dumps(summary, ensure_ascii=False), file=sys.stderr, flush=True)
json.dump({"summary": summary, "rows": rows}, sys.stdout, ensure_ascii=False, indent=1)
