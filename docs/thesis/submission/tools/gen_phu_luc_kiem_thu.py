"""Appendix D.4 to D.6 from the result files: functional cases, automated test files, the 100 questions.

    python tools/gen_phu_luc_kiem_thu.py        (then renumber_rut_gon.py, build_rut_gon.py)

Everything from the heading "### D.4." to the end of rut_gon/phu_luc.md is written by this script,
so the appendix always shows the last run and never a number typed by hand.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE.parents[2] / "ai-service/data/eval"
APPENDIX = HERE / "rut_gon/phu_luc.md"
RUN = "20261214"
number = iter(range(201, 400))
out = []


def cell(text, limit=0):
    text = re.sub(r"\s+", " ", str(text).replace("**", "").replace("|", "/").replace("> ", "")).strip()
    text = re.sub(r" \.(?=\s|$)", ".", re.sub(r"\[\d\]", "", text))
    if limit and len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
    return text


def table(head, rows, caption, align=None):
    out.append("| " + " | ".join(head) + " |")
    out.append("| " + " | ".join(align or [":---"] * len(head)) + " |")
    out.extend("| " + " | ".join(str(c) for c in r) + " |" for r in rows)
    out.append("")
    out.append(f"*Bảng D.{next(number)}. {caption}.*")
    out.append("")


def pieces(rows, size):
    count = -(-len(rows) // size)
    size = -(-len(rows) // count)
    return [rows[i:i + size] for i in range(0, len(rows), size)]


# ---------------------------------------------------------------- functional cases
cases = json.loads((DATA / "results/functional_cases.json").read_text(encoding="utf-8"))
ok = sum(c["passed"] for c in cases)
out += ["### D.4. Các ca kiểm thử chức năng", "",
        f"{len(cases)} ca chạy qua cửa vào của hệ thống trên một bản sao dữ liệu: {ok} ca đạt, {len(cases) - ok} ca không đạt. "
        "Cột “Kết quả thật” là trả lời của hệ thống, câu dài được cắt bớt.", ""]
names = {"DN": "đăng nhập và tài khoản", "TL": "tải lên và duyệt tài liệu", "HD": "hỏi đáp", "NP": "nghỉ phép",
         "IT": "yêu cầu hỗ trợ IT", "CV": "công việc và giờ làm", "DG": "đánh giá định kỳ"}
for key, title in names.items():
    mine = sorted((c for c in cases if c["id"].startswith(key)), key=lambda c: c["id"])
    parts = pieces(mine, 6)
    for i, part in enumerate(parts, 1):
        table(["Mã", "Mục đích và dữ liệu vào", "Mong đợi", "Kết quả thật", "Đạt"],
              [(c["id"], cell(c["purpose"]) + ". " + cell(c["input"], 110), cell(c["expected"]), cell(c["actual"], 150),
                "Có" if c["passed"] else "Không") for c in part],
              f"Ca kiểm thử {title}" + (f", phần {i}" if len(parts) > 1 else ""))

# ---------------------------------------------------------------- automated tests
auto = json.loads((DATA / "results/automated_tests.json").read_text(encoding="utf-8"))
out += ["### D.5. Các tệp kiểm thử tự động", "",
        f"{auto['total']} ca trong {len(auto['files'])} tệp, {auto['failed']} ca lỗi.", ""]
by = defaultdict(list)
for component, name, count, bad, skipped, seconds in auto["files"]:
    by[component].append((re.sub(r"\.test\.tsx?$", "", name), count))
small = [c for c in by if len(by[c]) < 6]
groups = [(c, [(n, k) for n, k in by[c]]) for c in by if c not in small]
groups.append((", ".join(small), [(n, k) for c in small for n, k in by[c]]))
for component, files in groups:
    parts = pieces(files, 44)
    for i, part in enumerate(parts, 1):
        half = -(-len(part) // 2)
        rows = [(f"`{a[0]}`", a[1], f"`{b[0]}`" if b else "", b[1] if b else "")
                for a, b in zip(part[:half], part[half:] + [None] * (2 * half - len(part)))]
        table(["Tệp", "Số ca", "Tệp", "Số ca"], rows,
              f"Tệp kiểm thử của {component}" + (f", phần {i}" if len(parts) > 1 else "") + f" ({sum(k for _, k in files)} ca)",
              [":---", "---:", ":---", "---:"])

# ---------------------------------------------------------------- the 100 questions
gold = {q["id"]: q for q in json.loads((DATA / "eval_questions_kb.json").read_text(encoding="utf-8"))}
runs = {m: {q["question_id"]: q for q in json.loads((DATA / f"results/kb_{m}_{RUN}.json").read_text(encoding="utf-8"))["summary"]["questions"]}
        for m in ("flat_rag", "graph_rag", "hybrid_rag", "agent")}
out += ["### D.6. Bộ 100 câu hỏi và kết quả từng câu", "",
        "Đ: đạt, S: sai. Hạng là thứ hạng của đoạn chuẩn trong danh sách ứng viên của Agent; “–” là câu ngoài phạm vi, không có đoạn chuẩn.", ""]
titles = {"goc_26_cau": "câu tự nhiên", "dieu_khoan_upload": "điều khoản, tài liệu tải lên", "dieu_khoan_kb1": "điều khoản, KB1",
          "kb2_web": "mốc thời gian, KB2", "thuoc_tinh": "thuộc tính và ngoài phạm vi"}
groups = defaultdict(list)
for qid, q in gold.items():
    groups["thuoc_tinh" if q["group"] == "out_of_scope" else q["group"]].append(qid)
for key, title in titles.items():
    parts = pieces(sorted(groups[key]), 16 if key == "thuoc_tinh" else 12)
    for i, part in enumerate(parts, 1):
        rows = []
        for qid in part:
            rank = runs["agent"][qid].get("retrieval_rank")
            rows.append((qid, cell(gold[qid]["question"]),
                         *("Đ" if runs[m][qid]["is_passed"] else "S" for m in runs),
                         rank if rank else "–"))
        table(["Mã", "Câu hỏi", "Vector", "Đồ thị", "Hybrid", "Agent", "Hạng"], rows,
              f"Kết quả nhóm {title}" + (f", phần {i}" if len(parts) > 1 else ""),
              [":---", ":---", ":---:", ":---:", ":---:", ":---:", "---:"])

text = APPENDIX.read_text(encoding="utf-8")
text = text.split("### D.4.")[0].rstrip("\n") + "\n\n" + "\n".join(out).rstrip("\n") + "\n"
APPENDIX.write_text(text, encoding="utf-8", newline="\n")
print("appendix D.4-D.6:", len(cases), "cases,", len(auto["files"]), "files,", len(gold), "questions")
