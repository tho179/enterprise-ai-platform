"""Export the whole knowledge base as one Cypher script.

  docker compose exec ai-service python scripts/22_export_kb.py
  docker compose exec ai-service python scripts/22_export_kb.py --out data/kb/kb_export.cypher

The script holds the schema, the ontology (Concept, Alias, Attribute, ...),
the rules (Rule, AgentRule) and all data (Document, Chunk, Entity, Claim and
every inferred relationship). It rebuilds the KB in an empty Neo4j with no
Python at all:

  cypher-shell -u neo4j -p <password> -f kb_export.cypher
  cypher-shell -u neo4j -p <password> -f app/knowledge_graph/cypher/01_schema.cypher   # vector index

Uses apoc.export.cypher.all in stream mode, so nothing is written inside the
Neo4j container.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.knowledge_graph.service import get_store  # noqa: E402

EXPORT = """
CALL apoc.export.cypher.all(null, {
  stream: true,
  format: 'cypher-shell',
  useOptimizations: {type: 'UNWIND_BATCH', unwindBatchSize: 200}
})
YIELD cypherStatements, nodes, relationships
RETURN cypherStatements, nodes, relationships
"""

COUNTS = """
CALL { MATCH (n) RETURN count(n) AS nodes }
CALL { MATCH ()-[r]->() RETURN count(r) AS relationships }
RETURN nodes, relationships
"""

HEADER = """// =====================================================================
// kb_export.cypher - Toàn bộ cơ sở tri thức EAKWP (Neo4j 5 + APOC)
// Sinh bởi scripts/22_export_kb.py. Gồm lược đồ, bản thể, luật và dữ liệu.
// Dựng lại KB trong một Neo4j trống, không cần Python:
//   cypher-shell -u neo4j -p <mật khẩu> -f kb_export.cypher
//   cypher-shell -u neo4j -p <mật khẩu> -f 01_schema.cypher   (chỉ mục vector)
// Số node: {nodes}, số quan hệ: {relationships}
// =====================================================================
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=str(ROOT / "data/kb/kb_export.cypher"))
    args = parser.parse_args()

    store = get_store()
    with store.driver.session(database=store.database) as session:
        rows = [dict(row) for row in session.run(EXPORT)]
        counts = dict(session.run(COUNTS).single())

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(HEADER.format(**counts))
        for row in rows:
            handle.write(row["cypherStatements"])
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB): "
          f"{counts['nodes']} nodes, {counts['relationships']} relationships")


if __name__ == "__main__":
    main()
