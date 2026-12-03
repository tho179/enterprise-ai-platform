# Bộ hồ sơ đồ án (Chương 2–6) — EAKWP

Cập nhật: 03/12/2026

**Bản để nộp:** `DO_AN_IN_CHUONG_2_6.pdf` (160 trang, 85 hình, 77 bảng, 15 tài liệu tham khảo; giới hạn 150–160 trang). Bản Word cùng nội dung: `DO_AN_IN_CHUONG_2_6.docx`.

## Cấu trúc

| Đường dẫn | Nội dung |
| :--- | :--- |
| `DO_AN_IN_CHUONG_2_6.pdf`, `.docx`, `.md` | Bản in: bìa, mục lục, danh mục hình và bảng, Chương 2–6, Kết luận, Tài liệu tham khảo |
| `rut_gon/chuong_2.md` … `chuong_6.md` | Nguồn soạn thảo của từng chương (Chương 6 gồm cả Kết luận); trích dẫn viết dạng `[@khóa]` |
| `rut_gon_chuong_2_6.md` | Năm chương đã ghép, trích dẫn đã đánh số `[n]` (sinh bởi `tools/build_rut_gon.py`) |
| `NHAN_XET_GVHD_VA_KE_HOACH.md` | Nhận xét của giảng viên hướng dẫn và kế hoạch sửa |
| `assets/vp/` | Biểu đồ UML (Visual Paradigm), sinh bởi `tools/vp_gen/` |
| `assets/ui/`, `assets/neo4j/`, `assets/code/` | Ảnh chụp giao diện, Neo4j Browser và ảnh mã |
| `assets/cover/` | Bìa: khung và logo lấy từ mẫu báo cáo của khoa, bìa phụ `bia_2_trang.pdf` |
| `tools/` | Công cụ dựng bản in và biểu đồ |

## Dựng lại

```bash
# biểu đồ (cần Visual Paradigm CE 18 và Edge)
python tools/vp_gen/build_ch2.py      # Chương 2: use case, tuần tự, hoạt động, trạng thái, ERD
python tools/vp_gen/build_tk.py       # lớp phân tích (PT_*) và lớp thiết kế (TK2_*)
python tools/vp_gen/build_ch345.py    # Chương 3–5
# bản in (cần Word; ảnh mã Cypher chụp từ Neo4j Browser ở localhost:7474)
python tools/renumber_rut_gon.py      # đánh lại số hình, bảng nếu thêm hoặc bớt
python tools/build_rut_gon.py
python tools/build_do_an_form.py --compact --pdf
# ảnh giao diện (cần docker compose up -d; ghi vào thư mục chỉ định)
node tools/capture_ui_v3.cjs assets/ui            # CAPTURE_ONLY=30_,31_ để chụp một phần
```

Ghi chú:

- Bản in dùng một phông Times New Roman. Công thức là phương trình Word (cần `pip install latex2mathml`); ký hiệu ∑ và nét phân số do Word vẽ bằng phông toán học.
- Trang bìa được vẽ khi xuất PDF (`make_cover` trong `tools/build_do_an_form.py`); muốn sửa chữ trên bìa thì sửa `COVER_LINES` ở đó.
- Sửa nội dung trong `rut_gon/` rồi dựng lại. Chỉnh trực tiếp trong `.docx` sẽ bị ghi đè ở lần dựng sau.
- Khi PDF đang mở trong trình xem, Word không ghi đè được; đóng trình xem hoặc xuất ra tên khác bằng `--out`.
