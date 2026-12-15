# Yêu cầu phi chức năng (NFR)

Mỗi yêu cầu có mục tiêu, cách đo và số đo hiện tại. Số đo lấy từ `ai_audit_logs`,
cổng chất lượng và các lần chạy E2E ghi trong ADR. Cập nhật 2026-12-12.

## 1. Chất lượng câu trả lời

| Mã | Yêu cầu | Mục tiêu | Cách đo | Hiện tại |
|---|---|---|---|---|
| Q1 | Câu có trong tài liệu được trả lời và trích đúng đoạn | ≥ 90 % tổng; ≥ 95 % câu theo Điều | `scripts/26_quality_gate.py` (100 câu, sàn theo nhóm `quality_gate.json`) | 95/100 (2026-12-12, đáp án theo văn bản hiện hành); điều khoản upload 30/30, KB1 20/20, web 15/15 |
| Q2 | Câu ngoài phạm vi bị từ chối thay vì bịa | ≥ 80 % | nhóm `out_of_scope` | 12/13 |
| Q3 | Mọi câu trả lời có trích dẫn tới tài liệu, mục, trang | 100 % câu trả lời (không tính từ chối) | `chat_messages.status = ANSWERED` ⇒ có `chat_citations` | đạt theo thiết kế (ANSWERED chỉ khi có trích dẫn) |
| Q4 | Tài liệu chưa duyệt / đã ngừng hiệu lực không được trích | 0 lần | E2E ADR 0003 | đạt |
| Q5 | Tài liệu không phải PDF trích tới đúng mục | ≥ 90 % pilot | E2E ADR 0006 | 14/14 |

## 2. Hiệu năng

| Mã | Yêu cầu | Mục tiêu | Cách đo | Hiện tại |
|---|---|---|---|---|
| P1 | Độ trễ câu hỏi (không trúng đệm) | trung vị ≤ 5 s, p95 ≤ 10 s | `ai_audit_logs.latency_ms`, trang Giám sát AI | **chưa đạt**: 12/12 trung vị 5.7 s, p95 12.0 s (26 câu viết tay hỏi liên tiếp, LLM miễn phí; không LLM trung bình 1.75 s). 28/11: 3.6 s / 5.8 s (21 câu). Chi tiết `evaluation/2026-12-12.md` |
| P2 | Câu hỏi lặp lại | ≤ 0.2 s | E2E ADR 0007 | 0.02 s |
| P3 | Nạp tài liệu | PDF 50 trang OCR ≤ 5 phút; DOCX/MD ≤ 30 s | trạng thái phiên bản | DOCX 22 đoạn, MD 5–25 đoạn: vài giây |
| P4 | Giới hạn đầu vào | câu hỏi ≤ 2 000 ký tự; tệp ≤ 25 MB | kiểm tra tại backend và ai-service | đạt |

## 3. Bảo mật và quyền riêng tư

| Mã | Yêu cầu | Kiểm soát |
|---|---|---|
| S1 | Người dùng chỉ thấy tài liệu vai trò mình được đọc | lọc `allowed_roles` ở truy xuất; vai trò do backend đặt (ADR 0002) |
| S2 | Tài liệu mật không rời hệ thống | chính sách nhà cung cấp theo độ mật (ADR 0004) |
| S3 | Chống chèn lệnh qua câu hỏi và tài liệu | rào `<tai_lieu>`, cờ, kiểm chứng (ADR 0002) |
| S4 | Dữ liệu cá nhân trong log được che | `PiiMasker` cho audit và đề xuất (ADR 0005, 0008) |
| S5 | Lịch sử có thời hạn lưu | 365 ngày, xoá tự động; người dùng tự xoá được (ADR 0005) |
| S6 | Giới hạn tần suất | 30 câu/phút/người (`app.ai-rate-limit-per-minute`) |
| S7 | Tệp tải lên không chạy mã | kiểm tra byte đầu; HTML hiển thị trong khung sandbox, CSP `sandbox`, `nosniff` (ADR 0006) |

## 4. Vận hành

| Mã | Yêu cầu | Hiện tại |
|---|---|---|
| O1 | Khởi động lại không mất dữ liệu | volume PostgreSQL, Qdrant, Neo4j, uploads |
| O2 | Lỗi Redis không làm sập trợ lý | rate limit và bộ đệm tự tắt |
| O3 | Một nhà cung cấp LLM lỗi không làm sập trợ lý | chuỗi dự phòng 9 mô hình; không có LLM ⇒ trả lời trích nguyên văn |
| O4 | Quan sát được | trang Giám sát AI: từ chối, độ trễ, lỗi, cờ, đánh giá, câu chưa trả lời, tài liệu được trích nhiều, bộ đệm |
| O5 | Phát hành có cổng | CI + cổng chất lượng + quy trình hoàn tác (`release-process.md`) |
| O6 | Tính sẵn sàng | một máy, không HA — chấp nhận cho phạm vi thí điểm; xem `architecture.md` §6 |
| O7 | Một service dừng không kéo theo các service khác | ngắt mạch ở gateway và ở lời gọi ai-service; đo 11/12: sau 5 lần lỗi, lời báo lỗi trả về trong 0,03 s thay vì tới 5 s (ADR 0019) |
| O8 | Lần theo một yêu cầu | mã trace trong mọi dòng log, qua cả HTTP và RabbitMQ; Jaeger khi bật profile `tracing` |

## 5. Khả năng bảo trì

- Kiểm thử: ba bộ test của ai-service, backend và frontend chạy ở mỗi pull request (`release-process.md`).
- Quyết định kiến trúc ghi trong ADR; thay đổi ontology qua review mã (`00_ontology.cypher`).
- Kết quả đánh giá của luận văn được giữ nguyên; lần chạy mới ghi tệp có hậu tố ngày (`25_eval_by_group.py --tag`).
