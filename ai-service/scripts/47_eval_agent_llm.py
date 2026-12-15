"""The 100-question set answered as users see it: through the agent, with the configured LLM.

    docker compose exec -T ai-service python - < ai-service/scripts/47_eval_agent_llm.py > out.json

scripts/25 measures retrieval and the evidence gate without an LLM, so that runs can be
repeated. This one adds the LLM: the same gold passages, the same required facts, plus which
model wrote each answer, how long it took and how many tokens it used. One line per question
goes to stderr; the JSON goes to stdout.

Free LLM plans allow a few thousand tokens a minute, so the questions are spaced out
(EVAL_PAUSE seconds, 25 by default) and a question asked while no model was available is
asked again, at most twice.
"""
import json
import os
import sys
import time

from app.api.v1.chat import get_agent
from app.eval_framework import fact_recall
from app.llm_client import resolve_llm, resting_members

only = os.environ.get("EVAL_GROUP")
items = [i for i in json.load(open("data/eval/eval_questions_kb.json", encoding="utf-8"))
         if not only or i["group"] == only]
agent = get_agent()
agent.ask("Thời giờ làm việc trong một tuần?", allowed_roles=["EMPLOYEE"])   # loads the models; not counted
pause = float(os.environ.get("EVAL_PAUSE", "25"))
members = (resolve_llm().members or [1])
queue = [(item, 1) for item in items]
rows = []
while queue:
    item, attempt = queue.pop(0)
    time.sleep(pause)
    for _ in range(60):                                                     # until a hosted model is ready again
        if len(resting_members()) < len(members):
            break
        time.sleep(10)
    started = time.perf_counter()
    response = agent.ask(item["question"], allowed_roles=["ADMIN"])
    seconds = time.perf_counter() - started
    if "fallback" in str(response.model_used) and attempt < 3:
        queue.append((item, attempt + 1))
        print("LAI", item["id"], f"{seconds:5.1f}s", response.model_used, file=sys.stderr, flush=True)
        continue
    cited = [c.chunk_id for c in response.citations]
    refused = not cited
    facts = item.get("answer_facts") or []
    recall = fact_recall(response.answer, facts)
    gold = item.get("gold_chunk_ids") or []
    if item["category"] == "out_of_scope":
        passed = refused
    else:
        passed = not refused and bool(set(gold) & set(cited)) and (recall is None or recall >= 1.0)
    rows.append({"id": item["id"], "group": item["group"], "category": item["category"], "question": item["question"],
                 "passed": passed, "refused": refused, "gold_cited": bool(set(gold) & set(cited)),
                 "fact_recall": recall, "model": response.model_used, "attempt": attempt, "seconds": round(seconds, 2),
                 "tokens": response.llm_usage, "timings_ms": response.timings_ms, "answer": response.answer, "cited": cited})
    print("OK " if passed else "SAI", item["id"], f"{seconds:5.1f}s", response.model_used, file=sys.stderr, flush=True)
    json.dump(rows, open("/tmp/eval_agent_llm.json", "w", encoding="utf-8"), ensure_ascii=False, default=str)
json.dump(rows, sys.stdout, ensure_ascii=False, indent=1, default=str)
