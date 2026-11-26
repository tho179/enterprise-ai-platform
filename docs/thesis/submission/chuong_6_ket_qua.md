# CHƯƠNG 6. KẾT QUẢ TRIỂN KHAI HỆ THỐNG

## 6.1. Môi trường triển khai

Hệ thống được triển khai bằng Docker Compose trên một máy cá nhân (Windows 10, Docker Desktop, CPU, không dùng GPU). Toàn bộ tám dịch vụ ở Bảng 5.1 khởi động bằng lệnh `docker compose up -d`. Dữ liệu dùng để chụp các màn hình dưới đây là dữ liệu thật của đồ án: 7 tài liệu đã tải lên qua giao diện, KB hợp nhất 52 tài liệu trong Neo4j (7 tài liệu tải lên, 35 PDF của KB1, 10 trang web của KB2). Hỏi đáp dùng toàn bộ KB. Tài khoản đăng nhập là các tài khoản mẫu do `DemoDataInitializer` tạo. Mọi màn hình được chụp tự động bằng script `docs/thesis/submission/tools/capture_ui.cjs` trên chính các container (giao diện qua Nginx ở cổng 3000), nên có thể chụp lại khi hệ thống thay đổi. Câu trả lời trong các hình do chuỗi LLM dự phòng (mục 5.7) sinh từ các đoạn đã qua cổng bằng chứng. Tên mô hình đã thực sự trả lời hiện ngay dưới mỗi câu trả lời; trong các hình là `gemini-3.1-flash-lite`, vì hai model Gemini đứng trước trong chuỗi đã hết hạn mức miễn phí của ngày chụp. Riêng câu hỏi thuộc tính (Hình 6.6) được trả lời thẳng từ KB, không qua LLM, nên dòng này ghi `kb-attribute`.

Giao diện có một thanh điều hướng duy nhất, chia nhóm *Làm việc* và *Quản trị*, có số đếm tài liệu. Mục quản trị chỉ hiện với vai trò quản trị viên. Ở chân thanh có trạng thái của dịch vụ AI. Trên máy tính bảng và điện thoại, thanh này thu vào thành ngăn kéo mở bằng nút ☰.

## 6.2. Đăng nhập và phân quyền

![Màn hình đăng nhập](assets/ui/01_dang_nhap.png)

*Hình 6.1. Màn hình đăng nhập. Mỗi vai trò (quản trị, quản lý, nhân viên, hỗ trợ IT) được đưa tới trang chủ riêng sau khi đăng nhập.*

## 6.3. Quản lý tài liệu

![Kho tài liệu](assets/ui/02_kho_tai_lieu.png)

*Hình 6.2. Kho tài liệu: danh sách tài liệu, loại, quyền truy cập, phiên bản và trạng thái lập chỉ mục.*

![Tải lên tài liệu](assets/ui/03_tai_len.png)

*Hình 6.3. Tải lên tài liệu mới. Sau khi tải lên, backend tự trích xuất, phân đoạn, nhúng và đồng bộ sang Qdrant và Neo4j (mục 5.3.3).*

## 6.4. Hỏi đáp có trích dẫn

![Hỏi đáp có trích dẫn](assets/ui/07_hoi_dap_trich_dan.png)

*Hình 6.4. Câu hỏi "Hội đồng Quản trị gồm bao nhiêu thành viên?": câu trả lời kèm số thứ tự nguồn, danh sách trích dẫn bên phải và vết xử lý của tác tử bên dưới câu trả lời.*

![Xem nguồn trên PDF](assets/ui/08_xem_nguon_pdf.png)

*Hình 6.5. Bấm vào một trích dẫn mở đúng trang PDF gốc, đoạn dẫn chứng được tô vàng theo tọa độ OCR.*

## 6.5. Tác tử trả lời từ cơ sở tri thức

![Tác tử trả lời vốn điều lệ](assets/ui/09_tac_tu_von_dieu_le.png)

*Hình 6.6. Câu hỏi "Vốn điều lệ hiện nay của công ty là bao nhiêu?". Tác tử nhận ra đây là câu hỏi về thuộc tính một giá trị (luật R3), đọc giá trị đã được giải quyết mâu thuẫn trong KB và trích dẫn cả các giá trị cũ đã bị thay thế.*

Câu hỏi dưới đây do một tài khoản nhân viên đặt. Đáp án không có trong tài liệu tải lên nào mà chỉ có trên một trang web công khai của KB2. Vector search trên tài liệu tải lên không tìm được bằng chứng, nên tác tử thử lại bằng truy xuất lai (luật R7 → R8). Đường đồ thị tìm thấy đoạn của trang web qua mốc thời gian "10/6/2015" (mục 4.16.3).

![Trả lời từ trang web KB2](assets/ui/11_tra_loi_kb2.png)

*Hình 6.7. Câu hỏi "Ngày 10/6/2015 công ty đổi tên thành gì?" của một nhân viên được trả lời từ trang web "Giới thiệu chung" của KB2.*

![Trích dẫn trang web](assets/ui/12_trich_dan_web.png)

*Hình 6.8. Trích dẫn từ KB2 ghi rõ nguồn "KB2 · Web" và mở trang web gốc bằng liên kết; trích dẫn từ tài liệu tải lên vẫn mở PDF có tô vàng (Hình 6.5).*

## 6.6. Từ chối khi không đủ căn cứ

![Từ chối câu hỏi ngoài phạm vi](assets/ui/10_tu_choi.png)

*Hình 6.9. Câu hỏi ngoài phạm vi tài liệu nội bộ bị từ chối, không có trích dẫn. Vết xử lý cho thấy tác tử đã thử vector rồi thử lại bằng truy xuất lai trước khi từ chối (luật R7 → R8 → R9).*

## 6.7. Tìm kiếm và quản trị

![Tìm kiếm ngữ nghĩa](assets/ui/04_tim_kiem.png)

*Hình 6.10. Tìm kiếm ngữ nghĩa trên kho tài liệu.*

![Quản lý người dùng](assets/ui/05_nguoi_dung.png)

*Hình 6.11. Quản lý người dùng và vai trò (chỉ quản trị viên).*

## 6.8. KẾT LUẬN

Các màn hình trên cho thấy hệ thống chạy được đầu–cuối trên dữ liệu thật: tài liệu tải lên được lập chỉ mục; câu hỏi được trả lời kèm trích dẫn mở được tới đúng vùng trên PDF gốc; câu hỏi về dữ kiện có nhiều phiên bản được trả lời từ giá trị đã giải quyết mâu thuẫn trong KB; câu hỏi mà chỉ trang web công khai của KB2 có đáp án vẫn được trả lời, kèm liên kết tới trang gốc; câu hỏi ngoài phạm vi bị từ chối có kiểm soát. Mỗi câu trả lời hiển thị cách tác tử đã xử lý, giúp người dùng biết câu trả lời đến từ đâu và vì sao hệ thống chọn cách đó.
