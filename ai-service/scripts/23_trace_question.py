"""Trace real questions through the chat path, from the agent rule to the cited answer.

  docker compose exec ai-service python scripts/23_trace_question.py
  docker compose exec ai-service python scripts/23_trace_question.py \
      --question "Vốn điều lệ của công ty là bao nhiêu?" --roles EMPLOYEE

Runs the same objects as POST /api/v1/chat/ask (chat.get_agent()) and records,
without changing any of them:

  * every Cypher query sent to Neo4j: its name in the .cypher files, the
    parameters and the rows returned (Neo4jStore._run is wrapped);
  * the vector hits (Qdrant), the graph hits (Neo4j) and the RRF fusion;
  * the context given to the LLM, the answer and its citations;
  * where each step lives in the code, with line numbers read from the
    source at run time, so the document never drifts from the code.

Writes data/eval/results/trace/trace_question.md and .json.
"""
from __future__ import annotations

import argparse
import inspect
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import rag_service as rag_module  # noqa: E402
from app.agent import agent as agent_module  # noqa: E402
from app.api.v1 import chat  # noqa: E402
from app.knowledge_graph import pipeline, schema, service  # noqa: E402
from app.knowledge_graph.store import Neo4jStore  # noqa: E402

DEFAULT_QUESTIONS = [
    "Vốn điều lệ của công ty là bao nhiêu?",          # KB1: Claim sau giải quyết mâu thuẫn
    "Ngày 10/6/2015 công ty đổi tên thành gì?",        # KB2: trang web, qua R8
    "Điều 15 của Điều lệ quy định gì?",                # upload + đồ thị, RRF
]
CYPHER_DIR = ROOT / "app/knowledge_graph/cypher"
ROWS_SHOWN = 5

# ------------------------------------------------------------ recording
_QUERY_NAMES = {text: name for name, text in schema.QUERIES.items()}
_calls: List[Dict[str, Any]] = []
_retrievals: List[Dict[str, Any]] = []
_contexts: List[Dict[str, Any]] = []


def _short(value: Any) -> Any:
    """Vectors and long texts are summarised so the trace stays readable."""
    if isinstance(value, list) and len(value) > 16 and all(isinstance(x, (int, float)) for x in value):
        return f"<vector {len(value)} chiều>"
    if isinstance(value, str) and len(value) > 160:
        return value[:157] + "…"
    if isinstance(value, list):
        return [_short(item) for item in value[:12]] + (["…"] if len(value) > 12 else [])
    if isinstance(value, dict):
        return {key: _short(item) for key, item in value.items()}
    return value


def _install_recorders() -> None:
    run = Neo4jStore._run

    def traced_run(self, query, **params):
        rows = run(self, query, **params)
        _calls.append({"query": _QUERY_NAMES.get(query, "<truy vấn nội tuyến>"),
                       "params": _short(params), "rows": len(rows),
                       "sample": [_short(row) for row in rows[:ROWS_SHOWN]]})
        return rows

    Neo4jStore._run = traced_run

    retrieve = rag_module.RAGService.retrieve_hits

    def traced_retrieve(self, query, **kwargs):
        hits, vector_hits, graph_hits = retrieve(self, query, **kwargs)
        _retrievals.append({"mode": kwargs.get("retrieval_mode"), "vector": vector_hits,
                            "graph": graph_hits, "fused": hits})
        return hits, vector_hits, graph_hits

    rag_module.RAGService.retrieve_hits = traced_retrieve

    build = rag_module.RAGService._build_context_and_citations

    def traced_build(self, hits, query):
        context, citations = build(self, hits, query)
        _contexts.append({"context": context, "chunk_ids": [hit.get("chunk_id") for hit in hits]})
        return context, citations

    rag_module.RAGService._build_context_and_citations = traced_build


# ------------------------------------------------------- code locations
def _rel(path: Path) -> str:
    """Repository path, the same inside the container (/app) and on the host."""
    return "ai-service/" + path.resolve().relative_to(ROOT).as_posix()


def _func(obj) -> str:
    lines, start = inspect.getsourcelines(obj)
    return f"{_rel(Path(inspect.getsourcefile(obj)))}:{start}-{start + len(lines) - 1}"


def _line(path: Path, pattern: str) -> str:
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if re.search(pattern, line):
            return f"{_rel(path)}:{number}"
    return f"{_rel(path)}:?"


def _cypher(name: str) -> str:
    for path in sorted(CYPHER_DIR.glob("*.cypher")):
        found = _line(path, rf"//\s*:name\s+{name}\b")
        if not found.endswith(":?"):
            return found
    return f"<{name}>"


def code_map() -> List[List[str]]:
    app = ROOT / "app"
    return [
        ["Cấu hình kết nối Neo4j (biến môi trường NEO4J_URI)", _line(app / "config.py", r"NEO4J_URI: str")],
        ["Tạo Neo4jStore từ cấu hình", _line(app / "knowledge_graph/service.py", r"Neo4jStore\(")],
        ["Mở driver Bolt tới Neo4j", _line(app / "knowledge_graph/store.py", r"GraphDatabase\.driver\(")],
        ["Mọi truy vấn Cypher đi qua", _func(Neo4jStore._run)],
        ["API nhận câu hỏi", _func(chat.ask_document_question)],
        ["Tác tử: chọn luật, gọi công cụ", _func(agent_module.RuleBasedAgent.ask)],
        ["Chọn luật tác tử bằng Cypher", _cypher("SELECT_AGENT_RULE")],
        ["Đọc giá trị thuộc tính đã giải quyết mâu thuẫn", _cypher("ATTRIBUTE_VALUES")],
        ["RAG: truy xuất vector + đồ thị", _func(rag_module.RAGService.retrieve_hits)],
        ["Tìm ứng viên đồ thị (Python)", _func(service.graph_search)],
        ["Ứng viên theo thực thể", _cypher("GRAPH_CANDIDATES")],
        ["Mở rộng theo dẫn chiếu điều khoản", _cypher("EXPAND_REFERENCES")],
        ["Mở rộng theo thực thể chung", _cypher("EXPAND_SHARED_ENTITIES")],
        ["Hàng Neo4j -> hit cùng dạng Qdrant", _func(service.graph_hit_from_row)],
        ["Trộn RRF", _func(pipeline.rrf_fuse)],
        ["Dựng ngữ cảnh và trích dẫn", _func(rag_module.RAGService._build_context_and_citations)],
    ]


# ---------------------------------------------------------------- output
def _compact(value: Any, limit: int = 320) -> str:
    text = json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _hit_row(rank: int, hit: Dict[str, Any], score_key: str) -> str:
    meta = hit.get("metadata") or {}
    source = meta.get("source_type") or "upload"
    title = (meta.get("title") or "").replace("|", "/")[:40]
    via = hit.get("graph_via", "vector")
    score = hit.get(score_key, hit.get("score"))
    return f"| {rank} | `{hit.get('chunk_id')}` | {source} | {title} | {via} | {score} |"


def _table(title: str, hits: List[Dict[str, Any]], score_key: str = "score") -> List[str]:
    if not hits:
        return [f"**{title}:** không có.", ""]
    out = [f"**{title}** ({len(hits)}, hiện {min(len(hits), ROWS_SHOWN)} đầu):", "",
           "| # | chunk_id | Nguồn | Tài liệu | Qua | Điểm |", "|---|---|---|---|---|---|"]
    out += [_hit_row(rank, hit, score_key) for rank, hit in enumerate(hits[:ROWS_SHOWN], start=1)]
    return out + [""]


def _trace_markdown(question: str, roles, response, calls, retrievals, contexts) -> List[str]:
    out = [f"## {question}", "", f"Vai trò người hỏi: `{roles}`. Mô hình: `{response.model_used}`.", ""]
    out += ["### 1. Tác tử chọn luật", "", "| Bước | Luật | Hành động | Kết quả |", "|---|---|---|---|"]
    for step in (response.agent_trace or [])[1:]:
        out.append(f"| {step['step']} | {step['rule']} | `{step['action']}` | {step.get('result', '')} |")
    out += ["", "### 2. Truy vấn Cypher đã gửi tới Neo4j", ""]
    for index, call in enumerate(calls, start=1):
        where = f" (`{_cypher(call['query'])}`)" if call["query"].isupper() else ""
        out += [f"**{index}. `{call['query']}`**{where}: trả về {call['rows']} hàng", "", "```text",
                "params: " + _compact(call["params"])]
        out += [f"row {number}: " + _compact(row) for number, row in enumerate(call["sample"], start=1)]
        out += ["```", ""]
    for retrieval in retrievals:
        out += [f"### 3. Truy xuất `{retrieval['mode']}`", ""]
        out += _table("Vector (Qdrant)", retrieval["vector"])
        out += _table("Đồ thị (Neo4j)", retrieval["graph"])
        out += _table("Sau trộn RRF (và rerank)", retrieval["fused"], "rrf_score")
    fused = retrievals[-1]["fused"] if retrievals else []
    ranks = {hit.get("chunk_id"): rank for rank, hit in enumerate(fused, start=1)}
    for context in contexts:
        out += ["### 4. Cổng bằng chứng (select_evidence) và ngữ cảnh đưa vào LLM", ""]
        for chunk_id in context["chunk_ids"]:
            hit = next((h for h in fused if h.get("chunk_id") == chunk_id), {})
            meta = hit.get("metadata") or {}
            out.append(f"- Đoạn được chọn `{chunk_id}`: hạng {ranks.get(chunk_id, '?')}/{len(fused)} sau trộn, "
                       f"nguồn {meta.get('source_type') or 'upload'}, qua {hit.get('graph_via', 'vector')}")
        out += ["", "```text", context["context"][:2500], "```", ""]
    out += ["### 5. Câu trả lời", "", response.answer, "", "| # | Nguồn | Tài liệu | Mở bằng | Trang |",
            "|---|---|---|---|---|"]
    for citation in response.citations:
        out.append(f"| {citation.index} | {citation.source_type} | {citation.title or ''} | "
                   f"{citation.source_uri or citation.document_id} | {citation.pages} |")
    return out + [""]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--question", action="append", help="câu hỏi (lặp lại được)")
    parser.add_argument("--roles", nargs="*", default=["EMPLOYEE"], help="vai trò; bỏ trống = ADMIN")
    parser.add_argument("--out", default=str(ROOT / "data/eval/results/trace"))
    args = parser.parse_args()

    locations = code_map()   # before the recorders wrap the functions
    _install_recorders()
    agent = chat.get_agent()
    roles = args.roles or None
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    md = ["# Truy vết câu hỏi qua RAG và KB", "",
          "Sinh bởi `ai-service/scripts/23_trace_question.py` trên hệ thống đang chạy; "
          "số dòng mã đọc từ mã nguồn lúc chạy.", "",
          "## Mã nguồn của từng bước", "", "| Bước | Vị trí |", "|---|---|"]
    md += [f"| {step} | `{where}` |" for step, where in locations] + [""]
    dump = []
    for question in args.question or DEFAULT_QUESTIONS:
        _calls.clear(); _retrievals.clear(); _contexts.clear()  # noqa: E702
        response = agent.ask(query=question, top_k=3, allowed_roles=roles)
        md += _trace_markdown(question, roles, response, list(_calls), list(_retrievals), list(_contexts))
        dump.append({"question": question, "roles": roles, "response": response.model_dump(),
                     "cypher": list(_calls), "contexts": list(_contexts),
                     "retrievals": [{key: _short(value) for key, value in r.items()} for r in _retrievals]})
        print(f"traced: {question} -> {[s.get('rule') for s in (response.agent_trace or [])[1:]]}")

    (out_dir / "trace_question.md").write_text("\n".join(md), encoding="utf-8")
    (out_dir / "trace_question.json").write_text(
        json.dumps(dump, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"wrote {out_dir / 'trace_question.md'}")


if __name__ == "__main__":
    main()
