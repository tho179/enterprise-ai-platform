# Đánh giá tác động xử lý dữ liệu cá nhân (DPIA) — bản nháp

> Bản nháp kỹ thuật để pháp chế hoàn thiện theo mẫu và thủ tục của Luật 91/2025/QH15
> và văn bản hướng dẫn. Các mục đánh dấu ☐ cần người có thẩm quyền điền/ký.
> Cập nhật 2026-12-12.

## 1. Mô tả hoạt động xử lý

| Mục | Nội dung |
|---|---|
| Tên hệ thống | Enterprise AI Platform — trợ lý tri thức nội bộ |
| Bên kiểm soát dữ liệu | ☐ (pháp nhân công ty) |
| Người phụ trách | ☐ |
| Mục đích | Trả lời câu hỏi của nhân viên dựa trên tài liệu nội bộ đã duyệt, có trích dẫn; lưu lịch hội thoại để người dùng xem lại; giám sát chất lượng và an toàn của trợ lý; quản lý nghỉ phép, yêu cầu IT, công việc, giờ làm và đánh giá định kỳ |
| Chủ thể dữ liệu | Nhân viên, quản lý, nhân viên IT, quản trị viên sử dụng hệ thống; người được nhắc tới trong câu hỏi hoặc trong tài liệu |
| Căn cứ xử lý | ☐ (pháp chế xác định: hợp đồng lao động / sự đồng ý / lợi ích hợp pháp…) |

## 2. Dữ liệu xử lý

| Dữ liệu | Nguồn | Lưu ở | Thời hạn | Ai truy cập |
|---|---|---|---|---|
| Email, họ tên, chức danh, phòng ban, vai trò | Tài khoản | identity_db `users`; bản sao `user_directory` ở workplace_db và work_db | Theo hợp đồng lao động | Quản trị |
| Câu hỏi, câu trả lời, trích dẫn | Người dùng / trợ lý | `chat_messages`, `chat_citations` | 365 ngày, người dùng tự xoá được | Chỉ chủ hội thoại |
| Log lời gọi AI (câu hỏi đã che PII) | Backend | `ai_audit_logs` | ☐ (chưa có thời hạn tự xoá) | Quản trị |
| Đề xuất câu kiểm thử (đã che PII) | 👍 của người dùng | `qa_suggestions` | Xoá theo hội thoại; bản đã nhận được xuất ra bộ kiểm thử | Quản lý, quản trị |
| Đánh giá 👍/👎 và ghi chú | Người dùng | `chat_messages` | Theo hội thoại | Chủ hội thoại; thống kê tổng hợp cho quản trị |
| Dữ liệu cá nhân trong tài liệu nội bộ | Tài liệu tải lên | PostgreSQL, Qdrant, Neo4j, tệp gốc | Theo vòng đời tài liệu | Theo `allowed_roles` |
| Đơn nghỉ (ngày, lý do), yêu cầu IT | Nhân viên | workplace_db; work_db giữ ngày nghỉ và thời gian xử lý ticket | ☐ | Chủ đơn, quản lý trực tiếp; IT với ticket |
| Công việc, giờ làm | Nhân viên, quản lý | work_db `work_tasks`, `time_entries` | ☐ | Chính nhân viên, quản lý trực tiếp, trưởng phòng, quản trị |
| Điểm, nhận xét đánh giá, số liệu tại lúc chấm | Nhân viên, quản lý | work_db `evaluations` | ☐ | Chính nhân viên, quản lý trực tiếp, trưởng phòng, quản trị |
| Câu hỏi + đoạn trích gửi LLM | Trợ lý | Nhà cung cấp LLM (nước ngoài) | Theo điều khoản nhà cung cấp ☐ | Nhà cung cấp |
| Phần đầu tệp đang tải lên gửi LLM | Người tải tài liệu | Nhà cung cấp LLM theo mức nhạy cảm | Theo điều khoản nhà cung cấp ☐ | Nhà cung cấp |

## 3. Luồng dữ liệu ra ngoài

- Mỗi câu hỏi (sau kiểm tra) và tối đa 5 đoạn trích được phép gửi tới nhà cung cấp
  LLM đầu tiên khả dụng trong chuỗi; tài liệu có độ mật `mat` chỉ dùng mô hình cục bộ (ADR 0004).
- Câu hỏi có thể chứa dữ liệu cá nhân do người dùng tự nhập; **chưa** che PII trước khi gửi LLM.
- Nội dung ticket chỉ gửi AI bên ngoài khi nhân viên IT bấm gửi; email, số điện thoại, số định
  danh, địa chỉ IP, tên máy và mật khẩu được che, người gửi xem lại bản đã che trước (ADR 0017).
- Khi tải tài liệu, tối đa 6.000 ký tự đầu của tệp được gửi cho LLM để gợi ý các trường, sau khi
  người tải đã chọn mức nhạy cảm; che như ticket. Tệp `mat` không gửi ra ngoài; tên tệp không gửi;
  tên người trong văn bản **chưa** được che (ADR 0022).
- Công việc, giờ làm và đánh giá không rời hệ thống.

## 4. Đánh giá rủi ro

| # | Rủi ro với chủ thể dữ liệu | Khả năng | Mức độ | Biện pháp hiện có | Biện pháp đề xuất |
|---|---|---|---|---|---|
| D1 | Dữ liệu cá nhân trong câu hỏi gửi ra nước ngoài | Trung bình | Cao | Chính sách nhà cung cấp theo độ mật tài liệu | Che PII trong câu hỏi trước khi gọi LLM; hướng dẫn người dùng không nhập dữ liệu cá nhân; DPA với nhà cung cấp |
| D2 | Người khác đọc lịch sử hội thoại | Thấp | Trung bình | Chỉ chủ sở hữu; quản trị thấy bản che | — |
| D3 | Dữ liệu cá nhân trong tài liệu lộ cho vai trò không được phép | Thấp | Cao | `allowed_roles`, duyệt 4 mắt, nhãn độ mật | Rà soát nhãn khi duyệt |
| D4 | Log audit giữ quá lâu | Trung bình | Thấp | Che PII | Thời hạn tự xoá cho `ai_audit_logs` |
| D5 | Câu trả lời sai về quyền lợi của nhân viên | Trung bình | Trung bình | Trích dẫn bắt buộc, từ chối khi thiếu căn cứ, kiểm chứng | Thông báo cố định "đối chiếu tài liệu gốc trước khi áp dụng" |
| D6 | Tên người không được che trong đề xuất | Trung bình | Thấp | Người duyệt loại đề xuất còn định danh | Bộ nhận diện tên riêng |
| D7 | Số liệu công việc bị dùng như điểm số hoặc để theo dõi ngoài mục đích | Trung bình | Cao | Công thức hiển thị cùng số liệu; người quản lý chấm; không dùng lịch sử hỏi đáp, thời gian đăng nhập; nhân viên xem được dữ liệu của mình và phản hồi (ADR 0018) | Thông báo mục đích cho nhân viên trước khi dùng; quy định thời hạn lưu |

## 5. Kết luận và phê duyệt

- Rủi ro còn lại sau biện pháp đề xuất: ☐
- Ý kiến của người phụ trách bảo vệ dữ liệu: ☐
- Phê duyệt: ☐ (họ tên, chức vụ, ngày)
