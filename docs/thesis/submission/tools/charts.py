"""Result charts of the thesis (PNG, 300 dpi) from the numbers of its tables.

Hình 3.x  quality (Recall@1, @10) and query time of the four embedding models: models_ab.json.
Hình 3.x  MRR of the four embedding models alone (A) and with the cross-encoder (AB): Bảng 3.4, 3.5.
Hình 6.x  pass rate of each question group against its floor on the 100-question set (13/12/2026).

Colours: one blue hue, light for "before" and dark for "after" (an ordinal pair, so it
also reads in grey print); the floor is a near-black tick. Run from the submission folder:
    python tools/charts.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets" / "charts"
INK, INK_2, GRID = "#191919", "#666666", "#e6e6e6"
LIGHT, DARK, BAR = "#84b9f3", "#1b64be", "#257de0"
CM = 1 / 2.54

plt.rcParams.update({
    "font.family": "Times New Roman", "font.size": 11, "axes.edgecolor": INK_2,
    "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300,
})


def vn(x, digits=3):
    return f"{x:.{digits}f}".replace(".", ",")


def mrr_chart(path):
    models = ["MiniLM-L12", "BKAI", "E5-Small", "E5-Base"]
    a = [0.556, 0.631, 0.806, 0.787]
    ab = [0.713, 0.732, 0.829, 0.770]
    fig, ax = plt.subplots(figsize=(15 * CM, 7.2 * CM))
    w, gap = 0.36, 0.02
    xs = range(len(models))
    for i, (va, vab) in enumerate(zip(a, ab)):
        for x, v, c in ((i - w / 2 - gap / 2, va, LIGHT), (i + w / 2 + gap / 2, vab, DARK)):
            ax.bar(x, v, w, color=c, zorder=2)
            ax.text(x, v + 0.015, vn(v), ha="center", va="bottom", fontsize=10, color=INK)
    ax.set_xticks(list(xs), models)
    ax.set_ylim(0, 1)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], [vn(t, 1) for t in [0, 0.2, 0.4, 0.6, 0.8, 1.0]])
    ax.set_ylabel("MRR")
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.tick_params(axis="x", length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=LIGHT), plt.Rectangle((0, 0), 1, 1, color=DARK)]
    fig.legend(handles, ["Mô hình A (chỉ bi-encoder)", "Mô hình AB (thêm cross-encoder)"],
               loc="upper center", frameon=False, ncol=2)
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(path)
    plt.close(fig)


def model_choice_chart(path):
    """Quality against cost of the four embedding models (model A alone), read from the
    benchmark output ai-service/data/eval/results/models_ab.json (scripts/21_benchmark_models_ab.py).
    Two small multiples, each with its own axis: Recall@1 / Recall@10, and ms per query."""
    import json
    data = json.loads((OUT.parents[4] / "ai-service/data/eval/results/models_ab.json").read_text(encoding="utf-8"))
    short = {"MiniLM-L12 (đa ngữ)": "MiniLM-L12", "BKAI Vietnamese bi-encoder": "BKAI",
             "Multilingual-E5-Small": "E5-Small", "Multilingual-E5-Base": "E5-Base"}
    rows = [(short[r["model"]], r["A"]) for r in data["results"]]
    names = [n for n, _ in rows]
    fig, (left, right) = plt.subplots(1, 2, figsize=(15.5 * CM, 7.8 * CM), gridspec_kw={"width_ratios": [1.55, 1]})
    w, gap = 0.36, 0.04
    for i, (_, a) in enumerate(rows):
        for x, v, c in ((i - w / 2 - gap / 2, a["recall_at_1"], LIGHT), (i + w / 2 + gap / 2, a["recall_at_10"], DARK)):
            left.bar(x, v, w, color=c, zorder=2)
            left.text(x, v + 0.015, vn(v, 2), ha="center", va="bottom", fontsize=9, color=INK)
    left.set_xticks(range(len(names)), names, fontsize=10)
    left.set_ylim(0, 1.1)   # room for the value label of a full bar
    left.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], [vn(t, 1) for t in [0, 0.2, 0.4, 0.6, 0.8, 1.0]])
    left.set_title("Chất lượng truy xuất", fontsize=11, pad=24)
    left.yaxis.grid(True, color=GRID, zorder=0)
    left.legend([plt.Rectangle((0, 0), 1, 1, color=LIGHT), plt.Rectangle((0, 0), 1, 1, color=DARK)],
                ["Recall@1", "Recall@10"], loc="lower center", bbox_to_anchor=(0.5, 1.0),
                frameon=False, ncol=2, fontsize=10, borderaxespad=0.2)
    ms = [a["ms_per_query"] for _, a in rows]
    right.barh(range(len(names))[::-1], ms, 0.6, color=BAR, zorder=2)
    for y, v in zip(range(len(names))[::-1], ms):
        right.text(v + 3, y, f"{v:.0f}", va="center", ha="left", fontsize=9, color=INK)
    right.set_yticks(range(len(names))[::-1], names)
    right.set_xlim(0, max(ms) * 1.25)
    right.set_xlabel("ms mỗi câu hỏi (CPU)")
    right.set_title("Thời gian truy vấn", fontsize=11, pad=24)
    right.tick_params(axis="y", labelsize=10)
    right.xaxis.grid(True, color=GRID, zorder=0)
    for ax in (left, right):
        ax.tick_params(length=0)
        for label in ax.get_xticklabels() + ax.get_yticklabels():
            if label.get_text() == "E5-Small":
                label.set_fontweight("bold")
    fig.tight_layout(w_pad=2.5)
    fig.savefig(path)
    plt.close(fig)


def pass_rate_chart(path):
    rows = [  # group, passed, total, floor
        ("Điều khoản PDF của KB1", 20, 20, 0.95),
        ("Điều khoản tài liệu tải lên", 30, 30, 0.95),
        ("Câu tự nhiên có đáp án", 17, 20, 0.75),
        ("Mốc thời gian web KB2", 15, 15, 0.90),
        ("Ngoài phạm vi", 12, 13, 0.84),
        ("Thuộc tính một giá trị", 2, 2, 1.00),
        ("Toàn bộ", 96, 100, 0.92),
    ]
    fig, ax = plt.subplots(figsize=(15 * CM, 7.6 * CM))
    n = len(rows)
    ys = [n - i - (0.4 if i == n - 1 else 0) for i in range(n)]  # a little gap before the total
    for y, (name, ok, total, floor) in zip(ys, rows):
        rate = ok / total
        ax.barh(y, rate, 0.62, color=BAR, zorder=2)
        ax.plot([floor, floor], [y - 0.42, y + 0.42], color=INK, lw=2, solid_capstyle="butt", zorder=3)
        ax.text(1.02, y, f"{ok}/{total}", va="center", ha="left", fontsize=10, color=INK)
    ax.set_yticks(ys, [r[0] for r in rows])
    ax.get_yticklabels()[-1].set_fontweight("bold")
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], [vn(t, 1) for t in [0, 0.2, 0.4, 0.6, 0.8, 1.0]])
    ax.set_xlabel("Tỷ lệ đạt")
    ax.xaxis.grid(True, color=GRID, zorder=0)
    ax.tick_params(axis="y", length=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BAR), plt.Line2D([0], [0], color=INK, lw=2)]
    ax.legend(handles, ["Tỷ lệ đạt", "Ngưỡng sàn"], loc="lower left", frameon=False, ncol=2,
              bbox_to_anchor=(0, 1.0))
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    mrr_chart(OUT / "H3_mrr_a_ab.png")
    model_choice_chart(OUT / "H3_chon_mo_hinh.png")
    pass_rate_chart(OUT / "H6_ty_le_dat_nhom.png")
    print("wrote", *sorted(p.name for p in OUT.glob("*.png")))
