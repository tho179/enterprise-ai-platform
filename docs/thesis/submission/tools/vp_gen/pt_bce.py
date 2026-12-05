"""Analysis class diagrams (Boundary - Control - Entity) of the main functions.

Each diagram follows the robustness rules: an actor talks only to a boundary, a
boundary only to a control, a control to entities; entities are linked by
associations with role names and multiplicities, composition where a part cannot
exist without its whole. Names are business names (Vietnamese); every attribute,
operation, state value and constraint corresponds to the code cited in the
docstring of the diagram, so the model can be traced to the implementation.

Types are UML primitive types (String, Integer, Real, Boolean) plus Date, DateTime
and UUID; enumerations list the state values the code stores.

Connectors are routed here (fix_vp_svg.ROUTED_BY_HAND leaves them alone):
  * dep()   control/boundary bottom -> target top, one elbow at a chosen level;
  * under() two classes of one row: down, along the gap under the row, up
            (VP moves a horizontal link between fitted classes to their top edge);
  * loop()  self association over the top edge.
"""
from __future__ import annotations

import functools

import classgen
from classgen import ClassDiagram, estimate
from code_model import ClassModel, Member
from vpgen import WHITE, Shape

FONT = 13


def model(name: str, stereotype: str, attrs=(), ops=()) -> ClassModel:
    """attrs: "name: Type"; ops: "name(p: T, q: T): Return" (return optional)."""
    attributes = []
    for a in attrs:
        n, _, t = (s.strip() for s in a.partition(":"))
        attributes.append(Member(n, t, "public" if stereotype == "enumeration" else "private"))
    operations = []
    for o in ops:
        head, close, ret = o.rpartition(")")
        sig = head + close if close else o
        operations.append(Member(sig, ret.lstrip(": ").strip() if close else "", "public"))
    return ClassModel(name, stereotype, attributes, operations)


def B(name, attrs=(), ops=()):
    return model(name, "Boundary", attrs, ops)


def C(name, ops=()):
    return model(name, "Control", (), ops)


def E(name, attrs=(), ops=()):
    return model(name, "Entity", attrs, ops)


def enum(name, values):
    return model(name, "enumeration", values)


class Analysis:
    """One BCE class diagram: rows of classes, connectors routed orthogonally."""

    def __init__(self, project, name):
        self.cd = ClassDiagram(project, name, font=FONT)
        self.p = project
        self.s = self.cd.shapes

    # ---------------------------------------------------------------- shapes
    # VP fits an «Entity» box to its text: about 0.84 of classgen's estimate at this font
    # (measured on PT_4: NhanVien 206/245, TaiLieu 179/218, PhienBanTaiLieu 203/238), so
    # link ends at a fraction of the estimate fall off the box. Other boxes keep the
    # estimate: a narrower «enumeration» box wraps its title and spills its last
    # literal, and a boundary drawn narrower than VP's box moves its actor link.
    FIT_W = {"Entity": 0.85}

    def size(self, m: ClassModel):
        w, h = estimate(m, m.stereotype, True, FONT)
        return int(w * self.FIT_W.get(m.stereotype, 1.0)), h

    def row(self, y, items, x0=10, gap=60):
        """items: (key, model) or (key, model, dx); classes left to right from x0."""
        x = x0
        for it in items:
            key, m = it[0], it[1]
            x += it[2] if len(it) > 2 else 0
            w, h = self.size(m)
            self.cd.cls(key, m, x, y, w, h, stereotype=m.stereotype)
            x += w + gap
        return x - gap

    def at(self, key, m, x, y):
        w, h = self.size(m)
        return self.cd.cls(key, m, x, y, w, h, stereotype=m.stereotype)

    def actor(self, key, name, x, y):
        return self.cd.actor(key, name, x, y)

    def note(self, key, text, x, y, w, h):
        shape = Shape(self.p.el("NOTE", text), x, y, w, h, fill=WHITE, font=FONT - 1)
        self.cd.d.add(shape)
        self.s[key] = shape
        return shape

    def bottom(self, *keys):
        return max(self.s[k].y + self.s[k].h for k in keys)

    def x(self, key, frac):
        s = self.s[key]
        return int(s.x + s.w * frac)

    # ------------------------------------------------------------- connectors
    def _assoc(self, conn, a_end, b_end, agg):
        rel = self.p.relations[-1]
        rel.mult = (a_end[1], b_end[1])
        rel.ends = ({"role": a_end[0], **({"agg": agg} if agg else {})}, {"role": b_end[0]})
        return conn

    def dep(self, a, b, level, af=0.5, bf=0.5, label=""):
        """Dependency from the bottom of a to the top of b, horizontal run at y=level."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        # a straight run keeps its bend point: VP re-anchors a two-point connector
        pts = [(ax, sa.y + sa.h), (ax, level), (bx, level), (bx, sb.y)] if ax != bx else \
            [(ax, sa.y + sa.h), (ax, level), (bx, sb.y)]
        return self.cd.link("Dependency", a, b, label, points=pts)

    def up(self, a, b, af=0.5, bf=0.5):
        """Dependency from the top of a to the bottom of b (b above a)."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        mid = (sa.y + sb.y + sb.h) // 2
        pts = [(ax, sa.y), (ax, mid), (bx, mid), (bx, sb.y + sb.h)] if ax != bx else \
            [(ax, sa.y), (ax, mid), (bx, sb.y + sb.h)]
        return self.cd.link("Dependency", a, b, points=pts)

    def bus(self, a, targets, level, af=0.5, bf=0.5):
        """Dependencies from one point under a to the tops of several targets: they share
        the drop from a and the run at y=level, then branch down (a tree of arrows)."""
        return [self.dep(a, t, level, af, bf) for t in targets]

    def talk(self, actor, boundary):
        """Actor - boundary association, drawn from the boundary (VP misplaces a line that
        starts on the right side of an actor)."""
        sa, sb = self.s[actor], self.s[boundary]
        y = sa.y + 30
        pts = [(sb.x, y), (sa.x + sa.w, y)] if sb.x > sa.x else [(sb.x + sb.w, y), (sa.x, y)]
        return self.cd.link("Association", boundary, actor, points=pts)

    def over(self, a, b, level, af=0.5, bf=0.5, kind="Dependency"):
        """a, b in one row: up from the top of a at af, across at y=level, down into the
        top of b at bf (VP moves a horizontal link between fitted classes)."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        pts = [(ax, sa.y), (ax, level), (bx, level), (bx, sb.y)]
        return self.cd.link(kind, a, b, points=pts)

    def path(self, a, b, pts, a_end=("", ""), b_end=("", ""), name="", agg="", label_at=None):
        """Association along the given points; the name is written at label_at (the
        left end of the text) or above the middle of the longest horizontal run."""
        conn = self.cd.link("Association", a, b, name, points=pts)
        if name:
            if label_at is None:
                runs = [(abs(p[0] - q[0]), p, q) for p, q in zip(pts, pts[1:]) if p[1] == q[1]]
                if runs:
                    _, p, q = max(runs)
                    label_at = ((p[0] + q[0]) // 2 - int(3.7 * len(name)) - 8, p[1] - 19)
                else:
                    label_at = (pts[0][0] + 8, (pts[0][1] + pts[-1][1]) // 2 - 10)
            conn.label_xy = label_at
        return self._assoc(conn, a_end, b_end, agg)

    def above(self, a, b, level, af, bf, a_end=("", ""), b_end=("", ""), name="", agg=""):
        """a, b in one (not the first) row: up from the top of a, along y=level, down into b."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        return self.path(a, b, [(ax, sa.y), (ax, level), (bx, level), (bx, sb.y)], a_end, b_end, name, agg)

    def elbow(self, a, b, level, af, bf, a_end=("", ""), b_end=("", ""), name="", agg=""):
        """a in a higher row: down from its bottom, along y=level, down into the top of b."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        pts = [(ax, sa.y + sa.h), (ax, level), (bx, level), (bx, sb.y)] if ax != bx else \
            [(ax, sa.y + sa.h), (ax, level), (bx, sb.y)]
        return self.path(a, b, pts, a_end, b_end, name, agg)

    def fan(self, src, links, top, step=34, lo=0.06, hi=0.94):
        """Associations from the bottom of src to the tops of classes in the row below.
        links: (target, src_end, target_end, name, agg, target_frac). Sources are spread
        over the bottom of src in the order of the targets; a link to the left of its
        source runs lower the nearer its target is to src (and likewise on the right), so
        that no two links cross."""
        s = self.s[src]
        links = sorted(links, key=lambda l: self.x(l[0], l[5]))
        n = len(links)
        xs = [int(s.x + s.w * (lo + (hi - lo) * i / max(1, n - 1))) for i in range(n)]
        left = [i for i in range(n) if self.x(links[i][0], links[i][5]) < xs[i] - 4]
        right = [i for i in range(n) if self.x(links[i][0], links[i][5]) > xs[i] + 4]
        level = {}
        for rank, i in enumerate(left):                 # leftmost target: highest run
            level[i] = top + rank * step
        for rank, i in enumerate(reversed(right)):      # rightmost target: highest run
            level[i] = top + rank * step
        out = []
        for i, (t, se, te, name, agg, tf) in enumerate(links):
            st = self.s[t]
            tx = self.x(t, tf)
            if i in level:
                pts = [(xs[i], s.y + s.h), (xs[i], level[i]), (tx, level[i]), (tx, st.y)]
                lab = None
            else:                                       # straight down (kept bend point)
                mid = (s.y + s.h + st.y) // 2
                pts = [(xs[i], s.y + s.h), (xs[i], mid), (xs[i], st.y)]
                lab = (xs[i] + 8, mid - 10)
            out.append(self.path(src, t, pts, se, te, name, agg, label_at=lab))
        return out

    def drop(self, a, b, x, level, bf=0.5):
        """Dependency from the bottom of a at column x, down to y=level, across to b at bf,
        down into its top: for a target in a lower row, passing beside the row between."""
        sa, sb = self.s[a], self.s[b]
        bx = self.x(b, bf)
        pts = [(x, sa.y + sa.h), (x, level), (bx, level), (bx, sb.y)]
        return self.cd.link("Dependency", a, b, points=pts)

    def under(self, a, b, depth, af, bf, a_end=("", ""), b_end=("", ""), name="", agg="", kind="Association"):
        """a, b in one row: down from a at af, along y=depth, up into b at bf."""
        sa, sb = self.s[a], self.s[b]
        ax, bx = self.x(a, af), self.x(b, bf)
        pts = [(ax, sa.y + sa.h), (ax, depth), (bx, depth), (bx, sb.y + sb.h)]
        conn = self.cd.link(kind, a, b, name, points=pts)
        if name:
            conn.label_xy = ((ax + bx) // 2 - int(3.7 * len(name)) - 8, depth - 19)
        return self._assoc(conn, a_end, b_end, agg) if kind == "Association" else conn

    def vertical(self, a, b, af=0.5, a_end=("", ""), b_end=("", ""), name="", agg="", kind="Association"):
        """a above b: straight down from the bottom of a to the top of b."""
        sa, sb = self.s[a], self.s[b]
        x = self.x(a, af)
        mid = (sa.y + sa.h + sb.y) // 2      # a bend point: VP re-anchors a two-point line
        conn = self.cd.link(kind, a, b, name, points=[(x, sa.y + sa.h), (x, mid), (x, sb.y)])
        if name:
            conn.label_xy = (x + 8, mid - 10)
        return self._assoc(conn, a_end, b_end, agg) if kind == "Association" else conn

    def loop(self, a, a_end, b_end, f0=0.06, f1=0.24, rise=30):
        """Self association over the top edge of a."""
        s = self.s[a]
        x0, x1 = self.x(a, f0), self.x(a, f1)
        pts = [(x0, s.y), (x0, s.y - rise), (x1, s.y - rise), (x1, s.y)]
        return self._assoc(self.cd.link("Association", a, a, points=pts), a_end, b_end, "")

    def anchor(self, note, target, tf=0.5):
        sn, st = self.s[note], self.s[target]
        x = self.x(target, tf)
        if sn.y > st.y + st.h:
            pts = [(x, sn.y), (x, st.y + st.h)]
        else:
            y = sn.y + sn.h // 2
            pts = [(sn.x, y), (st.x + st.w, y)] if sn.x > st.x else [(sn.x + sn.w, y), (st.x, y)]
        return self.cd.link("Anchor", note, target, points=pts)


# ------------------------------------------------------------------ Nghỉ phép
def pt_leave(p):
    """Gửi và duyệt đơn nghỉ phép. workplace-service: leave/LeaveService.java (create,
    approve, reject, cancel, list, balance, history, canDecide, countWorkingDays),
    leave/LeaveRequestEntity.java, approval/ApprovalEntity.java, user/User.java,
    notification/NotificationEntity.java; frontend: LeavePage, ApprovalsPage."""
    a = Analysis(p, "PT_6_bce_nghi_phep")
    # row 1: actors and boundaries
    a.at("gd_don", B("GDDonNghiPhep",
                     ["ngayBatDau: Date", "ngayKetThuc: Date", "lyDo: String", "dongYKhongLuong: Boolean"],
                     ["hienSoDuPhep()", "guiDon()", "huyDon(maDon: UUID)", "xemLichSu(maDon: UUID)"]), 150, 10)
    a.at("gd_duyet", B("GDPheDuyetNghiPhep", ["ghiChu: String"],
                       ["hienDonChoDuyet()", "duyet(maDon: UUID)", "tuChoi(maDon: UUID)",
                        "xemLichSu(maDon: UUID)"]), 900, 10)
    # row 2: controls
    y2 = a.bottom("gd_don", "gd_duyet") + 70
    a.at("dk_gui", C("DKGuiDonNghi",
                     ["layDonCuaToi(trangThai: TrangThaiDon): DonNghiPhep[*]",
                      "tinhSoDu(nam: Integer): SoDuPhep",
                      "demNgayLamViec(tuNgay: Date, denNgay: Date): Real",
                      "guiDon(tuNgay: Date, denNgay: Date, lyDo: String, dongYKhongLuong: Boolean): DonNghiPhep",
                      "huyDon(maDon: UUID): DonNghiPhep"]), 10, y2)
    a.at("dk_duyet", C("DKDuyetDonNghi",
                       ["layDonChoDuyet(): DonNghiPhep[*]",
                        "coQuyenDuyet(nguoiDuyet: NhanVien, nhanVien: NhanVien): Boolean",
                        "duyet(maDon: UUID, ghiChu: String): DonNghiPhep",
                        "tuChoi(maDon: UUID, lyDo: String): DonNghiPhep",
                        "xemLichSu(maDon: UUID): LuotQuyetDinh[*]"]), 740, y2)
    # row 3: entities
    y3 = a.bottom("dk_gui", "dk_duyet") + 150
    a.row(y3, [
        ("tb", E("ThongBao", ["tieuDe: String", "noiDung: String", "duongDan: String", "daDoc: Boolean",
                              "thoiDiemTao: DateTime"])),
        ("nv_e", E("NhanVien", ["hoTen: String", "email: String", "vaiTro: VaiTro", "chucDanh: String",
                                "phongBan: String", "dangHoatDong: Boolean", "quanLyTrucTiep: NhanVien [0..1]"]), 40),
        ("don", E("DonNghiPhep", ["ngayBatDau: Date", "ngayKetThuc: Date", "soNgayLamViec: Real",
                                  "soNgayKhongLuong: Real", "lyDo: String", "trangThai: TrangThaiDon",
                                  "ghiChuQuyetDinh: String", "thoiDiemQuyetDinh: DateTime",
                                  "thoiDiemTao: DateTime"]), 110),
        ("luot", E("LuotQuyetDinh", ["loaiYeuCau: String", "quyetDinh: TrangThaiDon", "ghiChu: String",
                                     "thoiDiem: DateTime"]), 110),
    ], gap=60)
    # row 4: value types and the constraints on DonNghiPhep
    y4 = a.bottom("tb", "nv_e", "don", "luot") + 150
    a.row(y4, [
        ("sodu", model("SoDuPhep", "datatype",
                       ["tongNgayPhep: Real", "daDung: Real", "dangChoDuyet: Real", "conLai: Real"])),
        ("tt", enum("TrangThaiDon", ["CHO_DUYET", "DA_DUYET", "TU_CHOI", "DA_HUY"])),
        ("vt", enum("VaiTro", ["NHAN_VIEN", "QUAN_LY", "HO_TRO_IT", "QUAN_TRI"])),
    ], gap=40)
    don = a.s["don"]
    a.note("rang_buoc", "\n".join([
        "{ngayBatDau ≥ hôm nay; ngayKetThuc ≥ ngayBatDau; trong cùng một năm; có ít nhất 1 ngày làm việc}",
        "{không trùng khoảng ngày với đơn CHO_DUYET, DA_DUYET khác của cùng nhân viên}",
        "{soNgayKhongLuong = max(0, soNgayLamViec − số ngày phép còn xin được); > 0 thì nhân viên phải đồng ý}",
        "{nguoiDuyet ≠ nguoiGui; nguoiDuyet là quản lý trực tiếp, hoặc quản trị viên khi không có}",
        "{chỉ đơn CHO_DUYET được duyệt, từ chối, hủy; từ chối phải có lý do}"]),
        don.x + don.w // 2 - 60, y4, 540, 110)

    # actors right of their boundary (VP misdraws a line leaving an actor's right side)
    a.actor("nv", "Nhân viên", a.s["gd_don"].x + a.s["gd_don"].w + 110, 40)
    a.actor("ql", "Quản lý", a.s["gd_duyet"].x + a.s["gd_duyet"].w + 110, 40)
    a.talk("nv", "gd_don")
    a.talk("ql", "gd_duyet")
    for gd, dk in (("gd_don", "dk_gui"), ("gd_duyet", "dk_duyet")):
        a.dep(gd, dk, y2 - 30, 0.5, (a.x(gd, 0.5) - a.s[dk].x) / a.s[dk].w)
    # controls -> entities, one level each in the gap above row 3
    ents = ["tb", "nv_e", "don", "luot"]
    a.bus("dk_gui", ents, y3 - 90, 0.5, 0.35)
    a.bus("dk_duyet", ents, y3 - 50, 0.5, 0.65)
    # associations between entities, under row 3
    b3 = a.bottom("tb", "nv_e", "don", "luot")
    a.under("nv_e", "tb", b3 + 30, 0.15, 0.6, ("", "1"), ("", "0..*"), "nhận")
    a.under("nv_e", "don", b3 + 30, 0.85, 0.15, ("", "1"), ("", "0..*"), "gửi")
    a.under("nv_e", "don", b3 + 75, 0.7, 0.3, ("", "0..1"), ("", "0..*"), "duyệt")
    a.under("don", "luot", b3 + 30, 0.85, 0.15, ("", "1"), ("", "0..*"), "lịch sử", agg="Composited")
    a.under("nv_e", "luot", b3 + 120, 0.5, 0.5, ("", "1"), ("", "0..*"), "quyết định")
    a.anchor("rang_buoc", "don", 0.62)
    return a.cd


# ------------------------------------------------------- Tải lên, nạp, duyệt
def pt_document(p):
    """Tải lên, nạp và duyệt tài liệu. document-service: DocumentService.upload,
    uploadVersion, retry, status, store (25 MB, DocumentFormats), requireMayAddVersion;
    IngestionQueue.submit, sweep; IngestionService.process, publish, markCurrent,
    dropSupersededVectors; DocumentReviewService.pending, approve, reject,
    onVersionAwaitingReview, tellUploader; AiParseClient.parse; AiIngestClient.ingest,
    deleteVersionVectors; entities DocumentEntity, DocumentVersionEntity,
    DocumentChunkEntity, IngestionTaskEntity; DocumentLabels; SecurityConfig."""
    a = Analysis(p, "PT_2_bce_nap_tai_lieu")
    # row 2 first (controls are the widest), boundaries are placed above them
    dk_tai = C("DKTaiLenTaiLieu",
               ["kiemTraTep(tep: File): Boolean",
                "taiLen(maTaiLieu: String, tieuDe: String, danhMuc: String, vaiTroDuocXem: String, tep: File): TacVuNap",
                "taiPhienBanMoi(taiLieu: UUID, tep: File): TacVuNap",
                "thuLai(phienBan: UUID): TacVuNap",
                "xemTienDo(tacVu: String): TacVuNap"])
    dk_duyet = C("DKDuyetTaiLieu",
                 ["layPhienBanChoDuyet(): PhienBanTaiLieu[*]",
                  "duyet(phienBan: UUID, ghiChu: String): TacVuNap",
                  "tuChoi(phienBan: UUID, lyDo: String)",
                  "baoNguoiDuyet(taiLieu: TaiLieu)",
                  "baoNguoiTaiLen(phienBan: PhienBanTaiLieu, noiDung: String)"])
    dk_nap = C("DKNapTaiLieu",
               ["nhanTacVu(tacVu: TacVuNap)",
                "xuLy(tacVu: String)",
                "chiaDoan(ketQua: KetQuaPhanTich): DoanTrich[*]",
                "dangLen(tacVu: String)",
                "datHienHanh(phienBan: PhienBanTaiLieu)"])
    gd_tai = B("GDTaiLenTaiLieu",
               ["maTaiLieu: String", "tieuDe: String", "danhMuc: String", "vaiTroDuocXem: String", "tep: File"],
               ["chonTep()", "taiLen()", "taiPhienBanMoi(taiLieu: UUID)", "hienTienDo(tacVu: String)"])
    gd_duyet = B("GDDuyetTaiLieu", ["ghiChu: String"],
                 ["hienPhienBanChoDuyet()", "duyet(phienBan: UUID)", "tuChoi(phienBan: UUID)"])
    gd_ai = B("GiaoTiepDichVuAI", [],
              ["phanTich(tep: File): KetQuaPhanTich",
               "napVaoKho(phienBan: PhienBanTaiLieu, doan: DoanTrich[*])",
               "xoaVectorPhienBan(phienBan: UUID)"])

    gap = 70
    xs, x = [], 10
    for m in (dk_tai, dk_duyet, dk_nap):
        xs.append(x)
        x += a.size(m)[0] + gap
    h1 = max(a.size(m)[1] for m in (gd_tai, gd_duyet, gd_ai))
    y2 = 10 + h1 + 90
    for key, m, x0 in (("dk_tai", dk_tai, xs[0]), ("dk_duyet", dk_duyet, xs[1]), ("dk_nap", dk_nap, xs[2])):
        a.at(key, m, x0, y2)
    # row 1: each boundary over the left part of its control, its actor to the right
    for key, m, under in (("gd_tai", gd_tai, "dk_tai"), ("gd_duyet", gd_duyet, "dk_duyet"), ("gd_ai", gd_ai, "dk_nap")):
        a.at(key, m, a.s[under].x + 10, 10)

    # row 3: entities
    y3 = a.bottom("dk_tai", "dk_duyet", "dk_nap") + 190
    a.row(y3, [
        ("nv_e", E("NhanVien", ["hoTen: String", "email: String", "vaiTro: VaiTro", "phongBan: String",
                                "dangHoatDong: Boolean"])),
        ("tl", E("TaiLieu", ["maTaiLieu: String", "tieuDe: String", "danhMuc: String", "vaiTroDuocXem: String",
                             "mucRangBuoc: String", "linhVuc: String", "mucNhayCam: String",
                             "emailPhuTrach: String", "trangThai: TrangThaiTaiLieu",
                             "ngayRaSoatTiep: Date", "thoiDiemTao: DateTime"]), 70),
        ("pb", E("PhienBanTaiLieu", ["soPhienBan: Integer", "tenTep: String", "maBam: String",
                                     "soTrang: Integer", "soDoan: Integer", "trangThaiXuLy: TrangThaiXuLy",
                                     "trangThaiDuyet: TrangThaiDuyet", "laHienHanh: Boolean",
                                     "ghiChuDuyet: String", "thoiDiemDuyet: DateTime", "loi: String",
                                     "thoiDiemTao: DateTime"]), 70),
        ("dt", E("DoanTrich", ["maDoan: String", "thuTu: Integer", "trangBatDau: Integer",
                               "trangKetThuc: Integer", "capTieuDe: Integer", "duongDanMuc: String",
                               "noiDung: String", "vungToSang: String"]), 70),
        ("tv", E("TacVuNap", ["loai: LoaiTacVu", "trangThai: TrangThaiXuLy", "buoc: Integer",
                              "soDoan: Integer", "thongDiep: String", "thoiDiemCapNhat: DateTime"]), 30),
    ], gap=60)

    # row 4: value types, enumerations, constraints
    y4 = a.bottom("nv_e", "tl", "pb", "dt", "tv") + 170
    end4 = a.row(y4, [
        ("kq", model("KetQuaPhanTich", "datatype",
                     ["soTrang: Integer", "soTrangOCR: Integer", "doanTrich: DoanTrich[*]"])),
        ("e_xl", enum("TrangThaiXuLy", ["DANG_XU_LY", "DA_NAP", "LOI"])),
        ("e_dy", enum("TrangThaiDuyet", ["CHO_DUYET", "DA_DUYET", "TU_CHOI"])),
        ("e_tv", enum("LoaiTacVu", ["XU_LY", "NAP_LAI", "DANG_LEN"])),
        ("e_tl", enum("TrangThaiTaiLieu", ["HIEU_LUC", "NGUNG_AP_DUNG"])),
        ("e_vt", enum("VaiTro", ["NHAN_VIEN", "QUAN_LY", "HO_TRO_IT", "QUAN_TRI"])),
    ], gap=30)
    a.note("rang_buoc", "\n".join([
        "{tệp ≤ 25 MB; đuôi pdf, docx, xlsx, md, txt, html; phần đầu tệp khớp đuôi}",
        "{maTaiLieu là duy nhất, không phân biệt hoa thường}",
        "{Quản lý, Quản trị viên tải lên; Quản lý chỉ thêm phiên bản cho tài liệu mình phụ trách}",
        "{chỉ Quản trị viên duyệt; chỉ phiên bản DA_NAP và CHO_DUYET; từ chối phải có lý do}",
        "{phiên bản vào kho vector khi DA_DUYET và tài liệu HIEU_LUC}",
        "{mỗi tài liệu có đúng một phiên bản laHienHanh}",
        "{ngayRaSoatTiep = ngày tải lên + 12 tháng}"]),
        end4 + 40, y4, 520, 130)

    # actors to the right of their boundary
    for act, name, gd in (("ql", "Quản lý", "gd_tai"), ("qtv", "Quản trị viên", "gd_duyet"),
                          ("ai", "Dịch vụ AI", "gd_ai")):
        a.actor(act, name, a.s[gd].x + a.s[gd].w + 90, 30)
        a.talk(act, gd)
    # straight drops: the control end is right under the boundary's middle
    for gd, dk in (("gd_tai", "dk_tai"), ("gd_duyet", "dk_duyet")):
        a.dep(gd, dk, y2 - 40, 0.4, (a.x(gd, 0.4) - a.s[dk].x) / a.s[dk].w)
    a.up("dk_nap", "gd_ai", (a.x("gd_ai", 0.4) - a.s["dk_nap"].x) / a.s["dk_nap"].w, 0.4)

    # controls -> entities, one level each in the gap above row 3
    a.bus("dk_tai", ["nv_e", "tl", "pb", "tv"], y3 - 140, 0.5, 0.3)
    a.bus("dk_duyet", ["tl", "pb", "tv"], y3 - 95, 0.5, 0.5)
    a.bus("dk_nap", ["tl", "pb", "dt", "tv"], y3 - 50, 0.5, 0.7)

    # associations under row 3
    b3 = a.bottom("nv_e", "tl", "pb", "dt", "tv")
    a.under("nv_e", "tl", b3 + 30, 0.75, 0.15, ("", "0..1"), ("", "0..*"), "phụ trách")
    a.under("tl", "pb", b3 + 30, 0.7, 0.15, ("", "1"), ("", "1..*"), "gồm", agg="Composited")
    a.under("pb", "dt", b3 + 30, 0.8, 0.15, ("", "1"), ("", "0..*"), "chia thành", agg="Composited")
    a.under("nv_e", "pb", b3 + 75, 0.45, 0.3, ("", "1"), ("", "0..*"), "tải lên")
    a.under("pb", "tv", b3 + 75, 0.65, 0.4, ("", "1"), ("", "0..*"), "được xử lý qua")
    a.under("nv_e", "pb", b3 + 120, 0.15, 0.5, ("", "0..1"), ("", "0..*"), "duyệt")
    return a.cd


# ------------------------------------------------------------------- Hỏi đáp
def pt_question(p):
    """Hỏi đáp có trích dẫn. assistant-service: ChatHistoryService.ask, contextOf
    (CONTEXT_MESSAGES = 2), feedback; AiGatewayService.chat, sanitize (MAX_QUERY_CHARS =
    2000), forward (AiRateLimiter 30/phút, AiAnswerCache 24 h, Roles.readableBy, audit);
    ChatSessionEntity, ChatMessageEntity (ANSWERED, REFUSED), ChatCitationEntity,
    AiAuditLogEntity. ai-service: agent/agent.py RuleBasedAgent.ask, agent/rules.py match
    (SELECT_AGENT_RULE; actions refuse, kb_attribute, retrieve, respond), rag_service.ask
    (retrieve_hits, answer_policy, llm_policy, _verify_answer, REFUSAL_TEXT),
    05_retrieval.cypher ATTRIBUTE_VALUES (Claim). document-service:
    DocumentService.renderChunkPdf (GDXemNguon)."""
    a = Analysis(p, "PT_1_bce_hoi_dap")
    gd_nguon = B("GDXemNguon", ["taiLieu: UUID", "doan: String"],
                 ["moTepNguon()", "hienDoanToSang()", "dong()"])
    gd_hoi = B("GDHoiDap", ["cauHoi: String", "phienHoiThoai: UUID"],
               ["guiCauHoi()", "hienCauTraLoi()", "hienTrichDan()", "danhGia(giaTri: Integer, ghiChu: String)"])
    gd_llm = B("GiaoTiepLLM", [],
               ["sinhCauTraLoi(cauHoi: String, nguCanh: String): String",
                "kiemChung(cauHoi: String, nguCanh: String, cauTraLoi: String): Boolean"])
    dk_nguon = C("DKXemNguon", ["moTepCoToSang(taiLieu: UUID, doan: String): File"])
    dk_hoi = C("DKHoiDap",
               ["hoi(cauHoi: String, phien: UUID): KetQuaHoiDap",
                "kiemTraCauHoi(cauHoi: String): Boolean",
                "conLuot(email: String): Boolean",
                "traBoNhoDem(vaiTro: VaiTro, cauHoi: String): KetQuaHoiDap",
                "layNguCanh(phien: UUID): TinNhan[*]",
                "ghiNhatKy(ketQua: KetQuaHoiDap)",
                "danhGia(tinNhan: UUID, giaTri: Integer, ghiChu: String)"])
    dk_sl = C("DKSuyLuanTraLoi",
              ["chonLuat(cauHoi: String): LuatTacTu",
               "truyXuat(cauHoi: String, vaiTro: VaiTro[*]): DoanTrich[*]",
               "docDuKien(thuocTinh: String): DuKien[*]",
               "chonBangChung(ungVien: DoanTrich[*]): DoanTrich[*]",
               "traLoi(cauHoi: String, lichSu: TinNhan[*]): KetQuaHoiDap",
               "tuChoi(): KetQuaHoiDap"])

    # row 1: GDXemNguon - Nhân viên - GDHoiDap ... GiaoTiepLLM - LLM (y = 40: room for a
    # link that enters the actor from above)
    a.at("gd_nguon", gd_nguon, 10, 40)
    a.at("gd_hoi", gd_hoi, a.s["gd_nguon"].x + a.s["gd_nguon"].w + 200, 40)
    ax = a.s["gd_hoi"].x + a.s["gd_hoi"].w + 100
    a.actor("nv", "Nhân viên", ax, 60)
    # row 2: each control under its boundary
    y2 = a.bottom("gd_nguon", "gd_hoi") + 90
    a.at("dk_nguon", dk_nguon, 10, y2)
    x = max(a.s["gd_hoi"].x - 10, a.s["dk_nguon"].x + a.s["dk_nguon"].w + 70)
    a.at("dk_hoi", dk_hoi, x, y2)
    a.at("dk_sl", dk_sl, max(a.s["dk_hoi"].x + a.s["dk_hoi"].w + 90, ax + 40 + 90), y2)
    a.at("gd_llm", gd_llm, a.s["dk_sl"].x + 10, 40)
    a.actor("llm", "Mô hình ngôn ngữ lớn", a.s["gd_llm"].x + a.s["gd_llm"].w + 110, 60)

    # row 3: the conversation (assistant-service)
    y3 = a.bottom("dk_nguon", "dk_hoi", "dk_sl") + 150
    conv = ["nk", "nv_e", "ph", "tn", "td"]
    a.row(y3, [
        ("nk", E("NhatKyAI", ["hanhDong: String", "cauHoi: String", "trangThai: String", "moHinh: String",
                              "soKetQua: Integer", "doTreMs: Integer", "canhBao: String", "thoiDiem: DateTime"])),
        ("nv_e", E("NhanVien", ["hoTen: String", "email: String", "vaiTro: VaiTro"])),
        ("ph", E("PhienHoiThoai", ["tieuDe: String", "phamVi: String", "thoiDiemTao: DateTime",
                                   "thoiDiemCapNhat: DateTime"])),
        ("tn", E("TinNhan", ["cauHoi: String", "cauTraLoi: String", "trangThai: TrangThaiTraLoi",
                             "moHinh: String", "daKiemChung: Boolean [0..1]", "doTreMs: Integer",
                             "canhBao: String", "danhGia: Integer [0..1]", "ghiChuDanhGia: String",
                             "thoiDiemTao: DateTime"])),
        ("td", E("TrichDan", ["soThuTu: Integer", "trang: String", "duongDanMuc: String", "doanTrich: String",
                              "loaiNguon: String", "duongDanNguon: String", "mucRangBuoc: String"])),
    ], x0=70, gap=45)
    b3 = a.bottom(*conv)

    # row 4: the knowledge base (ai-service); DoanTrich right under TrichDan
    y4 = b3 + 130
    td = a.s["td"]
    dt_m = E("DoanTrich", ["maDoan: String", "noiDung: String", "trangBatDau: Integer",
                           "trangKetThuc: Integer", "duongDanMuc: String"])
    tl_m = E("TaiLieu", ["tieuDe: String", "vaiTroDuocXem: String[*]", "mucRangBuoc: String",
                         "mucNhayCam: String", "ngayHieuLuc: Date"])
    lt_m = E("LuatTacTu", ["uuTien: Integer", "dieuKien: String", "hanhDong: HanhDongTacTu"])
    dk_m = E("DuKien", ["thuocTinh: String", "giaTri: String", "donVi: String", "trangThai: String",
                        "doTinCay: Real"])
    a.at("dt", dt_m, td.x, y4)
    x = td.x - 45 - a.size(tl_m)[0]
    a.at("tl", tl_m, x, y4)
    a.at("lt", lt_m, x - 45 - a.size(lt_m)[0], y4)
    a.at("dk", dk_m, td.x + a.s["dt"].w + 45, y4)
    kb = ["lt", "tl", "dt", "dk"]
    b4 = a.bottom(*kb)

    # row 5: value types, enumerations, constraints
    y5 = b4 + 120
    end5 = a.row(y5, [
        ("kq", model("KetQuaHoiDap", "datatype",
                     ["cauTraLoi: String", "trichDan: TrichDan[*]", "moHinh: String",
                      "daKiemChung: Boolean [0..1]", "doTreMs: Integer"])),
        ("e_tt", enum("TrangThaiTraLoi", ["DA_TRA_LOI", "TU_CHOI"])),
        ("e_hd", enum("HanhDongTacTu", ["TU_CHOI", "DOC_DU_KIEN", "TRUY_XUAT", "TRA_LOI"])),
        ("e_vt", enum("VaiTro", ["NHAN_VIEN", "QUAN_LY", "HO_TRO_IT", "QUAN_TRI"])),
    ], gap=35)
    a.note("rang_buoc", "\n".join([
        "{cauHoi không rỗng, tối đa 2000 ký tự; mỗi người tối đa 30 câu hỏi một phút}",
        "{chỉ dùng DoanTrich của TaiLieu mà vai trò người hỏi được xem; QUAN_TRI xem tất cả}",
        "{luật có uuTien nhỏ nhất thỏa mọi điều kiện được kích hoạt}",
        "{không có bằng chứng đạt ngưỡng: TU_CHOI, không có trích dẫn}",
        "{trangThai = DA_TRA_LOI khi và chỉ khi có ít nhất một TrichDan}",
        "{LLM chỉ nhận đoạn có mucNhayCam được phép gửi}",
        "{ngữ cảnh: 2 lượt gần nhất của phiên; câu hỏi lặp lại lấy từ bộ nhớ đệm 24 giờ}",
        "{danhGia ∈ {1, −1}, chỉ chủ phiên được đánh giá}"]),
        end5 + 45, y5, 560, 150)

    # actors and boundaries (VP misdraws any line that enters an actor other than from
    # its left, so the actor talks to GDHoiDap only, which opens GDXemNguon; nothing
    # is routed above row 1 either)
    a.talk("nv", "gd_hoi")
    # a citation opens the source: under row 1, into the bottom of GDXemNguon
    a.under("gd_hoi", "gd_nguon", a.bottom("gd_hoi", "gd_nguon") + 25, 0.12, 0.8, kind="Dependency")
    a.talk("llm", "gd_llm")
    for gd, dk in (("gd_nguon", "dk_nguon"), ("gd_hoi", "dk_hoi")):
        a.dep(gd, dk, y2 - 40, 0.4, (a.x(gd, 0.4) - a.s[dk].x) / a.s[dk].w)
    a.up("dk_sl", "gd_llm", (a.x("gd_llm", 0.4) - a.s["dk_sl"].x) / a.s["dk_sl"].w, 0.4)
    # assistant-service calls ai-service: under row 2, into the bottom of DKSuyLuanTraLoi
    b2 = a.bottom("dk_nguon", "dk_hoi", "dk_sl")
    a.under("dk_hoi", "dk_sl", b2 + 30, 0.85, 0.15, kind="Dependency")

    # controls -> entities: DKHoiDap above row 3; DKXemNguon down the left margin and
    # DKSuyLuanTraLoi down the right of row 3, both into row 4 under row 3's links
    a.bus("dk_hoi", conv, y3 - 50, 0.5, 0.5)
    # into DoanTrich left and right of the association from TrichDan (at 0.5)
    for t, f in (("tl", 0.6), ("dt", 0.85)):
        a.drop("dk_nguon", t, 30, b3 + 60, f)
    for t in kb:
        a.drop("dk_sl", t, a.x("dk_sl", 0.85), b3 + 90, 0.2 if t == "dt" else 0.4)

    # associations
    a.under("nv_e", "ph", b3 + 30, 0.7, 0.2, ("", "1"), ("", "0..*"), "sở hữu")
    a.under("ph", "tn", b3 + 30, 0.7, 0.2, ("", "1"), ("", "0..*"), "gồm", agg="Composited")
    a.under("tn", "td", b3 + 30, 0.7, 0.2, ("", "1"), ("", "0..*"), "trích dẫn", agg="Composited")
    a.vertical("td", "dt", 0.5, ("", "0..*"), ("", "1"), "dẫn tới")
    a.under("tl", "dt", b4 + 30, 0.6, 0.2, ("", "1"), ("", "1..*"), "chứa", agg="Composited")
    a.under("dt", "dk", b4 + 30, 0.75, 0.3, ("", "1"), ("", "0..*"), "khẳng định")
    return a.cd


# ---------------------------------------------------------------- Đăng nhập
def pt_login(p):
    """Đăng nhập. identity-service: auth/AuthService.login, JwtService.generateToken
    (jwt.expiration = 3 600 000 ms), user/AccountCheckController.check (called by
    api-gateway AccountCheckFilter for every request: issuedBeforePasswordChange,
    allowedBeforePasswordChange), user/ProfileService.changePassword, PasswordPolicy.check,
    reset/PasswordResetService.request (HOURLY_LIMIT = 3), PasswordResetRequestEntity
    (PENDING, DONE, REJECTED), user/User.java; frontend: LoginPage (dialog "Quên mật
    khẩu"), ChangePasswordPage."""
    a = Analysis(p, "PT_5_bce_dang_nhap")
    gd_doi = B("GDDoiMatKhau", ["matKhauHienTai: String", "matKhauMoi: String", "nhapLai: String"],
               ["luu()"])
    gd_dn = B("GDDangNhap", ["email: String", "matKhau: String", "ghiChuQuenMatKhau: String"],
              ["dangNhap()", "moQuenMatKhau()", "guiYeuCauDatLai()", "hienLoi(thongBao: String)"])
    dk_doi = C("DKDoiMatKhau", ["kiemTraMatKhauMoi(matKhau: String): Boolean",
                                "doiMatKhau(matKhauHienTai: String, matKhauMoi: String): MaTruyCap"])
    dk_dn = C("DKDangNhap", ["dangNhap(email: String, matKhau: String): MaTruyCap",
                             "capMaTruyCap(nhanVien: NhanVien): MaTruyCap",
                             "kiemTraPhien(ma: MaTruyCap, duongDan: String): Boolean",
                             "yeuCauDatLaiMatKhau(email: String, ghiChu: String)"])

    # row 1: GDDoiMatKhau, GDDangNhap - Nhân viên (lines may only enter an actor from its left)
    a.at("gd_doi", gd_doi, 10, 10)
    a.at("gd_dn", gd_dn, max(a.s["gd_doi"].x + a.s["gd_doi"].w + 260, 10 + a.size(dk_doi)[0] + 90), 10)
    ax = a.s["gd_dn"].x + a.s["gd_dn"].w + 100
    a.actor("nv", "Nhân viên", ax, 30)
    # row 2
    y2 = a.bottom("gd_doi", "gd_dn") + 100
    a.at("dk_doi", dk_doi, 10, y2)
    a.at("dk_dn", dk_dn, max(a.s["gd_dn"].x - 10, a.s["dk_doi"].x + a.s["dk_doi"].w + 80), y2)
    # row 3
    y3 = a.bottom("dk_doi", "dk_dn") + 150
    a.row(y3, [
        ("nv_e", E("NhanVien", ["hoTen: String", "email: String", "matKhauBam: String", "vaiTro: VaiTro",
                                "dangHoatDong: Boolean", "phaiDoiMatKhau: Boolean",
                                "thoiDiemDoiMatKhau: DateTime [0..1]"])),
        ("yc", E("YeuCauDatLaiMatKhau", ["ghiChu: String", "trangThai: TrangThaiYeuCau",
                                         "thoiDiemYeuCau: DateTime", "nguoiXuLy: String",
                                         "thoiDiemXuLy: DateTime", "ghiChuXuLy: String"])),
        ("tb", E("ThongBao", ["tieuDe: String", "noiDung: String", "duongDan: String", "daDoc: Boolean"])),
    ], x0=60, gap=110)
    b3 = a.bottom("nv_e", "yc", "tb")
    # row 4
    y4 = b3 + 130
    end4 = a.row(y4, [
        ("ma", model("MaTruyCap", "datatype", ["maNhanVien: UUID", "email: String", "hoTen: String",
                                                "vaiTro: VaiTro", "phatHanhLuc: DateTime",
                                                "hetHanLuc: DateTime"])),
        ("e_vt", enum("VaiTro", ["NHAN_VIEN", "QUAN_LY", "HO_TRO_IT", "QUAN_TRI"])),
        ("e_yc", enum("TrangThaiYeuCau", ["CHO_XU_LY", "DA_XU_LY", "TU_CHOI"])),
    ], gap=35)
    a.note("rang_buoc", "\n".join([
        "{sai email hoặc mật khẩu: cùng một thông báo lỗi}",
        "{dangHoatDong = false: không đăng nhập được, mã đã cấp bị từ chối}",
        "{hetHanLuc = phatHanhLuc + 1 giờ}",
        "{mã phát hành trước thoiDiemDoiMatKhau, hoặc vaiTro khác vai trò hiện tại: bị từ chối}",
        "{phaiDoiMatKhau = true: chỉ được đổi mật khẩu, xem hồ sơ, đăng xuất}",
        "{mật khẩu mới ≥ 8 ký tự, có chữ và số, không khoảng trắng đầu cuối, khác mật khẩu cũ}",
        "{quên mật khẩu: tối đa 3 yêu cầu một giờ, một yêu cầu CHO_XU_LY mỗi người; email lạ "
        "hoặc bị khóa được trả lời như email đúng}"]),
        end4 + 45, y4, 540, 150)

    a.talk("nv", "gd_dn")
    # must change password: the sign-in screen opens GDDoiMatKhau (under row 1)
    a.under("gd_dn", "gd_doi", a.bottom("gd_dn", "gd_doi") + 25, 0.12, 0.8, kind="Dependency")
    for gd, dk in (("gd_doi", "dk_doi"), ("gd_dn", "dk_dn")):
        a.dep(gd, dk, y2 - 40, 0.4, (a.x(gd, 0.4) - a.s[dk].x) / a.s[dk].w)
    a.bus("dk_doi", ["nv_e"], y3 - 90, 0.5, 0.3)
    a.bus("dk_dn", ["nv_e", "yc", "tb"], y3 - 50, 0.5, 0.6)
    a.under("nv_e", "yc", b3 + 30, 0.7, 0.2, ("", "1"), ("", "0..*"), "gửi")
    a.under("nv_e", "tb", b3 + 70, 0.4, 0.5, ("", "1"), ("", "0..*"), "nhận")
    return a.cd


# ------------------------------------------------------------- Yêu cầu IT
def pt_it_request(p):
    """Gửi và xử lý yêu cầu IT. workplace-service: ticket/TicketService.classify,
    create (IT-<năm>-<số>), assign, suggestions, resolve, close, reopen, reclassify,
    attach, history (HANDLERS = IT_SUPPORT, ADMIN); TicketEntity (OPEN, IN_PROGRESS,
    RESOLVED, CLOSED, REOPENED); TicketDtos (CATEGORIES, PRIORITIES, @NotBlank,
    @Size); TicketAttachmentStore (MAX_BYTES 10 MB, TYPES); approval/ApprovalEntity;
    notification; ai-service /api/v1/tickets/classify, /api/v1/tickets/suggest;
    frontend: TicketsPage, TicketQueuePage."""
    a = Analysis(p, "PT_7_bce_yeu_cau_it")
    gd_yc = B("GDYeuCauIT", ["tieuDe: String", "moTa: String", "nhom: NhomSuCo", "mucUuTien: MucUuTien",
                             "tep: File"],
              ["phanTichAI()", "guiYeuCau()", "dinhKemTep()", "xacNhanDong(maYeuCau: UUID)",
               "moLai(maYeuCau: UUID)", "xemLichSu(maYeuCau: UUID)"])
    gd_ai = B("GiaoTiepDichVuAI", [],
              ["phanLoai(tieuDe: String, moTa: String): KetQuaPhanLoai",
               "goiYXuLy(yeuCau: YeuCauIT, vaiTro: VaiTro[*]): GoiYXuLy"])
    gd_xl = B("GDXuLyYeuCauIT", ["cachXuLy: String", "lyDoPhanLoaiLai: String"],
              ["hienHangDoi()", "tiepNhan(maYeuCau: UUID)", "xemGoiY(maYeuCau: UUID)",
               "phanLoaiLai(maYeuCau: UUID)", "xuLyXong(maYeuCau: UUID)"])
    dk_gui = C("DKGuiYeuCauIT",
               ["deXuatPhanLoai(tieuDe: String, moTa: String): KetQuaPhanLoai",
                "taoYeuCau(tieuDe: String, moTa: String, nhom: NhomSuCo, mucUuTien: MucUuTien, deXuat: KetQuaPhanLoai): YeuCauIT",
                "dinhKem(maYeuCau: UUID, tep: File): YeuCauIT",
                "dong(maYeuCau: UUID): YeuCauIT",
                "moLai(maYeuCau: UUID): YeuCauIT",
                "xemLichSu(maYeuCau: UUID): LuotQuyetDinh[*]"])
    dk_xl = C("DKXuLyYeuCauIT",
              ["layHangDoi(trangThai: TrangThaiYeuCauIT, mucUuTien: MucUuTien): YeuCauIT[*]",
               "tiepNhan(maYeuCau: UUID): YeuCauIT",
               "goiY(maYeuCau: UUID): GoiYXuLy",
               "phanLoaiLai(maYeuCau: UUID, nhom: NhomSuCo, mucUuTien: MucUuTien, lyDo: String): YeuCauIT",
               "xuLyXong(maYeuCau: UUID, cachXuLy: String): YeuCauIT"])

    # row 2 first: the two controls; row 1: a boundary over each and the AI one between
    y2 = 10 + max(a.size(m)[1] for m in (gd_yc, gd_ai, gd_xl)) + 100
    a.at("dk_gui", dk_gui, 10, y2)
    w_gui = a.s["dk_gui"].w
    a.at("gd_yc", gd_yc, 20, 10)
    a.actor("nv", "Nhân viên", a.s["gd_yc"].x + a.s["gd_yc"].w + 90, 30)
    a.at("gd_ai", gd_ai, a.s["nv"].x + 40 + 110, 10)
    a.actor("ai", "Dịch vụ AI", a.s["gd_ai"].x + a.s["gd_ai"].w + 90, 30)
    a.at("gd_xl", gd_xl, max(a.s["ai"].x + 40 + 110, 10 + w_gui + 120), 10)
    a.actor("it", "Hỗ trợ IT", a.s["gd_xl"].x + a.s["gd_xl"].w + 90, 30)
    a.at("dk_xl", dk_xl, a.s["gd_xl"].x - 10, y2)

    # row 3: entities
    y3 = a.bottom("dk_gui", "dk_xl") + 150
    ents = ["tb", "nv_e", "yc", "tep", "luot"]
    a.row(y3, [
        ("tb", E("ThongBao", ["tieuDe: String", "noiDung: String", "duongDan: String", "daDoc: Boolean"])),
        ("nv_e", E("NhanVien", ["hoTen: String", "email: String", "vaiTro: VaiTro", "phongBan: String",
                                "dangHoatDong: Boolean"])),
        ("yc", E("YeuCauIT", ["maYeuCau: String", "tieuDe: String", "moTa: String", "nhom: NhomSuCo",
                              "mucUuTien: MucUuTien", "nhomAI: NhomSuCo", "mucUuTienAI: MucUuTien",
                              "doTinCayAI: Real", "trangThai: TrangThaiYeuCauIT", "cachXuLy: String",
                              "thoiDiemTao: DateTime", "thoiDiemTiepNhan: DateTime",
                              "thoiDiemXuLy: DateTime", "thoiDiemDong: DateTime"])),
        ("tep", E("TepDinhKem", ["tenTep: String", "duongDan: String", "kichThuoc: Integer",
                                 "loaiTep: String"])),
        ("luot", E("LuotQuyetDinh", ["loaiYeuCau: String", "quyetDinh: String", "ghiChu: String",
                                     "thoiDiem: DateTime"])),
    ], x0=30, gap=90)
    b3 = a.bottom(*ents)

    # row 4: value types, enumerations, constraints
    y4 = b3 + 170
    end4 = a.row(y4, [
        ("kq", model("KetQuaPhanLoai", "datatype", ["nhom: NhomSuCo", "mucUuTien: MucUuTien",
                                                     "doTinCay: Real", "nguon: String"])),
        ("gy", model("GoiYXuLy", "datatype", ["cacBuoc: String[*]", "trichDan: String[*]", "nguon: String"])),
        ("e_tt", enum("TrangThaiYeuCauIT", ["MOI", "DANG_XU_LY", "DA_XU_LY", "DA_DONG", "MO_LAI"])),
        ("e_nh", enum("NhomSuCo", ["MANG", "PHAN_CUNG", "PHAN_MEM", "TAI_KHOAN", "KHAC", "CHUA_PHAN_LOAI"])),
        ("e_mu", enum("MucUuTien", ["THAP", "TRUNG_BINH", "CAO", "KHAN_CAP"])),
    ], gap=30)
    a.note("rang_buoc", "\n".join([
        "{maYeuCau = IT-<năm>-<số thứ tự 4 chữ số>; tieuDe ≤ 300, moTa ≤ 5000 ký tự, không rỗng}",
        "{AI không trả lời: đề xuất CHUA_PHAN_LOAI, TRUNG_BINH; nhom lưu CHUA_PHAN_LOAI thành KHAC}",
        "{tệp ≤ 10 MB: png, jpg, jpeg, pdf, txt, log, docx, xlsx; chỉ người gửi đính kèm, tệp mới thay tệp cũ}",
        "{chỉ HO_TRO_IT, QUAN_TRI tiếp nhận, xử lý, phân loại lại; yêu cầu DANG_XU_LY thuộc một người}",
        "{xuLyXong khi DANG_XU_LY, bởi người tiếp nhận hoặc QUAN_TRI; cachXuLy bắt buộc}",
        "{dong khi DA_XU_LY, bởi người gửi hoặc bộ phận IT; moLai chỉ người gửi, khi DA_XU_LY hoặc DA_DONG}",
        "{gợi ý xử lý chỉ dùng tài liệu mà vai trò người xử lý được xem}"]),
        end4 + 40, y4, 640, 140)

    for act, gd in (("nv", "gd_yc"), ("ai", "gd_ai"), ("it", "gd_xl")):
        a.talk(act, gd)
    for gd, dk, f in (("gd_yc", "dk_gui", 0.4), ("gd_xl", "dk_xl", 0.6)):
        a.dep(gd, dk, y2 - 40, f, (a.x(gd, f) - a.s[dk].x) / a.s[dk].w)
    # both controls use the AI boundary between them
    a.up("dk_gui", "gd_ai", 0.92, 0.3)
    a.up("dk_xl", "gd_ai", 0.04, 0.7)

    a.bus("dk_gui", ["nv_e", "yc", "tep", "luot"], y3 - 90, 0.5, 0.35)
    a.bus("dk_xl", ["tb", "nv_e", "yc", "luot"], y3 - 50, 0.5, 0.65)
    a.under("nv_e", "tb", b3 + 30, 0.15, 0.6, ("", "1"), ("", "0..*"), "nhận")
    a.under("nv_e", "yc", b3 + 30, 0.8, 0.15, ("", "1"), ("", "0..*"), "gửi")
    a.under("nv_e", "yc", b3 + 75, 0.6, 0.3, ("", "0..1"), ("", "0..*"), "tiếp nhận")
    a.under("yc", "tep", b3 + 30, 0.8, 0.2, ("", "1"), ("", "0..1"), "đính kèm", agg="Composited")
    a.under("yc", "luot", b3 + 75, 0.65, 0.3, ("", "1"), ("", "0..*"), "lịch sử", agg="Composited")
    a.under("nv_e", "luot", b3 + 120, 0.4, 0.6, ("", "1"), ("", "0..*"), "thực hiện")
    return a.cd


# ------------------------------------------------ entities of the whole system
def pt_entities(p):
    """Every entity class of the five analysis diagrams in one picture: key attributes
    only (the full lists are in PT_1, PT_2, PT_5, PT_6, PT_7), every association with its
    name, multiplicities and composition. Sources as in those diagrams, plus
    assistant-service chat/QaSuggestionEntity (PENDING, ACCEPTED, REJECTED) and
    identity-service user/UserService.setManager (no self, MANAGER only, no cycle)."""
    a = Analysis(p, "PT_4_lop_thuc_the")
    # row 1: answering and knowledge
    a.row(10, [
        ("dx", E("DeXuatHoiDap", ["cauHoi: String", "cauTraLoi: String", "trangThai: String",
                                  "nguoiDuyet: String"])),
        ("tn", E("TinNhan", ["cauHoi: String", "cauTraLoi: String", "trangThai: TrangThaiTraLoi",
                             "danhGia: Integer [0..1]"])),
        ("td", E("TrichDan", ["soThuTu: Integer", "trang: String", "doanTrich: String"])),
        ("dt", E("DoanTrich", ["maDoan: String", "noiDung: String", "trangBatDau: Integer",
                               "duongDanMuc: String"])),
        ("dk", E("DuKien", ["thuocTinh: String", "giaTri: String", "trangThai: String"])),
        ("tv", E("TacVuNap", ["loai: LoaiTacVu", "trangThai: TrangThaiXuLy", "buoc: Integer"])),
    ], x0=10, gap=70)
    r1 = ["dx", "tn", "td", "dt", "dk", "tv"]
    b1 = a.bottom(*r1)

    # row 2: the hub; PhienHoiThoai under TinNhan, PhienBanTaiLieu under TacVuNap
    y2 = b1 + 190
    tn = a.s["tn"]
    ph_m = E("PhienHoiThoai", ["tieuDe: String", "phamVi: String", "thoiDiemTao: DateTime"])
    a.at("ph", ph_m, tn.x + tn.w // 2 - int(a.size(ph_m)[0] * 0.4), y2)
    a.at("nv_e", E("NhanVien", ["hoTen: String", "email: String", "vaiTro: VaiTro", "phongBan: String",
                                "dangHoatDong: Boolean", "quanLyTrucTiep: NhanVien [0..1]"]),
         a.s["ph"].x + a.s["ph"].w + 90, y2)
    a.at("tl", E("TaiLieu", ["maTaiLieu: String", "tieuDe: String", "vaiTroDuocXem: String[*]",
                             "mucNhayCam: String", "trangThai: TrangThaiTaiLieu"]),
         a.s["nv_e"].x + a.s["nv_e"].w + 90, y2)
    pb_m = E("PhienBanTaiLieu", ["soPhienBan: Integer", "trangThaiXuLy: TrangThaiXuLy",
                                 "trangThaiDuyet: TrangThaiDuyet", "laHienHanh: Boolean", "maBam: String"])
    a.at("pb", pb_m, max(a.s["tl"].x + a.s["tl"].w + 90, a.s["dk"].x + a.s["dk"].w // 2), y2)
    r2 = ["ph", "nv_e", "tl", "pb"]
    b2 = a.bottom(*r2)

    # row 3: workplace, sign-in and audit
    y3 = b2 + 260
    a.row(y3, [
        ("mk", E("YeuCauDatLaiMatKhau", ["ghiChu: String", "trangThai: TrangThaiYeuCau",
                                         "thoiDiemYeuCau: DateTime"])),
        ("nk", E("NhatKyAI", ["hanhDong: String", "cauHoi: String", "trangThai: String", "doTreMs: Integer"])),
        ("tb", E("ThongBao", ["tieuDe: String", "noiDung: String", "daDoc: Boolean"])),
        ("don", E("DonNghiPhep", ["ngayBatDau: Date", "ngayKetThuc: Date", "soNgayLamViec: Real",
                                  "trangThai: TrangThaiDon"])),
        ("luot", E("LuotQuyetDinh", ["loaiYeuCau: String", "quyetDinh: String", "ghiChu: String",
                                     "thoiDiem: DateTime"])),
        ("it", E("YeuCauIT", ["maYeuCau: String", "nhom: NhomSuCo", "mucUuTien: MucUuTien",
                              "trangThai: TrangThaiYeuCauIT"])),
        ("tep", E("TepDinhKem", ["tenTep: String", "kichThuoc: Integer", "loaiTep: String"])),
    ], x0=10, gap=55)
    r3 = ["mk", "nk", "tb", "don", "luot", "it", "tep"]
    b3 = a.bottom(*r3)
    a.note("rang_buoc", "\n".join([
        "{quanLyTrucTiep ≠ chính nhân viên đó; có vaiTro = QUAN_LY; không tạo vòng quản lý}",
        "{mỗi LuotQuyetDinh thuộc đúng một DonNghiPhep hoặc một YeuCauIT}",
        "{mỗi TaiLieu có đúng một PhienBanTaiLieu laHienHanh}"]),
        10, b3 + 90, 560, 70)

    # row 1, under the row
    a.under("dx", "tn", b1 + 30, 0.8, 0.15, ("", "0..1"), ("", "1"), "lấy từ")
    a.under("tn", "td", b1 + 30, 0.8, 0.15, ("", "1"), ("", "0..*"), "trích dẫn", agg="Composited")
    a.under("td", "dt", b1 + 30, 0.75, 0.15, ("", "0..*"), ("", "1"), "dẫn tới")
    a.under("dt", "dk", b1 + 30, 0.8, 0.15, ("", "1"), ("", "0..*"), "khẳng định")
    # row 2 to row 1: the whole is below its part
    x = a.x("tn", 0.5)
    a.path("ph", "tn", [(x, y2), ((x, (y2 + b1) // 2)), (x, b1)], ("", "1"), ("", "0..*"), "gồm",
           "Composited", label_at=(x + 8, b1 + 40))
    # TacVuNap runs higher than DoanTrich: its drop is right of the other one
    for t, f, lvl, name, agg, te in (("dt", 0.62, b1 + 75, "chia thành", "Composited", "0..*"),
                                     ("tv", 0.86, b1 + 45, "được xử lý qua", "", "0..*")):
        px, tx = a.x("pb", f), a.x(t, 0.5)
        a.path("pb", t, [(px, y2), (px, lvl), (tx, lvl), (tx, b1)], ("", "1"), ("", te), name, agg)
    # row 2: every link under the row (VP misplaces links routed over a row); NhanVien's
    # from the ends of its bottom edge, leaving the middle for the links to row 3
    a.under("tl", "pb", b2 + 25, 0.8, 0.12, ("", "1"), ("", "1..*"), "gồm", agg="Composited")
    a.under("nv_e", "ph", b2 + 25, 0.04, 0.8, ("", "1"), ("", "0..*"), "sở hữu")
    a.under("nv_e", "tl", b2 + 25, 0.9, 0.15, ("", "0..1"), ("", "0..*"), "phụ trách")
    a.under("nv_e", "pb", b2 + 50, 0.8, 0.3, ("", "1"), ("", "0..*"), "tải lên")
    a.under("nv_e", "pb", b2 + 75, 0.7, 0.45, ("", "0..1"), ("", "0..*"), "duyệt")
    # NhanVien down to row 3
    a.fan("nv_e", [(t, ("", se), ("", te), n, g, f) for t, se, te, n, g, f in [
        ("mk", "1", "0..*", "gửi", "", 0.5),
        ("nk", "1", "0..*", "phát sinh", "", 0.5),
        ("tb", "1", "0..*", "nhận", "", 0.5),
        ("don", "1", "0..*", "gửi", "", 0.3),
        ("don", "0..1", "0..*", "duyệt", "", 0.65),
        ("luot", "1", "0..*", "quyết định", "", 0.5),
        ("it", "1", "0..*", "gửi", "", 0.3),
        ("it", "0..1", "0..*", "tiếp nhận", "", 0.6)]], b2 + 105, lo=0.1, hi=0.6)
    # row 3, under the row
    a.under("don", "luot", b3 + 30, 0.85, 0.2, ("", "1"), ("", "0..*"), "lịch sử", agg="Composited")
    a.under("it", "luot", b3 + 30, 0.15, 0.8, ("", "1"), ("", "0..*"), "lịch sử", agg="Composited")
    a.under("it", "tep", b3 + 30, 0.85, 0.2, ("", "1"), ("", "0..1"), "đính kèm", agg="Composited")
    return a.cd


def _all_params(build):
    """Analysis operations show all their parameters (at most 5); the design diagrams
    built after them keep classgen's shorter default."""
    @functools.wraps(build)
    def run(p):
        old, classgen.MAX_PARAMS = classgen.MAX_PARAMS, 5
        try:
            return build(p)
        finally:
            classgen.MAX_PARAMS = old
    return run


DIAGRAMS = [_all_params(f) for f in (pt_question, pt_document, pt_entities, pt_login, pt_leave, pt_it_request)]
