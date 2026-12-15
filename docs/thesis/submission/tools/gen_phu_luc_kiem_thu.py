"""Appendix D.4 and D.6 from the result files: functional cases and the 100 questions counted per group (D.5 kept as written).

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

# ---------------------------------------------------------------- D.5 is written by hand (counts per component)
auto = json.loads((DATA / "results/automated_tests.json").read_text(encoding="utf-8"))

# ---------------------------------------------------------------- the 100 questions, counted per group
gold = {q["id"]: q for q in json.loads((DATA / "eval_questions_kb.json").read_text(encoding="utf-8"))}
runs = {m: {q["question_id"]: q for q in json.loads((DATA / f"results/kb_{m}_{RUN}.json").read_text(encoding="utf-8"))["summary"]["questions"]}
        for m in ("flat_rag", "graph_rag", "hybrid_rag", "agent")}
d6 = ["### D.6. Kết quả bộ 100 câu hỏi theo nhóm", "",
      "Bảng dưới đây đếm số câu đạt của từng cấu hình trong mỗi nhóm câu. Danh sách đủ 100 câu và kết quả từng câu "
      "nằm trong mã nguồn, thư mục `ai-service/data/eval`: câu hỏi ở tệp `eval_questions_kb.json`, "
      "kết quả từng lần chạy ở thư mục `results`.", ""]
titles = {"goc_26_cau": "Câu tự nhiên", "dieu_khoan_upload": "Điều khoản, tài liệu tải lên", "dieu_khoan_kb1": "Điều khoản, KB1",
          "kb2_web": "Mốc thời gian, KB2", "thuoc_tinh": "Thuộc tính và ngoài phạm vi"}
groups = defaultdict(list)
for qid, q in gold.items():
    groups["thuoc_tinh" if q["group"] == "out_of_scope" else q["group"]].append(qid)
rows, total = [], [0] * 5
for key, title in titles.items():
    c = [len(groups[key])] + [sum(runs[m][q]["is_passed"] for q in groups[key]) for m in runs]
    total = [x + y for x, y in zip(total, c)]
    rows.append((title, *c))
rows.append(("Tổng", *total))
out_d6 = out
out = d6
table(["Nhóm câu", "Số câu", "Vector", "Đồ thị", "Hybrid", "Agent"], rows,
      "Số câu đạt theo nhóm và cấu hình", [":---", "---:", "---:", "---:", "---:", "---:"])
out = out_d6

text = APPENDIX.read_text(encoding="utf-8")
head, rest = text.split("### D.4.")
d5 = "### D.5." + rest.split("### D.5.")[1].split("### D.6.")[0]
tail = rest.split("### D.6.")[1]
tail = tail[tail.index("\n### ") + 1:] if "\n### " in tail else ""
text = (head.rstrip("\n") + "\n\n" + "\n".join(out).rstrip("\n") + "\n\n" + d5.rstrip("\n") + "\n\n"
        + "\n".join(d6).rstrip("\n") + "\n" + ("\n" + tail if tail else ""))
APPENDIX.write_text(text, encoding="utf-8", newline="\n")
print("appendix D.4-D.6:", len(cases), "cases,", len(auto["files"]), "files,", len(gold), "questions")
