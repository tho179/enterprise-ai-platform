-- Các câu SQL để xem dữ liệu của EAKWP (PostgreSQL). Mỗi service có database riêng:
--   identity_db (người dùng), document_db (tài liệu, đoạn, nạp), assistant_db (hỏi đáp,
--   nhật ký AI), workplace_db (nghỉ phép, yêu cầu IT), work_db (công việc, đánh giá).
-- Chạy cả file bằng psql (các dòng \connect tự chuyển database):
--   docker compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d identity_db' < docs/engineering/sql/xem_du_lieu.sql
-- Trong pgAdmin, mở Query Tool trên database ghi ở đầu mỗi phần.
-- Tất cả chỉ ĐỌC dữ liệu (SELECT). Đừng sửa/xóa trực tiếp: PostgreSQL, Qdrant và
-- Neo4j dùng chung chunk_id, thay đổi tài liệu phải đi qua giao diện web.

-- =====================================================================
-- 0. TỔNG QUAN
-- =====================================================================

-- 0.1 Số dòng của các bảng chính, theo database
\connect identity_db
SELECT 'users' AS bang, count(*) FROM users
UNION ALL SELECT 'departments', count(*) FROM departments;
\connect document_db
SELECT 'documents' AS bang, count(*) FROM documents
UNION ALL SELECT 'document_versions', count(*) FROM document_versions
UNION ALL SELECT 'document_chunks', count(*) FROM document_chunks
UNION ALL SELECT 'ingestion_tasks', count(*) FROM ingestion_tasks;
\connect assistant_db
SELECT 'ai_audit_logs' AS bang, count(*) FROM ai_audit_logs
UNION ALL SELECT 'chat_sessions', count(*) FROM chat_sessions
UNION ALL SELECT 'chat_messages', count(*) FROM chat_messages
UNION ALL SELECT 'chat_citations', count(*) FROM chat_citations
UNION ALL SELECT 'qa_suggestions', count(*) FROM qa_suggestions;
\connect workplace_db
SELECT 'leave_requests' AS bang, count(*) FROM leave_requests
UNION ALL SELECT 'it_tickets', count(*) FROM it_tickets
UNION ALL SELECT 'notifications', count(*) FROM notifications;
\connect work_db
SELECT 'work_tasks' AS bang, count(*) FROM work_tasks
UNION ALL SELECT 'time_entries', count(*) FROM time_entries
UNION ALL SELECT 'evaluations', count(*) FROM evaluations;

-- 0.2 Các lần nâng cấp lược đồ của một service (Flyway); chạy trên database của service đó
SELECT version, description, installed_on, success
FROM flyway_schema_history ORDER BY installed_rank;

-- =====================================================================
-- 1. NGƯỜI DÙNG
-- =====================================================================
\connect identity_db

-- 1.1 Danh sách tài khoản (không lấy cột password: đó là chuỗi băm BCrypt)
SELECT email, full_name, role, active, created_at
FROM users ORDER BY role, email;

-- 1.2 Số người theo vai trò
SELECT role, count(*) AS so_nguoi, count(*) FILTER (WHERE NOT active) AS bi_khoa
FROM users GROUP BY role ORDER BY role;

-- =====================================================================
-- 2. TÀI LIỆU VÀ NHÃN QUẢN TRỊ
-- =====================================================================
\connect document_db

-- 2.1 Tất cả tài liệu với nhãn, vòng đời và phiên bản hiện hành
SELECT d.document_code, d.title, d.category,
       d.authority, d.domain, d.sensitivity, d.allowed_roles,
       d.lifecycle_status, d.owner_email, d.next_review_date,
       v.version_number AS phien_ban_hien_hanh, v.page_count, v.chunk_count
FROM documents d
LEFT JOIN document_versions v ON v.document_id = d.id AND v.is_current
ORDER BY d.created_at DESC;

-- 2.2 Số tài liệu theo nhãn (đây là cơ sở của 6 tab hỏi đáp)
SELECT authority, domain, count(*) AS so_tai_lieu
FROM documents
WHERE lifecycle_status = 'ACTIVE'
GROUP BY authority, domain ORDER BY authority, domain;

-- 2.3 Tài liệu đến hạn rà soát trong 60 ngày tới
SELECT document_code, title, owner_email, next_review_date
FROM documents
WHERE next_review_date <= current_date + 60
ORDER BY next_review_date;

-- =====================================================================
-- 3. PHIÊN BẢN VÀ DUYỆT BỐN MẮT
-- =====================================================================

-- 3.1 Lịch sử phiên bản của một tài liệu (đổi mã tài liệu ở dòng WHERE)
SELECT v.version_number, v.is_current, v.status, v.review_status,
       v.created_by, v.created_at, v.reviewed_by, v.reviewed_at, v.review_note,
       v.page_count, v.chunk_count, v.file_name, left(v.file_hash, 12) AS hash
FROM document_versions v
JOIN documents d ON d.id = v.document_id
WHERE d.document_code = 'LUAT-DN-2020'
ORDER BY v.version_number;

-- 3.2 Phiên bản đang chờ duyệt (hàng đợi trên trang "Duyệt tài liệu")
SELECT d.document_code, d.title, v.version_number, v.created_by, v.created_at, v.chunk_count
FROM document_versions v
JOIN documents d ON d.id = v.document_id
WHERE v.review_status = 'PENDING_REVIEW'
ORDER BY v.created_at;

-- 3.3 Ai đã duyệt phiên bản do ai tải lên (kiểm tra người duyệt khác người tải)
SELECT d.document_code, v.version_number, v.created_by AS nguoi_tai_len,
       v.reviewed_by AS nguoi_duyet, v.review_status,
       (v.created_by = v.reviewed_by) AS tu_duyet
FROM document_versions v
JOIN documents d ON d.id = v.document_id
WHERE v.reviewed_by IS NOT NULL
ORDER BY v.reviewed_at DESC;

-- 3.4 Phiên bản bị lỗi khi nạp
SELECT d.document_code, v.version_number, v.status, v.error_message, v.created_at
FROM document_versions v
JOIN documents d ON d.id = v.document_id
WHERE v.status = 'FAILED';

-- =====================================================================
-- 4. ĐOẠN TÀI LIỆU (CHUNK)
-- =====================================================================

-- 4.1 Các đoạn của phiên bản hiện hành của một tài liệu
SELECT c.chunk_index, c.page_start, c.page_end, c.section_path,
       left(regexp_replace(c.content, '\s+', ' ', 'g'), 150) AS noi_dung
FROM document_chunks c
JOIN document_versions v ON v.id = c.version_id AND v.is_current
JOIN documents d ON d.id = v.document_id
WHERE d.document_code = 'BLLD-2019'
ORDER BY c.chunk_index
LIMIT 50;

-- 4.2 Tìm một cụm từ trong toàn bộ đoạn đang dùng
SELECT d.document_code, c.chunk_id, c.page_start, c.section_path,
       left(regexp_replace(c.content, '\s+', ' ', 'g'), 200) AS noi_dung
FROM document_chunks c
JOIN document_versions v ON v.id = c.version_id AND v.is_current
JOIN documents d ON d.id = v.document_id
WHERE c.content ILIKE '%thời giờ làm việc%'
LIMIT 20;

-- 4.3 Xem đúng một đoạn theo chunk_id (chunk_id này cũng là khóa ở Qdrant, Neo4j)
SELECT d.document_code, d.title, c.page_start, c.page_end, c.section_path, c.content
FROM document_chunks c
JOIN documents d ON d.id = c.document_id
WHERE c.chunk_id = 'doc-b71cd74e-af0c-42a8-8761-11a92288bd06-v1-c30';

-- 4.4 Số đoạn và số trang theo tài liệu (phiên bản hiện hành)
SELECT d.document_code, v.page_count, count(c.*) AS so_doan, max(c.page_end) AS trang_cuoi_co_doan
FROM documents d
JOIN document_versions v ON v.document_id = d.id AND v.is_current
LEFT JOIN document_chunks c ON c.version_id = v.id
GROUP BY d.document_code, v.page_count
ORDER BY so_doan DESC;

-- =====================================================================
-- 5. NHIỆM VỤ NẠP TÀI LIỆU
-- =====================================================================

-- 5.1 Các nhiệm vụ nạp gần nhất và bước đang dừng
SELECT t.id AS task_id, d.document_code, t.status, t.step, t.chunk_count, t.message, t.updated_at
FROM ingestion_tasks t
JOIN documents d ON d.id = t.document_id
ORDER BY t.updated_at DESC
LIMIT 30;

-- =====================================================================
-- 6. NHẬT KÝ AI (KIỂM TOÁN)
-- =====================================================================
\connect assistant_db

-- 6.1 Các lượt hỏi gần nhất (câu hỏi đã được che email, số điện thoại, CCCD)
SELECT created_at, user_email, user_role, action, status, model_used,
       result_count, latency_ms, guardrail_flags, left(query_text, 100) AS cau_hoi
FROM ai_audit_logs
ORDER BY created_at DESC
LIMIT 50;

-- 6.2 Thống kê theo ngày: số câu, tỷ lệ lỗi, độ trễ trung vị và p95
SELECT created_at::date AS ngay,
       count(*) AS so_luot,
       count(*) FILTER (WHERE status = 'ERROR') AS loi,
       count(*) FILTER (WHERE status = 'RATE_LIMITED') AS bi_chan,
       count(*) FILTER (WHERE model_used LIKE 'cache:%') AS tu_bo_dem,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms) AS trung_vi_ms,
       percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_ms
FROM ai_audit_logs
WHERE action = 'CHAT'
GROUP BY 1 ORDER BY 1 DESC;

-- 6.3 Mô hình LLM nào đã trả lời bao nhiêu lần
SELECT coalesce(model_used, '(không có)') AS mo_hinh, count(*) AS so_lan
FROM ai_audit_logs WHERE action = 'CHAT'
GROUP BY 1 ORDER BY 2 DESC;

-- 6.4 Lượt bị đánh cờ an toàn (chèn lệnh, chính sách LLM)
SELECT created_at, user_email, guardrail_flags, left(query_text, 100) AS cau_hoi
FROM ai_audit_logs
WHERE guardrail_flags IS NOT NULL
ORDER BY created_at DESC;

-- =====================================================================
-- 7. LỊCH SỬ HỘI THOẠI
-- =====================================================================

-- 7.1 Các cuộc trò chuyện và tab của chúng
SELECT s.user_email, s.scope AS tab, s.title, s.created_at, s.updated_at,
       count(m.*) AS so_tin_nhan
FROM chat_sessions s
LEFT JOIN chat_messages m ON m.session_id = s.id
GROUP BY s.id
ORDER BY s.updated_at DESC
LIMIT 30;

-- 7.2 Câu hỏi, câu trả lời và đánh giá 👍/👎
SELECT m.created_at, s.user_email, s.scope AS tab, m.status, m.model_used, m.verified,
       m.feedback, m.latency_ms,
       left(m.question, 80) AS cau_hoi, left(m.answer, 120) AS cau_tra_loi
FROM chat_messages m
JOIN chat_sessions s ON s.id = m.session_id
ORDER BY m.created_at DESC
LIMIT 30;

-- 7.3 Các đoạn được trích dẫn trong một câu trả lời (thay id tin nhắn)
SELECT c.citation_index, c.title, c.pages, c.section_path, c.authority, c.source_type,
       left(c.snippet, 150) AS doan_trich
FROM chat_citations c
WHERE c.message_id = (SELECT id FROM chat_messages ORDER BY created_at DESC LIMIT 1)
ORDER BY c.citation_index;

-- 7.4 Tài liệu được trích dẫn nhiều nhất
SELECT title, authority, count(*) AS so_lan_trich
FROM chat_citations
GROUP BY title, authority
ORDER BY so_lan_trich DESC
LIMIT 15;

-- 7.5 Câu hỏi bị từ chối (gợi ý tài liệu cần bổ sung)
SELECT left(question, 120) AS cau_hoi, count(*) AS so_lan
FROM chat_messages
WHERE status = 'REFUSED'
GROUP BY 1 ORDER BY 2 DESC
LIMIT 20;

-- =====================================================================
-- 8. ĐỀ XUẤT CÂU HỎI KIỂM THỬ (VÒNG PHẢN HỒI)
-- =====================================================================

-- 8.1 Câu trả lời được 👍 chờ duyệt / đã nhận / đã loại
SELECT status, created_at, reviewed_by, reviewed_at,
       left(question, 100) AS cau_hoi, document_titles, chunk_ids
FROM qa_suggestions
ORDER BY created_at DESC;
