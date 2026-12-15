# Dự án Visual Paradigm của các hình trong quyển

Mỗi tệp `.vpp` ở đây mở được bằng Visual Paradigm CE 18 (*File > Open Project*) để sửa hình. Bố cục trong tệp giống hình đã in: vị trí và kích thước khối, đường nối, nhãn và cỡ chữ được ghi ngược từ hình in vào dự án (`tools/vp_gen/vp_writeback.py`). Mọi hình dùng phông Times New Roman như bản in.

Hai chỗ khác bản in:

- Khối lớp (biểu đồ lớp phân tích, lớp thực thể) để Visual Paradigm tự co theo chữ, nên hẹp hơn hình in một chút; góc trên trái của mỗi khối vẫn đúng chỗ.
- Ghi chú (note) mà bản in bỏ đi cũng được bỏ khỏi dự án.

Các tệp này được sinh lại mỗi lần chạy `tools/vp_gen/build_ch2.py`, `build_tk.py`, `build_ch345.py`, nên **sửa trong Visual Paradigm sẽ bị ghi đè ở lần dựng sau**. Muốn giữ bản sửa tay, hãy lưu dự án sang tên khác rồi tự xuất ảnh (*Export > Image*) vào `assets/vp/<tên hình>.png`.

Biểu đồ tuần tự được sinh mỗi hình một dự án riêng (`EAKWP_tuan_tu_*.vpp`). `EAKWP_chuong_2.vpp` cũng chứa các hình tuần tự H2_9, H2_10 và H2_11 nhưng đó là bản cũ, không phải hình đang in.

| Tệp | Hình | Tên biểu đồ trong dự án | Nội dung |
| :--- | :--- | :--- | :--- |
| `EAKWP_chuong_2.vpp` | 2.1 | `H2_3_use_case_tong_quan` | Biểu đồ use case tổng quan của hệ thống EAKWP |
|  | 2.2 | `H2_1_kien_truc_microservice` | Kiến trúc microservice của EAKWP |
|  | 2.3 | `UC_hoi_dap` | Biểu đồ use case chi tiết chức năng hỏi đáp |
|  | 2.4 | `UC_tai_len_duyet` | Biểu đồ use case chi tiết chức năng nạp tài liệu |
|  | 2.5 | `UC_nghi_phep` | Biểu đồ use case chi tiết chức năng nghỉ phép |
|  | 2.18 | `H2_14_erd_tong_the` | Sơ đồ thực thể – quan hệ tổng thể |
|  | A.1 | `H2_2_phan_ra_chuc_nang` | Phân rã hệ thống EAKWP thành 7 module và 62 chức năng |
|  | A.2 | `H2_4_uc_xac_thuc_nguoi_dung` | Use case của module Xác thực và quản lý người dùng |
|  | A.3 | `H2_5_uc_quan_ly_tai_lieu` | Use case tra cứu và vòng đời tài liệu |
|  | A.4 | `H2_5b_uc_quan_tri_tai_lieu` | Use case duyệt, gắn nhãn và hiệu lực tài liệu |
|  | A.5 | `H2_6_uc_nap_tai_lieu` | Use case của module Nạp và xử lý tài liệu |
|  | A.6 | `H2_7_uc_hoi_dap_tim_kiem` | Use case của module Hỏi đáp và tìm kiếm |
|  | A.7 | `H2_8b_uc_van_phong` | Use case module Nghiệp vụ văn phòng |
|  | A.8 | `H2_8c_uc_cong_viec_danh_gia` | Use case module Công việc và đánh giá |
|  | A.9 | `UC_dang_nhap` | Biểu đồ use case chi tiết chức năng đăng nhập |
|  | A.10 | `UC_yeu_cau_it` | Biểu đồ use case chi tiết chức năng yêu cầu IT |
|  | A.11 | `UC_giao_viec` | Biểu đồ use case chi tiết chức năng giao việc |
|  | A.12 | `UC_danh_gia` | Biểu đồ use case chi tiết chức năng đánh giá |
|  | B.2 | `ERD_identity` | Sơ đồ thực thể – quan hệ của `identity_db` |
|  | B.4 | `ERD_document` | Sơ đồ thực thể – quan hệ của `document_db` |
|  | B.6 | `ERD_assistant` | Sơ đồ thực thể – quan hệ của `assistant_db` |
|  | B.8 | `ERD_workplace` | Sơ đồ thực thể – quan hệ của `workplace_db` |
|  | B.10 | `ERD_work` | Sơ đồ thực thể – quan hệ của `work_db` |
| `EAKWP_chuong_2_hoat_dong_trang_thai.vpp` | 2.7 | `TT_nhiem_vu_nap` | Biểu đồ trạng thái của nhiệm vụ nạp |
|  | 2.8 | `TT_phien_ban` | Biểu đồ trạng thái của một phiên bản tài liệu |
|  | 2.9 | `TT_don_nghi` | Biểu đồ trạng thái của đơn nghỉ phép |
|  | 2.22 | `HD_hoi_dap` | Biểu đồ hoạt động chức năng hỏi đáp |
|  | 2.24 | `HD_tai_len_nap` | Biểu đồ hoạt động chức năng nạp tài liệu |
|  | 2.27 | `HD_nghi_phep` | Biểu đồ hoạt động chức năng nghỉ phép |
|  | 2.31 | `TK_trien_khai` | Biểu đồ triển khai |
|  | A.13 | `TT_yeu_cau_it` | Biểu đồ trạng thái của yêu cầu IT (`it_tickets`) |
|  | A.14 | `TT_cong_viec` | Biểu đồ trạng thái của công việc (`work_tasks`) |
|  | A.15 | `TT_danh_gia` | Biểu đồ trạng thái của bản đánh giá (`evaluations`) |
|  | B.11 | `CSDL_qdrant_redis` | Cấu trúc dữ liệu trong Qdrant và Redis |
|  | B.15 | `HD_dang_nhap` | Biểu đồ hoạt động chức năng đăng nhập |
|  | B.17 | `HD_yeu_cau_it` | Biểu đồ hoạt động chức năng yêu cầu IT |
|  | B.20 | `HD_giao_viec` | Biểu đồ hoạt động chức năng giao việc |
|  | B.22 | `HD_danh_gia` | Biểu đồ hoạt động chức năng đánh giá |
| `EAKWP_chuong_3_4.vpp` | 3.1 | `H3_1_bi_encoder` | Kiến trúc bi-encoder |
|  | 4.1 | `H4_1_nam_lop_tri_thuc` | Năm lớp biểu diễn tri thức |
|  | 4.3 | `H4_2_pipeline_xay_kb` | Pipeline sáu tầng xử lý tài liệu |
|  | 4.5 | `H4_4_truy_xuat_lai` | Luồng hybrid retrieval |
|  | 4.6 | `H4_2_kien_truc_kb` | Kiến trúc KB1, KB2 và KB hợp nhất |
| `EAKWP_chuong_5.vpp` | 5.6 | `H5_1_kien_truc_tac_tu` | Kiến trúc Agent |
|  | 5.9 | `H5_2_vong_lap_tac_tu` | Vòng lặp nhận thức – chọn luật – hành động – quan sát |
| `EAKWP_lop_phan_tich_thiet_ke.vpp` | 2.6 | `PT_4_lop_thuc_the` | Biểu đồ lớp thực thể pha phân tích của toàn hệ thống |
|  | 2.10 | `PT_3_lop_phan_tich_assistant` | Biểu đồ lớp phân tích của assistant-service |
|  | 2.11 | `PT_2_lop_phan_tich_document` | Biểu đồ lớp phân tích của document-service |
|  | 2.12 | `PT_5_lop_phan_tich_workplace` | Biểu đồ lớp phân tích của workplace-service |
|  | 2.16 | `TK2_1_kien_truc_phan_tang` | Kiến trúc phân tầng của EAKWP |
|  | 2.17 | `TK3_1_lop_thuc_the_he_thong` | Biểu đồ lớp thực thể pha thiết kế của toàn hệ thống |
|  | 2.19 | `TK2_4_lop_thiet_ke_assistant` | Biểu đồ lớp thiết kế của assistant-service |
|  | 2.20 | `TK2_3_lop_thiet_ke_document` | Biểu đồ lớp thiết kế của document-service |
|  | 2.21 | `TK2_5_lop_thiet_ke_workplace` | Biểu đồ lớp thiết kế của workplace-service |
|  | 2.30 | `TK2_0_bieu_do_goi` | Biểu đồ gói của toàn hệ thống |
|  | A.16 | `PT_1_lop_phan_tich_identity` | Biểu đồ lớp phân tích của identity-service |
|  | A.17 | `PT_6_lop_phan_tich_work` | Biểu đồ lớp phân tích của work-service |
|  | B.1 | `TK3_2_lop_thuc_the_identity` | Biểu đồ lớp thực thể pha thiết kế của identity-service |
|  | B.3 | `TK3_3_lop_thuc_the_document` | Biểu đồ lớp thực thể pha thiết kế của document-service |
|  | B.5 | `TK3_4_lop_thuc_the_assistant` | Biểu đồ lớp thực thể pha thiết kế của assistant-service |
|  | B.7 | `TK3_5_lop_thuc_the_workplace` | Biểu đồ lớp thực thể pha thiết kế của workplace-service |
|  | B.9 | `TK3_6_lop_thuc_the_work` | Biểu đồ lớp thực thể pha thiết kế của work-service |
|  | B.13 | `TK2_2_lop_thiet_ke_identity` | Biểu đồ lớp thiết kế của identity-service |
|  | B.14 | `TK2_6_lop_thiet_ke_work` | Biểu đồ lớp thiết kế của work-service |
| `EAKWP_tuan_tu_H2_11_tuan_tu_hoi_dap.vpp` | 2.23 | `H2_11_tuan_tu_hoi_dap` | Biểu đồ tuần tự chức năng hỏi đáp |
| `EAKWP_tuan_tu_H2_9_tuan_tu_dang_nhap.vpp` | B.16 | `H2_9_tuan_tu_dang_nhap` | Biểu đồ tuần tự chức năng đăng nhập |
| `EAKWP_tuan_tu_H4_7_rag_noi_kb.vpp` | 4.13 | `H4_7_rag_noi_kb` | Biểu đồ tuần tự RAG nối KB |
| `EAKWP_tuan_tu_SQ_PT_hoi_dap.vpp` | 2.13 | `SQ_PT_hoi_dap` | Biểu đồ tuần tự pha phân tích chức năng hỏi đáp |
| `EAKWP_tuan_tu_SQ_PT_nap_tai_lieu.vpp` | 2.14 | `SQ_PT_nap_tai_lieu` | Biểu đồ tuần tự pha phân tích chức năng nạp tài liệu |
| `EAKWP_tuan_tu_SQ_PT_nghi_phep.vpp` | 2.15 | `SQ_PT_nghi_phep` | Biểu đồ tuần tự pha phân tích chức năng nghỉ phép |
| `EAKWP_tuan_tu_SQ_danh_gia.vpp` | B.23 | `SQ_danh_gia` | Biểu đồ tuần tự chức năng đánh giá |
| `EAKWP_tuan_tu_SQ_giao_viec.vpp` | B.21 | `SQ_giao_viec` | Biểu đồ tuần tự chức năng giao việc |
| `EAKWP_tuan_tu_SQ_nap_duyet.vpp` | 2.26 | `SQ_nap_duyet` | Biểu đồ tuần tự chức năng nạp tài liệu (2): nạp và duyệt |
| `EAKWP_tuan_tu_SQ_nghi_phep_duyet.vpp` | 2.29 | `SQ_nghi_phep_duyet` | Biểu đồ tuần tự chức năng nghỉ phép (2): duyệt đơn |
| `EAKWP_tuan_tu_SQ_nghi_phep_gui.vpp` | 2.28 | `SQ_nghi_phep_gui` | Biểu đồ tuần tự chức năng nghỉ phép (1): gửi đơn |
| `EAKWP_tuan_tu_SQ_tai_len.vpp` | 2.25 | `SQ_tai_len` | Biểu đồ tuần tự chức năng nạp tài liệu (1): tải lên |
| `EAKWP_tuan_tu_SQ_yeu_cau_it_gui.vpp` | B.18 | `SQ_yeu_cau_it_gui` | Biểu đồ tuần tự chức năng yêu cầu IT (1): gửi yêu cầu |
| `EAKWP_tuan_tu_SQ_yeu_cau_it_xu_ly.vpp` | B.19 | `SQ_yeu_cau_it_xu_ly` | Biểu đồ tuần tự chức năng yêu cầu IT (2): xử lý |

Hình H4_6_kb_output_mot_trang trong `assets/vp/` không được in trong quyển và không có dự án.
