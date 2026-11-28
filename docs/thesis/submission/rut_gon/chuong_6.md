# CHƯƠNG 6. KẾT QUẢ TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG

## 6.1. Môi trường triển khai và dữ liệu

Hệ thống chạy bằng Docker Compose trên một máy cá nhân (Windows 10, Docker Desktop, CPU, không GPU); bảy container ở Bảng 2.4 khởi động bằng `docker compose up -d` (Ollama tùy chọn, không bật khi đo). Dữ liệu là dữ liệu thật của đồ án tại ngày 28/11/2026:

| Thành phần | Quy mô |
| :--- | :--- |
| Tài liệu tải lên qua giao diện (đã duyệt) | 15: quy chế, chính sách, thỏa ước lao động, hướng dẫn IT (DOCX, Markdown), sổ tay tham khảo, tài liệu marketing và luật bảo vệ người tiêu dùng |
| KB hợp nhất trong Neo4j | 60 tài liệu (52 đang dùng), 1.995 đoạn, 2.723 nút, 10.188 cạnh (Bảng 4.7) |
| Qdrant | Vector 384 chiều của các đoạn tài liệu tải lên |
| Tài khoản | Tài khoản mẫu bốn vai trò do `DemoDataInitializer` tạo |
| LLM | Chuỗi `LLM_CHAIN` (mục 5.7); trong ảnh chụp ngày 28/11 model trả lời là `qwen/qwen3.8-27b` qua Groq |

*Bảng 6.1. Môi trường và dữ liệu khi chụp và đo.*

Mọi màn hình được chụp tự động bằng Playwright trên chính các container (`tools/capture_ui.cjs`, `tools/capture_ui_v2.cjs`), nên chụp lại được khi hệ thống thay đổi. Giao diện có một thanh điều hướng chia nhóm *Làm việc*, *Quản trị*, *Tiện ích*; mục quản trị chỉ hiện theo vai trò; chân thanh hiện trạng thái dịch vụ AI.

## 6.2. Kết quả chạy các chức năng

### 6.2.1. Đăng nhập và quản lý tài liệu

![Màn hình đăng nhập](assets/ui/01_dang_nhap.png)

*Hình 6.1. Đăng nhập; mỗi vai trò được đưa tới trang chủ riêng.*

![Kho tài liệu](assets/ui/02_kho_tai_lieu.png)

*Hình 6.2. Kho tài liệu: loại, quyền truy cập, phiên bản và trạng thái lập chỉ mục.*

![Tải lên tài liệu](assets/ui/03_tai_len.png)

*Hình 6.3. Tải lên tài liệu mới (PDF, DOCX, XLSX, Markdown, HTML, TXT); sau khi được duyệt (Hình 5.1), tài liệu được nhúng và đồng bộ sang Qdrant, Neo4j.*

Chi tiết một tài liệu với nhãn, người phụ trách và vòng đời ở Hình 5.2.

### 6.2.2. Hỏi đáp có trích dẫn

![Hỏi đáp có trích dẫn](assets/ui/07_hoi_dap_trich_dan.png)

*Hình 6.4. "Hội đồng Quản trị gồm bao nhiêu thành viên?": câu trả lời có số thứ tự nguồn, danh sách trích dẫn bên phải và vết xử lý của tác tử.*

![Xem nguồn trên PDF](assets/ui/08_xem_nguon_pdf.png)

*Hình 6.5. Bấm một trích dẫn mở đúng trang PDF gốc, đoạn dẫn chứng tô vàng theo tọa độ OCR.*

Hỏi theo tab IT và tab Tham khảo bên ngoài, với cách trình bày và cảnh báo riêng của từng tab, ở Hình 5.3 và 5.4.

### 6.2.3. Tác tử trả lời từ cơ sở tri thức

![Tác tử trả lời vốn điều lệ](assets/ui/09_tac_tu_von_dieu_le.png)

*Hình 6.6. "Vốn điều lệ hiện nay của công ty là bao nhiêu?": luật R3 nhận ra câu hỏi thuộc tính một giá trị, đọc giá trị đã giải quyết mâu thuẫn trong KB (`kb-attribute`, không qua LLM) và liệt kê các giá trị cũ đã bị thay thế.*

![Trả lời từ trang web KB2](assets/ui/11_tra_loi_kb2.png)

*Hình 6.7. "Ngày 10/6/2015 công ty đổi tên thành gì?" của một nhân viên: đáp án chỉ có trên trang web "Giới thiệu chung" của KB2; tác tử thử vector rồi truy xuất lai (R7 → R8 → R2).*

![Trích dẫn trang web](assets/ui/12_trich_dan_web.png)

*Hình 6.8. Trích dẫn từ KB2 ghi nguồn "KB2 · Web" và mở trang gốc bằng liên kết.*

### 6.2.4. Từ chối khi không đủ căn cứ

![Từ chối câu hỏi ngoài phạm vi](assets/ui/10_tu_choi.png)

*Hình 6.9. Câu hỏi ngoài phạm vi bị từ chối, không trích dẫn; vết xử lý R7 → R8 → R9.*

### 6.2.5. Tìm kiếm và quản trị

![Tìm kiếm ngữ nghĩa](assets/ui/04_tim_kiem.png)

*Hình 6.10. Tìm kiếm ngữ nghĩa trên kho tài liệu.*

![Quản lý người dùng](assets/ui/05_nguoi_dung.png)

*Hình 6.11. Quản lý người dùng và vai trò (chỉ quản trị viên).*

Hàng đợi duyệt tài liệu, hàng đợi đề xuất câu hỏi kiểm thử và trang giám sát AI ở Hình 5.1, 5.5 và 5.6.

## 6.3. Đánh giá đầu–cuối

### 6.3.1. Bộ câu hỏi và cách chấm

| Bộ | Số câu | Nội dung | Script |
| :--- | ---: | :--- | :--- |
| `eval_questions_kb.json` | 100 | 26 câu gốc gán nhãn thủ công (18 có đáp án, 8 ngoài phạm vi) và 74 câu sinh từ cấu trúc KB: 30 điều khoản tài liệu upload, 20 điều khoản PDF KB1, 15 mốc thời gian web KB2, 2 thuộc tính, 7 ngoài phạm vi | `25_eval_by_group.py`, `26_quality_gate.py` |
| `eval_questions_tabs.json` | 28 | 14 câu thí điểm DOCX/Markdown (IT, nhân sự), 10 câu marketing, 4 câu luật người tiêu dùng | `30_eval_scopes.py` |

*Bảng 6.2. Hai bộ đánh giá.*

Một câu **đạt** khi câu trả lời trích đúng đoạn vàng và chứa đủ dữ kiện bắt buộc, hoặc — với câu ngoài phạm vi — khi hệ thống từ chối. Mọi lần đo chạy **không LLM** (trả trích đoạn nguyên văn) để kết quả không phụ thuộc cách diễn đạt và hạn mức của LLM; vì vậy chúng đo truy xuất, tác tử và chính sách bằng chứng. `26_quality_gate.py` so tỷ lệ đạt từng nhóm với **ngưỡng sàn** trong `quality_gate.json` và trả mã thoát 1 nếu có nhóm dưới sàn, dùng để chặn phát hành (`docs/engineering/release-process.md`).

### 6.3.2. Kết quả trên bộ 100 câu

So sánh bốn cấu hình có/không có KB theo nhóm câu hỏi đã trình bày ở Bảng 4.20. Chỉ số đầy đủ của cấu hình đang triển khai (tác tử):

| Chỉ số | Giá trị |
| :--- | ---: |
| Tỷ lệ đạt | **93/100** |
| MRR (85 câu có nhãn) | 0,885 |
| Recall@1 / @3 / @5 / @10 | 0,859 / 0,906 / 0,929 / 0,941 |
| Trích dẫn trúng đoạn vàng | 95,2% |
| Độ phủ dữ kiện của câu trả lời | 91,4% |
| Từ chối đúng câu ngoài phạm vi | 80,0% (12/15) |
| Từ chối nhầm câu có đáp án | 1,2% (1/85) |
| Thời gian trung bình mỗi câu (không LLM) | 0,78 s |

*Bảng 6.3. Tác tử trên bộ 100 câu (28/11/2026, `kb_agent_ctxoff.json`).*

| Nhóm | Đạt | Tỷ lệ | Ngưỡng sàn |
| :--- | ---: | ---: | ---: |
| Điều khoản PDF KB1 | 20/20 | 1,00 | 0,95 |
| Điều khoản tài liệu upload | 30/30 | 1,00 | 0,95 |
| 26 câu gốc (có đáp án) | 14/18 | 0,78 | 0,70 |
| Mốc thời gian web KB2 | 15/15 | 1,00 | 0,90 |
| Ngoài phạm vi | 12/15 | 0,80 | 0,80 |
| Thuộc tính một giá trị | 2/2 | 1,00 | 1,00 |
| **Toàn bộ** | **93/100** | **0,93** | 0,90 |

*Bảng 6.4. Cổng chất lượng: mọi nhóm đạt ngưỡng sàn (`QUALITY GATE PASSED`).*

### 6.3.3. Theo tab hỏi đáp

Với mỗi tab, câu hỏi được gửi kèm đúng bộ lọc mà backend đặt cho tab đó (bản sao của `ChatScope.java`). Ba chỉ số: **toàn vẹn** (mọi trích dẫn nằm trong tab, yêu cầu 100%), **trích đúng** (câu có đoạn vàng thuộc tab trích được đoạn đó), **từ chối** (15 câu ngoài phạm vi hỏi trong tab bị từ chối).

| Tab | Trích dẫn nằm trong tab | Câu có đáp án trong tab: trích đúng | Câu ngoài phạm vi: từ chối |
| :--- | :--- | ---: | ---: |
| Quy chế – Quy định | 100% (79 trích dẫn) | 65/70 (93%) | 12/15 (80%) |
| Nhân sự | 100% (23) | 22/22 (100%) | 15/15 (100%) |
| IT | 100% (13) | 11/12 (92%) | 15/15 (100%) |
| Marketing – Kinh doanh | 100% (20) | 13/14 (93%) | 15/15 (100%) |
| Tham khảo bên ngoài | 100% (50) | 42/43 (98%) | 15/15 (100%) |

*Bảng 6.5. Đánh giá theo tab (28/11/2026). Tab Chung trùng với Bảng 6.3.*

Không trích dẫn nào ra ngoài tab, nên bộ lọc tab là ràng buộc cứng chứ không phải gợi ý. Trong bốn tab hẹp, câu ngoài phạm vi bị từ chối 100%: tập ứng viên nhỏ hơn nên đoạn "gần chủ đề" ít hơn. Tab Quy chế giữ 3 câu trả lời nhầm giống tab Chung vì các câu đó hỏi đúng chủ đề quy chế.

### 6.3.4. Độ trễ

| Phép đo | Trung vị | p95 | Nguồn |
| :--- | ---: | ---: | :--- |
| Không LLM, bộ 100 câu | 0,78 s (trung bình) | — | `kb_agent_ctxoff.json` |
| Có LLM, người dùng thật, ngày 28/11 (21 câu) | 3,6 s | 5,8 s | `ai_audit_logs.latency_ms` |
| Có LLM, 23–26/11, trước khi đổi thứ tự chuỗi LLM | — | khoảng 180 s | `ai_audit_logs.latency_ms` |

*Bảng 6.6. Độ trễ. Yêu cầu phi chức năng P1: trung vị ≤ 5 s, p95 ≤ 10 s (`docs/engineering/nfr.md`).*

Gần như toàn bộ thời gian là chờ LLM: truy xuất, chấm lại và tác tử tốn dưới 1 s. Độ trễ đuôi trước 27/11 đến từ các model đầu chuỗi hết hạn mức và phải chờ hết thời gian mới chuyển model sau; đặt model có hạn mức lớn lên đầu chuỗi và giới hạn tổng thời gian cho cả chuỗi (`budget_s`) đưa p95 về 5,8 s. Đo trên CPU cá nhân nên chỉ dùng để so sánh tương đối.

### 6.3.5. Phân tích bảy câu chưa đạt

| Câu | Nhóm | Lỗi | Nguyên nhân |
| :--- | :--- | :--- | :--- |
| q003 "Số lượng thành viên Ban Kiểm soát …" | Ngoài phạm vi | Trả lời nhầm | Công ty không có Ban Kiểm soát; đoạn Điều 32 "Ủy ban Kiểm toán có từ 02 thành viên trở lên" đúng dạng `count` và vượt cổng |
| q004 "Nghị quyết ĐHĐCĐ thông qua khi đạt tỷ lệ …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 36 (Tổng Giám đốc) có "nghị quyết … thông qua" và "1% tổng giá trị tài sản" nên khớp dạng `ratio` |
| q009 "Cổ tức phải thanh toán trong thời hạn …" | Ngoài phạm vi | Trả lời nhầm | Đoạn Điều 23 "trong thời hạn hai mươi bốn giờ kể từ ngày cuộc họp ĐHĐCĐ kết thúc" (công bố biên bản) khớp dạng `time` |
| q013 "Công ty có thể mua lại cổ phần …" | Câu gốc | Trích sai đoạn | Đoạn vàng đứng hạng 1 nhưng cửa sổ được chọn là khoản 8 Điều 5 ("Công ty có thể mua cổ phần do chính Công ty đã phát hành…"): đúng chủ đề, thiếu dữ kiện "không quá 10%" |
| q014 "Nhân viên có được chia sẻ mật khẩu …" | Câu gốc | Trích sai đoạn | Khoảng cách từ vựng: tài liệu viết "bí mật chứng thực", E5-Small không nối được hai cách nói |
| q017 "Quy trình xử lý vụ việc gây rối …" | Câu gốc | Từ chối nhầm | Đoạn đúng ở hạng ≤ 10 nhưng điểm cross-encoder dưới cổng |
| q020 "Quy định về bảo mật và quản lý mật khẩu …" | Câu gốc | Trích sai đoạn | Cùng nguyên nhân với q014 |

*Bảng 6.7. Các câu chưa đạt và nguyên nhân.*

Ba câu ngoài phạm vi đều là câu **gần chủ đề**: đoạn được chọn đúng dạng thông tin (số lượng, tỷ lệ, thời hạn) và cùng từ vựng quản trị công ty, nhưng nói về một đối tượng khác với câu hỏi. Đây là giới hạn của cổng dựa trên điểm tương đồng; hướng khắc phục là cho bộ kiểm định LLM quyết định "tài liệu có trả lời đúng câu này không" thay vì chỉ "câu trả lời có dựa trên tài liệu không". Hai câu q014, q020 cần mở rộng truy vấn bằng tên gọi khác trong bản thể ("mật khẩu" ↔ "bí mật chứng thực") hoặc mô hình nhúng lớn hơn.

### 6.3.6. Tiến trình qua các lần đo

| Ngày | Bộ câu | Tác tử đạt | Thay đổi chính trước lần đo |
| :--- | :--- | ---: | :--- |
| 15/11/2026 | 26 câu gốc | 73,1% | Tác tử luật, truy xuất lai, cổng −6,0 |
| 23/11/2026 | 100 câu | 66% | Thêm 74 câu cần KB; KB viết bằng Cypher; RAG dùng toàn bộ KB |
| 28/11/2026 | 100 câu | **93%** | Chỉ mục toàn văn gấp dấu và chỉ mục vector trong Neo4j; dạng câu trả lời và cổng theo cấu trúc; sửa dấu OCR; chỉ dùng tài liệu đã duyệt |

*Bảng 6.8. Tỷ lệ đạt của tác tử qua các lần đo.*

Bộ 100 câu giữ nguyên nội dung giữa hai lần đo cuối; 12 id đoạn vàng được gán lại theo nội dung vì lập chỉ mục lại làm chỉ số đoạn lùi một, không câu nào được thêm, bớt hay sửa đáp án.

### 6.3.7. Kiểm thử phần mềm

| Thành phần | Công cụ | Số ca | Kết quả |
| :--- | :--- | ---: | :--- |
| backend | JUnit 5, Spring Boot Test, MockMvc | 131 | Đạt |
| ai-service | pytest | 318 | Đạt |
| frontend | Vitest, Testing Library | 47 | Đạt |
| Toàn hệ thống | `26_quality_gate.py`, `30_eval_scopes.py` | 100 + 128 lượt theo tab | Đạt ngưỡng sàn, toàn vẹn tab 100% |

*Bảng 6.9. Kiểm thử tự động (28/11/2026).*

GitHub Actions chạy kiểm thử đơn vị của ba thành phần ở mỗi lần đẩy mã; cổng chất lượng cần cả hệ thống đang chạy với dữ liệu đã lập chỉ mục nên chạy trước mỗi lần phát hành.

## 6.4. KẾT LUẬN

Hệ thống chạy đầu–cuối trên dữ liệu thật: tài liệu sáu định dạng được duyệt rồi mới vào trợ lý; câu trả lời có trích dẫn mở tới đúng vùng trên tệp gốc; dữ kiện nhiều phiên bản được trả lời từ giá trị đã giải quyết mâu thuẫn; đáp án chỉ có trên web KB2 vẫn tìm được; câu ngoài phạm vi bị từ chối có kiểm soát. Trên 100 câu, tác tử đạt 93%, mọi nhóm qua ngưỡng sàn; theo tab, 100% trích dẫn nằm trong tab. Hạn chế còn lại là câu hỏi gần chủ đề (từ chối đúng 80% ở tab Chung) và khoảng cách từ vựng của mô hình nhúng nhỏ; bộ đánh giá do nhóm tự gán nhãn và chưa có lượt đo đầy đủ với LLM.

<!-- PAGEBREAK -->

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Kết quả đạt được

Đồ án xây dựng EAKWP, hệ thống quản lý tri thức doanh nghiệp hỏi đáp có trích dẫn trên tài liệu nội bộ tiếng Việt, gồm bảy dịch vụ chạy bằng Docker Compose. Đối chiếu với mục tiêu:

| Mục tiêu | Kết quả | Bằng chứng |
| :--- | :--- | :--- |
| Phân tích, thiết kế hệ thống microservice | 5 module, 28 chức năng lõi và 9 chức năng bổ sung; use case, kịch bản, tuần tự, hoạt động, trạng thái; lớp phân tích BCE → lớp thiết kế → mã nguồn; 14 bảng PostgreSQL, Qdrant, Redis, Neo4j | Chương 2 (40 hình), Chương 5 |
| Chọn mô hình học sâu bằng thực nghiệm | 4 mô hình nhúng trên 321 đoạn, 18 câu; E5-Small kết hợp cross-encoder; giữ dấu khi nhúng | Chương 3 |
| Cơ sở tri thức đồ thị và GraphRAG | KB 3 tầng viết bằng Cypher (10 tệp), 60 tài liệu từ PDF, web, upload; 7 vấn đề tích hợp xử lý bằng luật trong KB; precision trích xuất 0,976; RAG nối KB bằng mã chỉ rõ | Chương 4 |
| Tác tử hỏi đáp và vận hành | 9 luật tác tử trong KB; so sánh với học tăng cường; duyệt trước khi nạp (tự duyệt có ghi vết), nhãn, chính sách LLM theo độ mật, 6 tab, lịch sử, bộ đệm, giám sát, vòng phản hồi | Chương 5 |
| Kiểm chứng | 93/100 câu, 100% toàn vẹn tab, p95 5,8 s; 496 ca kiểm thử tự động | Chương 6 |

*Bảng KL.1. Đối chiếu mục tiêu và kết quả.*

Ba đóng góp chính:

1. **Tri thức và luật là dữ liệu, không phải mã.** Bản thể, 9 luật suy diễn, 9 luật tác tử nằm trong Neo4j và được truy vấn bằng Cypher; đổi luật đổi kết luận mà không sửa dòng mã nào, và mỗi kết luận ghi lại luật đã đưa ra nó.
2. **Câu trả lời có căn cứ hoặc không có câu trả lời.** Chỉ tài liệu đã được người khác duyệt mới làm căn cứ; mỗi đoạn phải đúng dạng thông tin câu hỏi cần và qua cổng điểm; quy định nội bộ đứng trước tài liệu tham khảo; tài liệu mật không rời máy chủ.
3. **Đo trước khi tin.** Mọi quyết định thiết kế quan trọng có số đo đi kèm, kể cả các thử nghiệm bị loại: bỏ dấu khi nhúng, học tăng cường thay luật, ghép đường dẫn mục vào vector.

## Hạn chế

- Bộ đánh giá do nhóm tự gán nhãn, chưa có người gán thứ hai; 74/100 câu sinh theo mẫu dễ hơn câu tự nhiên; chưa có lượt đo đầy đủ chất lượng câu trả lời của LLM.
- Từ chối đúng câu ngoài phạm vi ở tab Chung mới đạt 80%; mô hình nhúng nhỏ chưa nối được một số cặp đồng nghĩa chuyên ngành.
- Mô hình dùng nguyên trọng số có sẵn, chưa tinh chỉnh trên dữ liệu doanh nghiệp.
- Mỗi dịch vụ chạy một bản sao; tác vụ nạp chưa có hàng đợi bền.
- Tài liệu marketing nội bộ thật chưa có; tab Marketing đang dùng tài liệu tham khảo công khai.

## Hướng phát triển

1. **Dữ liệu đánh giá từ người dùng thật:** dùng vòng phản hồi có người duyệt (mục 5.4.4) để tăng bộ câu kiểm thử, rồi tinh chỉnh mô hình nhúng bằng InfoNCE trên các cặp đã duyệt và học chính sách tác tử từ dữ liệu đó.
2. **Kiểm định theo câu hỏi:** bộ kiểm định LLM quyết định tài liệu có trả lời đúng câu hỏi không, để từ chối câu gần chủ đề; mở rộng truy vấn bằng tên gọi khác của bản thể.
3. **Mở rộng ngang:** hàng đợi bền cho tác vụ nạp, kho tệp dùng chung, nhiều bản sao backend và ai-service sau Nginx `least_conn`.
4. **Hệ đa tác tử:** tách tác tử truy xuất, kiểm định, cập nhật KB, giao tiếp qua hàng đợi thông điệp.

<!-- PAGEBREAK -->
