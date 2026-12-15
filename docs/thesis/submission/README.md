# Bộ hồ sơ đồ án — EAKWP

Cập nhật: 12/12/2026

**Bản để nộp:** `DO_AN_IN_CHUONG_2_6.pdf` (210 trang: 17 trang đầu gồm bìa, lời cảm ơn, nhận xét, mục lục, danh mục, đánh số La Mã; 118 trang thân bài từ Mở đầu đến hết Kết luận (Mở đầu 4, Chương 1: 6, Chương 2: 41, Chương 3: 11, Chương 4: 27, Chương 5: 18, Chương 6: 8, Kết luận 3); 2 trang Tài liệu tham khảo (12 tài liệu); 73 trang Phụ lục A–D; 130 hình, 74 bảng). Bản Word cùng nội dung: `DO_AN_IN_CHUONG_2_6.docx`.

## Cấu trúc

| Đường dẫn | Nội dung |
| :--- | :--- |
| `DO_AN_IN_CHUONG_2_6.pdf`, `.docx`, `.md` | Bản in: bìa, lời cảm ơn, nhận xét của GVHD và GVPB, mục lục, danh mục hình, bảng, thuật ngữ viết tắt, Mở đầu, Chương 1–6, Kết luận, Tài liệu tham khảo, Phụ lục |
| `rut_gon/phan_dau.md` | Lời cảm ơn và danh mục thuật ngữ viết tắt (trang nhận xét do `tools/build_do_an_form.py` vẽ) |
| `rut_gon/chuong_1.md` … `chuong_6.md` | Nguồn soạn thảo: `chuong_1.md` gồm Mở đầu và Chương 1; Chương 6 gồm cả Kết luận; trích dẫn viết dạng `[@khóa]` |
| `rut_gon/phu_luc.md` | Phụ lục A (bổ sung phân tích), B (bổ sung thiết kế), C (bổ sung Chương 4), D (bổ sung Chương 5 và 6); hình, bảng đánh số A.n … D.n; không được chứa trích dẫn |
| `rut_gon_chuong_2_6.md` | Mở đầu, sáu chương, Tài liệu tham khảo và Phụ lục đã ghép (giữ tên tệp cũ), trích dẫn đã đánh số `[n]` (sinh bởi `tools/build_rut_gon.py`) |
| `NHAN_XET_GVHD_VA_KE_HOACH.md` | Nhận xét của giảng viên hướng dẫn và kế hoạch sửa |
| `assets/vp/` | Biểu đồ UML (Visual Paradigm), sinh bởi `tools/vp_gen/` |
| `assets/vp/du_an/` | Dự án Visual Paradigm (`.vpp`) của mọi hình UML đang in, bố cục như bản in, mở lại để sửa; bảng hình ↔ tệp ở `assets/vp/du_an/README.md` |
| `assets/charts/` | Biểu đồ kết quả (MRR Chương 3, tỷ lệ đạt Chương 6), sinh bởi `tools/charts.py` từ số liệu của các bảng |
| `assets/ui/`, `assets/neo4j/`, `assets/code/` | Ảnh chụp giao diện, Neo4j Browser và ảnh mã |
| `assets/cover/` | Bìa: khung và logo lấy từ mẫu báo cáo của khoa, bìa phụ `bia_2_trang.pdf` |
| `tools/` | Công cụ dựng bản in và biểu đồ |

## Dựng lại

```bash
# biểu đồ (cần Visual Paradigm CE 18 và Edge)
# mỗi lệnh ghi PNG vào assets/vp và dự án sửa được vào assets/vp/du_an
python tools/vp_gen/build_ch2.py      # Chương 2: use case, tuần tự, hoạt động, trạng thái, ERD
python tools/vp_gen/build_tk.py       # lớp phân tích (PT_*), lớp thiết kế (TK2_*), lớp thực thể (TK3_*)
python tools/vp_gen/build_ch345.py    # Chương 3–5
python tools/charts.py                 # biểu đồ kết quả (cần matplotlib)
# bản in (cần Word; ảnh mã Cypher chụp từ Neo4j Browser ở localhost:7474;
# --no-code-images giữ ảnh mã đã có và chỉ chụp ảnh còn thiếu)
python tools/renumber_rut_gon.py      # đánh lại số hình, bảng nếu thêm hoặc bớt
python tools/build_rut_gon.py
python tools/build_do_an_form.py --compact --no-code-images --pdf
# ảnh giao diện (cần docker compose up -d; ghi vào thư mục chỉ định)
node tools/capture_ui.cjs assets/ui            # CAPTURE_ONLY=30_,31_ để chụp một phần (cần playwright-core, xem đầu tệp)
```

Ghi chú:

- Bản in dùng phông Times New Roman; công thức là phương trình Word (cần `pip install latex2mathml`) viết bằng Cambria Math, đặt giữa trang, số công thức ở lề phải.
- Nếu PDF đang mở trong trình xem, bản dựng ghi ra `DO_AN_IN_CHUONG_2_6_moi.pdf`.
- Trang bìa được vẽ khi xuất PDF (`make_cover` trong `tools/build_do_an_form.py`); muốn sửa chữ trên bìa thì sửa `COVER_LINES` ở đó.
- Tài liệu tham khảo: 12 mục, đều được trích trong thân bài; danh sách và địa chỉ truy cập nằm ở `REFERENCES` trong `tools/build_rut_gon.py` (chỉ mục được trích mới được in).
- Sửa nội dung trong `rut_gon/` rồi dựng lại. Chỉnh trực tiếp trong `.docx` sẽ bị ghi đè ở lần dựng sau.
- Khi PDF đang mở trong trình xem, Word không ghi đè được; đóng trình xem hoặc xuất ra tên khác bằng `--out`.
