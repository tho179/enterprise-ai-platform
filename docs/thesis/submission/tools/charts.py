"""Result charts of the thesis (PNG, 300 dpi) from the numbers of its tables.

Hình 3.x  MRR of the four embedding models alone (A) and with the cross-encoder (AB): Bảng 3.4, 3.5.
Hình 6.x  pass rate of each question group against its floor on the 100-question set (28/11/2026).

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


def pass_rate_chart(path):
    rows = [  # group, passed, total, floor
        ("Điều khoản PDF của KB1", 20, 20, 0.95),
        ("Điều khoản tài liệu tải lên", 30, 30, 0.95),
        ("Câu gốc có đáp án", 14, 18, 0.70),
        ("Mốc thời gian web KB2", 15, 15, 0.90),
        ("Ngoài phạm vi", 12, 15, 0.80),
        ("Thuộc tính một giá trị", 2, 2, 1.00),
        ("Toàn bộ", 93, 100, 0.90),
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
    pass_rate_chart(OUT / "H6_ty_le_dat_nhom.png")
    print("wrote", *sorted(p.name for p in OUT.glob("*.png")))
