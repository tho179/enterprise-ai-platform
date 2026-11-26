"""Build the extended benchmark (>= 100 questions) from the structure of the KB.

    docker compose exec ai-service python scripts/24_build_kb_questions.py

The 26 hand-labelled questions of eval_questions.json stay as they are. The
new questions are generated from structure, so their gold chunks are known
without manual labelling:

  dieu_khoan_upload  "Điều N. <tiêu đề>" of an uploaded document -> the chunks
                     of that article in that document
  dieu_khoan_kb1     the same for a KB1 PDF (Điều lệ 2026, quy chế, nội quy...)
                     that exists only in Neo4j, not in Qdrant
  kb2_web            a dated event on a KB2 web page -> the chunk with the date
  thuoc_tinh         a single-valued attribute -> the chunk of the accepted Claim
  out_of_scope       questions the documents do not answer (must be refused)

Limits: the generated questions follow templates (they read like a heading,
not like a user), and an article split across chunks counts any of its
chunks as correct. Writes data/eval/eval_questions_kb.json.
"""
from __future__ import annotations

import json
import random
import unicodedata
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.knowledge_graph.service import get_store  # noqa: E402

BASE = ROOT / "data/eval/eval_questions.json"
OUT = ROOT / "data/eval/eval_questions_kb.json"
SEED = 23

ARTICLE = re.compile(r"^Điều\s+(\d{1,3})\s*[.:]\s*(.{6,90})$")
CLEAN_TITLE = re.compile(r"^[A-Za-zÀ-ỹĐđ ,;()/-]+$")
DATE = re.compile(r"(?:Ngày\s+)?(\d{1,2}/\d{1,2}/\d{4}|\d{1,2}/\d{4})\s*:\s*([^\n]{15,160})")

ARTICLE_CHUNKS = """
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk)
WHERE d.source_type = $source_type AND coalesce(d.is_current, true) AND d.duplicate_of IS NULL
  AND size(c.section_path) > 0
RETURN d.doc_id AS doc_id, d.title AS title, c.chunk_id AS chunk_id, c.section_path AS path
"""

WEB_CHUNKS = """
MATCH (d:Document {source_type: 'web'})-[:HAS_CHUNK]->(c:Chunk)
RETURN d.title AS title, c.chunk_id AS chunk_id, c.text AS text
"""

ACCEPTED_CLAIMS = """
MATCH (c:Chunk)-[:ASSERTS]->(x:Claim {status: 'accepted'})
RETURN x.attribute AS attribute, collect(DISTINCT c.chunk_id) AS chunks, collect(DISTINCT x.value)[0] AS value
"""

EXTRA_OUT_OF_SCOPE = [
    "Thời tiết Hà Nội ngày mai thế nào?",
    "Tỷ giá đô la Mỹ hôm nay là bao nhiêu?",
    "Công thức nấu phở bò gồm những gì?",
    "Ai vô địch World Cup năm 2022?",
    "Cách cài đặt Python trên macOS?",
    "Giá cổ phiếu Apple hôm nay là bao nhiêu?",
    "Lịch thi đấu bóng đá tuần này?",
]


def short_title(title: str) -> str:
    """'Dieu le cong ty 2026' -> as is; keeps the document recognisable in the question."""
    return re.sub(r"\s+", " ", title).strip()


def article_questions(store, source_type: str, group: str, per_doc: int, limit: int, rng: random.Random):
    by_article = defaultdict(set)
    titles = {}
    for row in store.query_raw(ARTICLE_CHUNKS, source_type=source_type):
        heading = unicodedata.normalize("NFC", str(row["path"][-1])).strip()
        m = ARTICLE.match(heading)
        if not m:
            continue
        article, name = m.group(1), m.group(2).strip().rstrip(".")
        words = name.split()
        if not CLEAN_TITLE.match(name) or not 2 <= len(words) <= 12:
            continue                                 # OCR noise, or a sentence rather than a title
        if re.search(r"\b(này|kể từ|kế từ|được|phải)\b", name, re.I):
            continue                                 # clause cut into the heading line
        key = (row["doc_id"], article, name)
        by_article[key].add(row["chunk_id"])
        titles[row["doc_id"]] = short_title(row["title"])
    per_document = defaultdict(list)
    for key in sorted(by_article):
        per_document[key[0]].append(key)
    picked = []
    for doc_id in sorted(per_document):
        keys = per_document[doc_id]
        rng.shuffle(keys)
        picked += keys[:per_doc]
    rng.shuffle(picked)
    out = []
    for doc_id, article, name in picked[:limit]:
        out.append({
            "question": f"Theo {titles[doc_id]}, Điều {article} ({name}) quy định những gì?",
            "ground_truth": f"Nội dung Điều {article}. {name} của {titles[doc_id]}.",
            "category": "article",
            "group": group,
            "difficulty": "medium",
            "gold_chunk_ids": sorted(by_article[(doc_id, article, name)]),
            "answer_facts": [],
        })
    return out


def web_questions(store, limit: int):
    seen = {}
    for row in store.query_raw(WEB_CHUNKS):
        for m in DATE.finditer(row["text"] or ""):
            date, event = m.group(1), m.group(2).strip()
            seen.setdefault(date, {"chunks": set(), "event": event, "title": short_title(row["title"])})
            seen[date]["chunks"].add(row["chunk_id"])
    out = []
    for date in sorted(seen, key=lambda d: (d.split("/")[-1], d)):
        item = seen[date]
        out.append({
            "question": f"Theo trang \"{item['title']}\", sự kiện nào diễn ra vào {date}?",
            "ground_truth": f"{date}: {item['event']}",
            "category": "time",
            "group": "kb2_web",
            "difficulty": "medium",
            "gold_chunk_ids": sorted(item["chunks"]),
            "answer_facts": [date],
        })
    return out[:limit]


def attribute_questions(store):
    phrasing = {"Vốn điều lệ": "Vốn điều lệ hiện nay của công ty là bao nhiêu?",
                "Mệnh giá cổ phần": "Mệnh giá mỗi cổ phần của công ty là bao nhiêu?"}
    out = []
    for row in store.query_raw(ACCEPTED_CLAIMS):
        if row["attribute"] not in phrasing:
            continue
        value = f"{int(row['value']):,}".replace(",", ".")
        out.append({
            "question": phrasing[row["attribute"]],
            "ground_truth": f"{row['attribute']}: {value} đồng",
            "category": "count",
            "group": "thuoc_tinh",
            "difficulty": "hard",
            "gold_chunk_ids": sorted(row["chunks"]),
            "answer_facts": [value],
        })
    return out


def main() -> None:
    rng = random.Random(SEED)
    store = get_store()
    store.query_raw = lambda query, **params: store._run(query, **params)  # noqa: E731 - ad-hoc reads

    base = json.loads(BASE.read_text(encoding="utf-8"))
    for item in base:
        item["group"] = "out_of_scope" if item["category"] == "out_of_scope" else "goc_26_cau"

    generated = (
        article_questions(store, "upload", "dieu_khoan_upload", per_doc=10, limit=40, rng=rng)
        + article_questions(store, "pdf", "dieu_khoan_kb1", per_doc=5, limit=35, rng=rng)
        + web_questions(store, limit=15)
        + attribute_questions(store)
        + [{"question": q, "ground_truth": "", "category": "out_of_scope", "group": "out_of_scope",
            "difficulty": "easy", "gold_chunk_ids": [], "answer_facts": []} for q in EXTRA_OUT_OF_SCOPE]
    )
    for index, item in enumerate(generated, start=1):
        item["id"] = f"g{index:03d}"
    questions = base + generated
    OUT.write_text(json.dumps(questions, ensure_ascii=False, indent=1), encoding="utf-8")
    counts = defaultdict(int)
    for item in questions:
        counts[item["group"]] += 1
    print(f"wrote {OUT} ({len(questions)} questions):", dict(counts))


if __name__ == "__main__":
    main()
