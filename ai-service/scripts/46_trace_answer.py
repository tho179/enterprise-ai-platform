"""One real question through the whole pipeline, step by step, for chapter 4 (read only).

    docker compose exec -T ai-service python - < ai-service/scripts/46_trace_answer.py > trace.json

Runs the agent as the chat does (role EMPLOYEE, with the configured LLM) and records what each step
receives and returns: candidates of both searches, fused order, cross-encoder scores, chosen
evidence, the messages sent to the LLM, its answer, citations and the time of every step.
"""
import json
import sys

sys.path.insert(0, "/app")
from app import rag_service as rs                                                        # noqa: E402
from app.agent.agent import RuleBasedAgent                                               # noqa: E402

QUESTIONS = ["Hội đồng Quản trị gồm bao nhiêu thành viên?", "Ngày 10/6/2015 công ty đổi tên thành gì?",
             "Vốn điều lệ hiện nay là bao nhiêu?", "Cách làm bánh pizza hải sản phô mai?"]
log = {}


def short(hit, **more):
    meta = hit.get("metadata") or {}
    return {"chunk_id": hit.get("chunk_id"), "title": meta.get("title"), "section": meta.get("section_path"),
            "page": meta.get("page_start"), "source": meta.get("source_type"), "via": hit.get("graph_via"),
            "score": hit.get("score"), "cosine": hit.get("vector_score") or hit.get("cosine"),
            "rerank": hit.get("rerank_score"), "keys": sorted(hit), "text": hit.get("content", "")[:700], **more}


def wrap(owner, name, keep):
    real = getattr(owner, name)

    def run(*args, **kwargs):
        out = real(*args, **kwargs)
        log["steps"].append({"step": name, **keep(args, kwargs, out)})
        return out
    setattr(owner, name, run)


wrap(rs, "graph_search", lambda a, k, o: {"hits": [short(h) for h in o], "n": len(o)})
wrap(rs.RAGService, "_fuse_hits", lambda a, k, o: {"vector": [short(h) for h in a[0][:20]], "vector_ids": [h.get("chunk_id") for h in a[0]],
                                                   "graph_ids": [h.get("chunk_id") for h in a[1]], "fused_ids": [h.get("chunk_id") for h in o], "vector_n": len(a[0]), "graph_n": len(a[1]),
                                                   "fused": [short(h) for h in o[:25]], "n": len(o)})
wrap(rs, "select_evidence", lambda a, k, o: {"in": [short(h) for h in a[1][:15]],
                                             "out": [short(h, window=h.get("answer_window")) for h in o]})
wrap(rs, "chat_completion", lambda a, k, o: {"messages": a[1], "out": o})
rs.RAGService._fuse_hits = staticmethod(rs.RAGService._fuse_hits)
agent, result = RuleBasedAgent(), []
for question in QUESTIONS:
    for mode in ("agent", "flat_rag"):
        log = {"question": question, "mode": mode, "steps": []}
        answer = (agent.ask(question, allowed_roles=["EMPLOYEE"]) if mode == "agent"
                  else agent.rag.ask(question, retrieval_mode="flat_rag", allowed_roles=["EMPLOYEE"], use_llm=False))
        log["answer"] = json.loads(answer.model_dump_json())
        result.append(log)
print(json.dumps(result, ensure_ascii=False))
