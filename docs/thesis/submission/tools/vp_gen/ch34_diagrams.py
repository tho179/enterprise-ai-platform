"""Chapter 3-4 diagrams redrawn in Visual Paradigm (same content as the earlier
figures; the L3 row follows the code: graph_search is part of RAG).

    python ch34_diagrams.py <out.xml>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vpgen import Project, Shape  # noqa: E402

p = Project()


def activity(name):
    d = p.diagram(name, "ActivityDiagram")
    N = {}

    def node(key, kind, label, x, y, w=240, h=50, cap=None):
        N[key] = d.add(Shape(p.el(kind, label), x, y, w, h, caption=cap))
        return N[key]

    def flow(a, b, label="", pts=None, label_xy=None):
        d.connect(p.rel("ControlFlow", N[a].el, N[b].el, label), N[a], N[b], points=pts, label_xy=label_xy)

    return d, N, node, flow


# H3.1 Bi-encoder: one shared encoder for the query and the passage ---------------
d, N, node, flow = activity("H3_1_bi_encoder")
node("q", "ActivityAction", "Câu hỏi (query)", 10, 40, 180)
node("p", "ActivityAction", "Đoạn văn (passage)", 10, 260, 180)
node("tq", "ActivityAction", "Tách token (câu hỏi)", 250, 40, 200)
node("tp", "ActivityAction", "Tách token (đoạn văn)", 250, 260, 200)
node("enc", "ActivityAction", "Transformer encoder dùng chung (self-attention + FFN)", 510, 140, 300, 70)
node("pq", "ActivityAction", "Pooling mean + L2 → e_q", 870, 40, 220)
node("pp", "ActivityAction", "Pooling mean + L2 → e_d", 870, 260, 220)
node("cos", "ActivityAction", "Cosine similarity(e_q, e_d)", 1150, 150, 230)
flow("q", "tq")
flow("p", "tp")
flow("tq", "enc", "mã hóa")
flow("tp", "enc", "mã hóa")
flow("enc", "pq")
flow("enc", "pp")
flow("pq", "cos")
flow("pp", "cos")

# H4.1 Five knowledge layers (as Table 4.2) ------------------------------------------
d = p.diagram("H4_1_nam_lop_tri_thuc", "ClassDiagram")
layers = [
    "L4 Thủ tục: chọn bằng chứng, trích dẫn, từ chối | Chính sách trả lời và tác tử",
    "L3 Quan hệ: thực thể, quan hệ, dữ kiện, bản thể, luật | Neo4j (KB1, KB2, KB)",
    "L2 Ngữ nghĩa: đoạn và vector 384 chiều | Qdrant, Chunk.embedding trong Neo4j",
    "L1 Cấu trúc: chương, điều, khoản, trang | section_path, page_start, page_end",
    "L0 Bản gốc: tệp, hash, phiên bản | Kho tệp, PostgreSQL",
]
L = [d.add(Shape(p.el("Class", t), 10, 10 + i * 100, 640, 50)) for i, t in enumerate(layers)]
for upper, lower in zip(L, L[1:]):
    d.connect(p.rel("Dependency", upper.el, lower.el), upper, lower)

# H4.2 Pipeline from a document to citable passages: the six tiers of Table 4.3 -------
d, N, node, flow = activity("H4_2_pipeline_xay_kb")
stages = [("in", "Thu nhận: PDF (OCR trang quét), DOCX, XLSX, MD, HTML, TXT"),
          ("st", "Phân tích cấu trúc: Phần, Chương, Mục, Điều"),
          ("ch", "Phân đoạn theo cấu trúc (≤ 1.200 ký tự)"),
          ("me", "Làm giàu metadata: phiên bản, trang, quyền, nhãn"),
          ("em", "Nhúng vector (Multilingual-E5-Small, 384 chiều)"),
          ("ix", "Lập chỉ mục: Qdrant và nút Chunk trong Neo4j")]
node("start", "InitialNode", "", 165, 10, 20, 20, cap=(195, 10, 10, 10))
for i, (k, t) in enumerate(stages):
    row, col = divmod(i, 3)
    x = 10 + (col if row == 0 else 2 - col) * 380
    node(k, "ActivityAction", t, x, 70 + row * 140, 340, 60)
node("end", "ActivityFinalNode", "", 168, 360, 24, 24, cap=(198, 362, 10, 10))
flow("start", "in")
for (a_, _), (b_, _) in zip(stages, stages[1:]):
    flow(a_, b_)
flow("ix", "end")

# H4.3 Hybrid retrieval and evidence selection: the five steps of section 4.4 ---------
d, N, node, flow = activity("H4_4_truy_xuat_lai")
node("start", "InitialNode", "", 10, 98, 20, 20, cap=(40, 98, 10, 10))
node("emb", "ActivityAction", "Nhúng câu hỏi (E5-Small, 384 chiều)", 70, 80, 260, 56)
node("qd", "ActivityAction", "Qdrant: ứng viên vector (lọc quyền, nhãn, tab)", 400, 10, 320, 56)
node("gr", "ActivityAction", "Neo4j: ứng viên đồ thị (thực thể, toàn văn, cạnh)", 400, 150, 320, 56)
node("rrf", "ActivityAction", "Trộn hai danh sách bằng RRF", 790, 80, 250, 56)
node("ce", "ActivityAction", "Chấm lại 10 ứng viên (cross-encoder)", 1110, 80, 270, 56)
node("win", "ActivityAction", "Cắt cửa sổ 1–4 câu, kiểm tra dạng câu trả lời", 1080, 290, 330, 56)
node("gate", "ActivityAction", "Cổng điểm bằng chứng", 790, 290, 230, 56)
node("dec", "DecisionNode", "", 660, 298, 40, 40, cap=(710, 298, 10, 10))
node("ref", "ActivityAction", "Từ chối: chưa đủ căn cứ", 300, 290, 250, 56)
node("gen", "ActivityAction", "LLM sinh câu trả lời và kiểm định (không có LLM: trích nguyên văn)", 470, 420, 420, 56)
node("ans", "ActivityAction", "Trả lời kèm trích dẫn", 555, 540, 250, 56)
node("end1", "ActivityFinalNode", "", 668, 650, 24, 24, cap=(698, 652, 10, 10))
node("end2", "ActivityFinalNode", "", 413, 420, 24, 24, cap=(443, 422, 10, 10))
for a_, b_ in [("start", "emb"), ("emb", "qd"), ("emb", "gr"), ("qd", "rrf"), ("gr", "rrf"), ("rrf", "ce"),
               ("ce", "win"), ("win", "gate"), ("gate", "dec"), ("gen", "ans"), ("ans", "end1"), ("ref", "end2")]:
    flow(a_, b_)
flow("dec", "gen", "[qua cổng]")
flow("dec", "ref", "[không qua cổng]")

# H4.2b KB1, KB2 and the merged KB (sizes as Table 4.7; edges named after the code:
# extract.build_pdf_record / build_link_record, service.sync_ingest_chunks, the MERGED_INTO
# edge of 03_merge_and_resolve.cypher). Added last so the ids of the diagrams above stay put.
d = p.diagram("H4_2_kien_truc_kb", "ComponentDiagram")
C = {}
for key, label, x, y, w, h in [
        ("pdf", "35 tệp PDF nội bộ", 10, 10, 180, 60), ("web", "10 trang web công khai", 10, 160, 180, 60),
        ("up", "15 tài liệu tải lên", 10, 310, 180, 60), ("kb1", "KB1 (35 tài liệu, 1.313 đoạn)", 350, 10, 220, 60),
        ("kb2", "KB2 (10 tài liệu, 31 đoạn)", 350, 160, 220, 60),
        ("qd", "Qdrant (vector tài liệu tải lên)", 350, 310, 220, 60),
        ("kb", "KB hợp nhất trên Neo4j (60 tài liệu, 1.995 đoạn)", 720, 150, 280, 80),
        ("rag", "RAG Service", 740, 310, 240, 60)]:
    C[key] = d.add(Shape(p.el("Component", label), x, y, w, h))
for a_, b_, label in [("pdf", "kb1", "build_pdf_record"), ("web", "kb2", "build_link_record"),
                      ("kb1", "kb", "MERGED_INTO"), ("kb2", "kb", "MERGED_INTO"),
                      ("up", "kb", "sync_ingest_chunks"), ("up", "qd", "embed + upsert"),
                      ("qd", "rag", "vector"), ("kb", "rag", "đồ thị")]:
    d.connect(p.rel("Dependency", C[a_].el, C[b_].el, label), C[a_], C[b_])

if __name__ == "__main__":
    Path(sys.argv[1]).write_text(p.xml(), encoding="utf-8")
    print("diagrams:", [x.name for x in p.diagrams])
