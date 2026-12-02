# Đối chiếu tuân thủ (bản nháp kỹ thuật)

> Bản nháp do nhóm kỹ thuật lập để bộ phận pháp chế và bảo mật rà soát. Tài liệu
> **không** phải ý kiến pháp lý; điều khoản cụ thể và nghĩa vụ áp dụng phải được
> pháp chế xác nhận trước khi đưa vào vận hành chính thức. Cập nhật 2026-11-28.

## 1. Khung tham chiếu

| Khung | Phạm vi liên quan |
|---|---|
| Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 (hiệu lực 01/01/2026) | Xử lý dữ liệu cá nhân trong câu hỏi, lịch sử, log; chuyển dữ liệu ra nước ngoài (LLM nước ngoài); quyền của chủ thể dữ liệu |
| Luật Trí tuệ nhân tạo số 134/2025/QH15 (hiệu lực 01/03/2026) | Phân loại rủi ro hệ thống AI, minh bạch với người dùng, giám sát của con người |
| ISO/IEC 42001:2023 | Hệ thống quản lý AI: chính sách, vai trò, đánh giá tác động, vòng đời, giám sát |
| ISO/IEC 27001:2022 | Kiểm soát an toàn thông tin (truy cập, log, mật mã, nhà cung cấp, phát triển an toàn) |
| NIST AI RMF 1.0 | Govern – Map – Measure – Manage |
| OWASP Top 10 for LLM Applications 2025 | Xem `threat-model.md` §3 |

## 2. Dữ liệu cá nhân (Luật 91/2025/QH15)

| Nghĩa vụ (diễn giải kỹ thuật) | Hiện trạng | Bằng chứng | Còn thiếu |
|---|---|---|---|
| Xác định mục đích, loại dữ liệu xử lý | Câu hỏi, câu trả lời, email/vai trò người dùng, log AI | `dpia.md` §2 | Pháp chế phê duyệt mục đích |
| Thông báo cho chủ thể dữ liệu | Tooltip 👍 nêu việc dùng ẩn danh | ChatPage (ADR 0008) | Thông báo xử lý dữ liệu đầy đủ khi đăng nhập lần đầu |
| Tối thiểu hoá, giới hạn lưu trữ | Ngữ cảnh 2 lượt; lịch sử 365 ngày tự xoá; PII che trong audit và đề xuất | ADR 0005, 0008 | Rà soát thời hạn 365 ngày với chính sách lưu trữ của công ty |
| Quyền xoá của chủ thể | Người dùng xoá từng hoặc mọi hội thoại; đề xuất xoá theo (cascade) | `/api/chat/sessions` DELETE; V9 | Quy trình xử lý yêu cầu xoá dữ liệu trong log audit |
| Kiểm soát truy cập | Chỉ chủ hội thoại đọc; quản trị chỉ thấy bản đã che | ADR 0005 | — |
| Chuyển dữ liệu ra nước ngoài | Đoạn trích + câu hỏi gửi tới LLM ở nước ngoài (Groq, Gemini, OpenRouter, DeepSeek, Anthropic) | ADR 0004: tài liệu `mat` chỉ dùng LLM cục bộ | **Hồ sơ đánh giá tác động chuyển dữ liệu ra nước ngoài**; danh sách nhà cung cấp được phép và điều khoản xử lý dữ liệu (DPA) của từng nhà cung cấp |
| Đánh giá tác động xử lý dữ liệu | Bản nháp | `dpia.md` | Pháp chế hoàn thiện, ký |

## 3. Trí tuệ nhân tạo (Luật 134/2025/QH15)

| Yêu cầu (diễn giải kỹ thuật) | Hiện trạng | Còn thiếu |
|---|---|---|
| Phân loại mức rủi ro hệ thống | Đề xuất: trợ lý tra cứu nội bộ, không ra quyết định về con người → nhóm rủi ro thấp/trung bình (cần pháp chế xác nhận) | Văn bản phân loại có phê duyệt |
| Minh bạch: người dùng biết đang dùng AI | Giao diện "Trợ lý AI", câu trả lời ghi mô hình và trích dẫn | Câu thông báo cố định "Nội dung do AI tạo, đối chiếu với tài liệu gốc" |
| Giám sát của con người | Duyệt 4 mắt tài liệu; đề xuất từ người dùng có người duyệt; giám sát AI; từ chối khi thiếu căn cứ | Phân công người chịu trách nhiệm hệ thống AI |
| Ghi nhận và truy vết | Audit mọi lời gọi; vết agent; trích dẫn kèm phiên bản tài liệu | — |
| Quản lý sự cố AI | — | Quy trình báo cáo và xử lý câu trả lời sai gây hậu quả |

## 4. ISO/IEC 42001 và NIST AI RMF

| Chức năng NIST / điều khoản 42001 | Thực hiện trong hệ thống |
|---|---|
| Govern / Lãnh đạo, chính sách | ADR 0001–0008; quy trình phát hành; chính sách nhà cung cấp LLM |
| Map / Bối cảnh, đánh giá tác động | `architecture.md`, `threat-model.md`, `dpia.md` |
| Measure / Đo lường | Benchmark 100 câu + cổng chất lượng theo nhóm; giám sát AI (từ chối, độ trễ, cờ, đánh giá); câu hỏi từ người dùng đã duyệt |
| Manage / Xử lý rủi ro | Rủi ro còn lại có chủ sở hữu (`threat-model.md` §4); hoàn tác phát hành; ngừng hiệu lực tài liệu |
| Vòng đời dữ liệu | Duyệt, nhãn, ngừng hiệu lực tài liệu (ADR 0003); sửa OCR có lưu bản gốc (`text_raw`) |
| Nhà cung cấp bên thứ ba | Danh sách nhà cung cấp theo độ mật (ADR 0004) — cần DPA |

## 5. ISO/IEC 27001 (Annex A, chọn lọc)

| Nhóm kiểm soát | Thực hiện |
|---|---|
| Kiểm soát truy cập | RBAC 4 vai trò; ma trận quyền có test; khoá tài khoản |
| Ghi log và giám sát | `ai_audit_logs`, giám sát AI |
| Mật mã | Khoá bí mật qua `.env`/Docker secrets; **thiếu TLS** khi triển khai thật |
| Phát triển an toàn | CI, test, cổng chất lượng, ADR, review |
| Quan hệ nhà cung cấp | Chính sách LLM theo độ mật; **thiếu DPA** |
| Quản lý lỗ hổng | Ghim phiên bản; **thiếu quét phụ thuộc tự động** |

## 6. Việc cần ký duyệt trước khi vận hành chính thức

1. Pháp chế: phân loại rủi ro AI; hồ sơ chuyển dữ liệu ra nước ngoài; DPIA (`dpia.md`); thông báo xử lý dữ liệu cho nhân viên.
2. Bảo mật: chấp nhận rủi ro còn lại R1–R7 hoặc lịch khắc phục.
3. Chủ sở hữu nội dung: danh sách người duyệt tài liệu theo lĩnh vực; mặc định `allowSelfReview = false`.
4. Ban điều hành: danh sách nhà cung cấp LLM được phép cho từng độ mật (mặc định hiện tại trong ADR 0004).
