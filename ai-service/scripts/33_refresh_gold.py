"""Bring the gold passages of the benchmark up to the documents in force.

    docker compose exec ai-service python scripts/33_refresh_gold.py [--write] [--before FILE]

A gold passage goes stale when its document is replaced (a newer edition), is a
duplicate, or is amended away. This script reads only the knowledge base, never
an answer of the system, and leaves questions without a stale passage alone. For
the others it does two things:

  drop  gold passages that are no longer in force;
  add   passages in force that say the same: at least MIN_SHARED of the 4-word
        runs of the gold passage, and every answer fact of the question. A
        question that names a document only accepts passages of that document,
        or of the edition that replaced it.

Laws and other external references are never added: they say what the State
requires, not what the company decided. Questions left without any gold
passage are listed for review by hand. Without --write nothing is changed.

After documents were read again (scripts/14, scripts/10 --reread) give --before:
a JSON list of {id, text, doc_id, title} saved earlier. A passage id of an upload is its
place in the document, so the same id may now hold other text. The gold passage
first follows its text to the new place in the same document, whatever the
document is. --moved-only stops there; --questions names another question file.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import document_scope  # noqa: E402
from app.embedding_service import fold_text  # noqa: E402
from app.knowledge_graph.service import get_store  # noqa: E402

QUESTIONS = ROOT / "data/eval/eval_questions_kb.json"
EXTERNAL = "tham_khao_ngoai"
RUN = 4  # words
MIN_RUNS = 12  # a heading alone shares too little text to decide on
MIN_SHARED = 0.5

CHUNKS = """
MATCH (d:Document)-[:HAS_CHUNK]->(c:Chunk)
RETURN c.chunk_id AS id, c.text AS text, d.doc_id AS doc_id, d.title AS title,
       d.authority AS authority,
       coalesce(d.is_current, true) AND d.duplicate_of IS NULL
         AND c.superseded_by IS NULL AS in_force
"""


def runs(text: str) -> set:
    words = re.findall(r"[a-z0-9]+", fold_text(text or ""))
    return {tuple(words[i:i + RUN]) for i in range(len(words) - RUN + 1)}


def same_statement(gold: set, other: set) -> float:
    smaller = min(len(gold), len(other))
    return len(gold & other) / smaller if smaller >= MIN_RUNS else 0.0


def follow(questions: list, before: list, chunks: dict, shingles: dict) -> tuple:
    """Point gold passages at the place their text has after a document was read again."""
    old = {row["id"]: row for row in before}
    documents = {row["doc_id"] for row in chunks.values()}
    moved, lost = 0, []
    for item in questions:
        result = []
        for g in item.get("gold_chunk_ids") or []:
            row = old.get(g)
            if not row or (g in chunks and chunks[g]["text"] == row["text"]):
                result.append(g)
                continue
            wanted = runs(row["text"])
            # A file of the folder gets its id from its text: read again, it keeps only its title.
            same = "doc_id" if row["doc_id"] in documents else "title"
            shared, place = max(
                ((same_statement(wanted, shingles[i]), i) for i, c in chunks.items() if c[same] == row.get(same)),
                default=(0.0, None),
            )
            if shared >= MIN_SHARED:
                result.append(place)
                moved += 1
            else:
                lost.append((item["id"], g))
        if item.get("gold_chunk_ids"):
            item["gold_chunk_ids"] = list(dict.fromkeys(result))
    return moved, lost


def save(questions: list, args) -> int:
    if args.write:
        args.questions.write_text(json.dumps(questions, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Wrote {args.questions}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    parser.add_argument("--moved-only", action="store_true", help="with --before: change nothing else")
    parser.add_argument("--before", type=Path, help="passages before the documents were read again")
    args = parser.parse_args()

    questions = json.loads(args.questions.read_text(encoding="utf-8"))
    chunks = {row["id"]: row for row in get_store()._run(CHUNKS)}
    shingles = {chunk_id: runs(row["text"]) for chunk_id, row in chunks.items()}
    if args.before:
        moved, lost = follow(questions, json.loads(args.before.read_text(encoding="utf-8")), chunks, shingles)
        print(f"{moved} gold passages followed to their new place; not found: {lost or 'none'}")
        if args.moved_only:
            return save(questions, args)
    candidates = [i for i, row in chunks.items() if row["in_force"] and row["authority"] != EXTERNAL]

    changed, review = 0, []
    for item in questions:
        gold = item["gold_chunk_ids"]
        if not gold:
            continue
        facts = [fold_text(str(fact)) for fact in item.get("answer_facts") or []]
        scope = document_scope.resolve(item["question"])
        kept = [g for g in gold if g in chunks and chunks[g]["in_force"]]
        if len(kept) == len(gold):
            continue
        added = []
        for candidate in candidates:
            row = chunks[candidate]
            if candidate in kept or (scope and row["doc_id"] not in scope.document_ids):
                continue
            if not all(fact in fold_text(row["text"]) for fact in facts):
                continue
            shared = max((same_statement(shingles[g], shingles[candidate])
                          for g in gold if g in chunks), default=0.0)
            if shared >= MIN_SHARED:
                added.append((shared, candidate))
        result = sorted(set(kept) | {candidate for _, candidate in added})
        changed += 1
        print(f"{item['id']} {item['group']}: {item['question'][:90]}")
        print(f"    dropped {len(gold) - len(kept)}, kept {len(kept)}, added "
              + (", ".join(f"{chunks[c]['title']} ({s:.2f})" for s, c in sorted(added, reverse=True)) or "none"))
        if result:
            item["gold_chunk_ids"] = result
            for old, new in scope.replaced if scope else []:
                item["ground_truth"] = item["ground_truth"].replace(old, f"{new} (bản thay thế {old})")
        else:
            review.append(item["id"])
    print(f"\n{changed} questions changed; without gold, to review by hand: {review or 'none'}")
    return save(questions, args)


if __name__ == "__main__":
    raise SystemExit(main())
