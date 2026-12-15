# Đánh giá lại sau đợt hoàn thiện (2026-11-28)

Chạy lại ablation `scripts/25_eval_by_group.py --tag 20261128` trên cùng bộ 100 câu
(`ai-service/data/eval/eval_questions_kb.json`), **không dùng LLM** (câu trả lời
trích nguyên văn), để so sánh truy xuất và chính sách bằng chứng. Kết quả cũ
(`data/eval/results/kb_ablation.md`, số liệu đang trích trong luận văn) được giữ nguyên;
kết quả mới ở `kb_ablation_20261128.md` và `kb_<cấu hình>_20261128.json`.

## 1. Tổng hợp

| Cấu hình | R@5 trước | Pass trước | R@5 sau | Pass sau | Từ chối đúng (sau) | Từ chối nhầm (sau) | Độ trễ TB (sau) |
|---|---|---|---|---|---|---|---|
| flat_rag (chỉ Qdrant) | 0.53 | 0.56 | 0.54 | 0.57 | 0.87 | 0.46 | 0.90 s |
| graph_rag (chỉ Neo4j) | 0.69 | 0.58 | 0.92 | 0.86 | 0.87 | 0.02 | 0.81 s |
| hybrid_rag (RRF) | 0.55 | 0.64 | 0.96 | 0.86 | 0.87 | 0.02 | 0.55 s |
| agent (dựa luật) | 0.53 | 0.66 | 0.94 | **0.93** | 0.80 | 0.01 | 0.71 s |

Pass = trích đúng đoạn gold và đủ dữ kiện, hoặc từ chối đúng với câu ngoài phạm vi.

## 2. Theo nhóm câu hỏi (R@5 / Pass, sau)

| Nhóm | n | flat_rag | graph_rag | hybrid_rag | agent |
|---|---|---|---|---|---|
| goc_26_cau | 18 | 0.83 / 0.72 | 0.67 / 0.39 | 0.94 / 0.39 | 0.89 / 0.78 |
| dieu_khoan_upload | 30 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| dieu_khoan_kb1 | 20 | 0.00 / 0.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| kb2_web | 15 | 0.00 / 0.00 | 0.93 / 1.00 | 0.93 / 1.00 | 0.93 / 1.00 |
| thuoc_tinh | 2 | 0.50 / 0.50 | 1.00 / 0.50 | 0.50 / 0.50 | 0.00 / 1.00 |
| out_of_scope | 15 | – / 0.87 | – / 0.87 | – / 0.87 | – / 0.80 |
| overall | 100 | 0.54 / 0.57 | 0.92 / 0.86 | 0.96 / 0.86 | 0.94 / 0.93 |

## 3. Nguyên nhân thay đổi

1. **Truy xuất toàn KB (commit 785bb54):** chỉ mục toàn văn có gấp dấu và chỉ mục
   vector cho chunk trong Neo4j; mở rộng tập ứng viên khi lọc theo tài liệu; nhận
   diện tên tài liệu trong câu hỏi. KB1 (PDF) và KB2 (web) từ gần 0 lên 1.00/0.93 R@5.
2. **Chính sách bằng chứng:** cửa sổ quanh mốc ngày, số Điều đọc được cả lỗi OCR
   (l/i → 1), đơn vị thời gian đúng câu hỏi, chấp nhận đoạn gồm từ tiếng Việt ngắn khi
   trùng ≥ 2 cụm hai âm tiết.
3. **Sửa dấu sau OCR (commit f802c44):** 705/1750 chunk KB, 3284 từ ("cô đông" → "cổ đông").
4. **Agent:** pass cao nhất (0.93) vì chọn chế độ theo câu hỏi; đổi lại từ chối đúng
   thấp hơn (0.80) — 3 câu ngoài phạm vi (q003, q004, q009) vẫn được trả lời từ tài
   liệu gần chủ đề.

## 4. Lưu ý về tính so sánh

- Bộ câu hỏi giữ nguyên nội dung; **10 id gold** của tài liệu "Quy chế hoạt động HĐQT"
  được gán lại theo nội dung sau khi lập chỉ mục lại làm chỉ số chunk lùi 1 (chi tiết
  trong commit f802c44). Không câu hỏi nào được thêm, bớt hay sửa đáp án.
- Kho tri thức lúc chạy có thêm 4 tài liệu thí điểm (1 DOCX hướng dẫn chữ ký số,
  3 trang sổ tay Basecamp) và 1 PDF NIST CSF thêm khi kiểm thử; chúng không là gold
  của câu nào.
- Cổng chất lượng (agent, không LLM, `scripts/26_quality_gate.py`): 93/100, khớp cột agent ở trên.
- Thí điểm tài liệu không phải PDF (ADR 0006): 14/14 câu trích đúng tài liệu và mục.
