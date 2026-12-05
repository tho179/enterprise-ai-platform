# Dự án Visual Paradigm của các hình trong quyển

Mỗi tệp `.vpp` ở đây mở được bằng Visual Paradigm CE 18 (*File > Open Project*) để sửa hình. Bố cục trong tệp giống hình đã in: vị trí và kích thước khối, đường nối, nhãn và cỡ chữ được ghi ngược từ hình in vào dự án (`tools/vp_gen/vp_writeback.py`). Mọi hình dùng phông Times New Roman như bản in.

Hai chỗ khác bản in:

- Khối lớp (biểu đồ lớp phân tích, lớp thực thể) để Visual Paradigm tự co theo chữ, nên hẹp hơn hình in một chút; góc trên trái của mỗi khối vẫn đúng chỗ.
- Ghi chú (note) mà bản in bỏ đi cũng được bỏ khỏi dự án.

Các tệp này được sinh lại mỗi lần chạy `tools/vp_gen/build_ch2.py`, `build_tk.py`, `build_ch345.py`, nên **sửa trong Visual Paradigm sẽ bị ghi đè ở lần dựng sau**. Muốn giữ bản sửa tay, hãy lưu dự án sang tên khác rồi tự xuất ảnh (*Export > Image*) vào `assets/vp/<tên hình>.png`.

Biểu đồ tuần tự được sinh mỗi hình một dự án riêng (`EAKWP_tuan_tu_*.vpp`). `EAKWP_chuong_2.vpp` cũng chứa các hình tuần tự H2_9, H2_10 và H2_11 nhưng đó là bản cũ, không phải hình đang in.

| Tệp | Hình | Tên biểu đồ trong dự án | Nội dung |
| :--- | :--- | :--- | :--- |
| `EAKWP_chuong_2.vpp` | 2.1 | `H2_1_kien_truc_microservice` | Kiến trúc microservice của EAKWP |
|  | 2.2 | `H2_3_use_case_tong_quan` | Biểu đồ use case tổng quan của hệ thống EAKWP |
|  | 2.9 | `H2_14_erd_tong_the` | Sơ đồ thực thể – quan hệ tổng thể của bốn cơ sở dữ liệu |
|  | A.2 | `H2_2_phan_ra_chuc_nang` | Phân rã hệ thống EAKWP thành 6 module và 47 chức năng |
|  | A.3 | `H2_4_uc_xac_thuc_nguoi_dung` | Use case của module Xác thực và quản lý người dùng |
|  | A.4 | `H2_5_uc_quan_ly_tai_lieu` | Use case tra cứu và vòng đời tài liệu |
|  | A.5 | `H2_5b_uc_quan_tri_tai_lieu` | Use case duyệt, gắn nhãn và hiệu lực tài liệu |
|  | A.6 | `H2_6_uc_nap_tai_lieu` | Use case của module Nạp và xử lý tài liệu |
|  | A.7 | `H2_7_uc_hoi_dap_tim_kiem` | Use case của module Hỏi đáp và tìm kiếm |
|  | A.8 | `H2_8b_uc_van_phong` | Use case module Nghiệp vụ văn phòng |
|  | B.5 | `ERD_identity` | Sơ đồ thực thể – quan hệ của `identity_db` |
|  | B.6 | `ERD_document` | Sơ đồ thực thể – quan hệ của `document_db` |
|  | B.7 | `ERD_assistant` | Sơ đồ thực thể – quan hệ của `assistant_db` |
|  | B.8 | `ERD_workplace` | Sơ đồ thực thể – quan hệ của `workplace_db` |
| `EAKWP_tuan_tu_H2_11_tuan_tu_hoi_dap.vpp` | 2.3 | `H2_11_tuan_tu_hoi_dap` | Biểu đồ tuần tự chức năng Hỏi đáp có trích dẫn |
| `EAKWP_chuong_2_hoat_dong_trang_thai.vpp` | 2.4 | `HD_hoi_dap` | Biểu đồ hoạt động chức năng Hỏi đáp có trích dẫn |
|  | A.1 | `TK_trien_khai` | Biểu đồ triển khai |
|  | A.16 | `HD_dang_nhap` | Biểu đồ hoạt động chức năng Đăng nhập |
|  | A.17 | `HD_tai_len_nap` | Biểu đồ hoạt động chức năng Tải lên và nạp tài liệu |
|  | A.18 | `TT_phien_ban` | Biểu đồ trạng thái của một phiên bản tài liệu |
|  | A.19 | `TT_nhiem_vu_nap` | Biểu đồ trạng thái của nhiệm vụ nạp |
|  | A.20 | `HD_nghi_phep` | Biểu đồ hoạt động chức năng Gửi và duyệt đơn nghỉ phép |
|  | A.21 | `TT_don_nghi` | Biểu đồ trạng thái của đơn nghỉ phép |
|  | A.22 | `HD_yeu_cau_it` | Biểu đồ hoạt động chức năng Gửi và xử lý yêu cầu IT |
|  | A.23 | `TT_yeu_cau_it` | Biểu đồ trạng thái của yêu cầu IT (`it_tickets`) |
|  | B.9 | `CSDL_qdrant_redis` | Cấu trúc dữ liệu trong Qdrant và Redis |
| `EAKWP_lop_phan_tich_thiet_ke.vpp` | 2.5 | `PT_1_bce_hoi_dap` | Biểu đồ lớp phân tích chức năng Hỏi đáp có trích dẫn |
|  | 2.6 | `PT_4_lop_thuc_the` | Biểu đồ lớp thực thể pha phân tích của toàn hệ thống |
|  | 2.7 | `TK2_1_kien_truc_phan_tang` | Kiến trúc phân tầng của EAKWP |
|  | 2.8 | `TK3_1_lop_thuc_the_he_thong` | Biểu đồ lớp thực thể pha thiết kế của toàn hệ thống |
|  | A.24 | `PT_5_bce_dang_nhap` | Biểu đồ lớp phân tích chức năng Đăng nhập |
|  | A.25 | `PT_2_bce_nap_tai_lieu` | Biểu đồ lớp phân tích chức năng Tải lên, nạp và duyệt tài liệu |
|  | A.26 | `PT_6_bce_nghi_phep` | Biểu đồ lớp phân tích chức năng Gửi và duyệt đơn nghỉ phép |
|  | A.27 | `PT_7_bce_yeu_cau_it` | Biểu đồ lớp phân tích chức năng Gửi và xử lý yêu cầu IT |
|  | B.1 | `TK3_2_lop_thuc_the_identity` | Biểu đồ lớp thực thể pha thiết kế của identity-service |
|  | B.2 | `TK3_3_lop_thuc_the_document` | Biểu đồ lớp thực thể pha thiết kế của document-service |
|  | B.3 | `TK3_4_lop_thuc_the_assistant` | Biểu đồ lớp thực thể pha thiết kế của assistant-service |
|  | B.4 | `TK3_5_lop_thuc_the_workplace` | Biểu đồ lớp thực thể pha thiết kế của workplace-service |
| `EAKWP_chuong_3_4.vpp` | 3.1 | `H3_1_bi_encoder` | Kiến trúc bi-encoder |
|  | 4.1 | `H4_1_nam_lop_tri_thuc` | Năm lớp biểu diễn tri thức |
|  | 4.2 | `H4_2_pipeline_xay_kb` | Pipeline sáu tầng xử lý tài liệu |
|  | 4.3 | `H4_4_truy_xuat_lai` | Luồng truy xuất lai |
|  | 4.4 | `H4_2_kien_truc_kb` | Kiến trúc KB1, KB2 và KB hợp nhất |
| `EAKWP_tuan_tu_H4_7_rag_noi_kb.vpp` | 4.8 | `H4_7_rag_noi_kb` | Biểu đồ tuần tự RAG nối KB |
| `EAKWP_chuong_5.vpp` | 5.4 | `H5_1_kien_truc_tac_tu` | Kiến trúc tác tử |
|  | 5.6 | `H5_2_vong_lap_tac_tu` | Vòng lặp nhận thức – chọn luật – hành động – quan sát |
| `EAKWP_tuan_tu_H2_9_tuan_tu_dang_nhap.vpp` | A.9 | `H2_9_tuan_tu_dang_nhap` | Biểu đồ tuần tự chức năng Đăng nhập |
| `EAKWP_tuan_tu_SQ_tai_len.vpp` | A.10 | `SQ_tai_len` | Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu (1): tải lên |
| `EAKWP_tuan_tu_SQ_nap_duyet.vpp` | A.11 | `SQ_nap_duyet` | Biểu đồ tuần tự chức năng Tải lên và nạp tài liệu (2): nạp, duyệt và công bố |
| `EAKWP_tuan_tu_SQ_nghi_phep_gui.vpp` | A.12 | `SQ_nghi_phep_gui` | Biểu đồ tuần tự chức năng Gửi và duyệt đơn nghỉ phép (1): gửi đơn |
| `EAKWP_tuan_tu_SQ_nghi_phep_duyet.vpp` | A.13 | `SQ_nghi_phep_duyet` | Biểu đồ tuần tự chức năng Gửi và duyệt đơn nghỉ phép (2): duyệt đơn |
| `EAKWP_tuan_tu_SQ_yeu_cau_it_gui.vpp` | A.14 | `SQ_yeu_cau_it_gui` | Biểu đồ tuần tự chức năng Gửi và xử lý yêu cầu IT (1): gửi yêu cầu |
| `EAKWP_tuan_tu_SQ_yeu_cau_it_xu_ly.vpp` | A.15 | `SQ_yeu_cau_it_xu_ly` | Biểu đồ tuần tự chức năng Gửi và xử lý yêu cầu IT (2): tiếp nhận và xử lý |

Hình H4_6_kb_output_mot_trang trong `assets/vp/` không được in trong quyển và không có dự án.
