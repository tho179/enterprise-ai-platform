"""Charts of chapter 3 from the measurements in C:/eakwp_ml/out (scripts 40, 41, 44, 45).

    python tools/charts_ch3.py            (run from docs/thesis/submission)
"""
import json
import os
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from charts import CM, DARK, GRID, INK, INK_2, LIGHT, OUT, vn

ML = Path(os.getenv("EAKWP_ML_DIR", "C:/eakwp_ml")) / "out"
NAMES = {"bm25": "BM25", "minilm": "MiniLM-L12", "bkai": "BKAI", "e5-small": "E5-Small", "e5-base": "E5-Base",
         "bge-m3": "BGE-M3", "tuned": "E5-Small tinh chỉnh"}
GREY, RED = "#a9a9a9", "#c8452c"


def read(path):
    return json.loads((ML / path).read_text(encoding="utf-8"))


def attention(path):
    w = read("walkthrough.json")
    words = [t.replace("▁", "") or "_" for t in w["tokens"]]
    fig, axes = plt.subplots(1, 2, figsize=(15.8 * CM, 8.2 * CM), sharey=True)
    for ax, layer in zip(axes, (0, 11)):
        a = np.array(w["attention"][layer])
        im = ax.imshow(a, cmap="Blues", vmin=0, vmax=0.35)
        ax.set_xticks(range(len(words)), words, rotation=90, fontsize=9)
        ax.set_yticks(range(len(words)), words, fontsize=9)
        ax.set_title(f"Tầng {layer + 1}", fontsize=11)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    bar = fig.colorbar(im, ax=axes, fraction=0.025, pad=0.02, ticks=[0, 0.1, 0.2, 0.3])
    bar.ax.set_yticklabels(["0", "0,1", "0,2", "0,3"], fontsize=9)
    bar.outline.set_visible(False)
    axes[0].set_ylabel("Token đang được tính")
    fig.supxlabel("Token được chú ý tới", fontsize=11, y=-0.02)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def training(path, runs):
    fig, (left, right) = plt.subplots(1, 2, figsize=(15.8 * CM, 7.2 * CM))
    for (run, label, colour) in runs:
        log = read(f"{run}/log.json")
        per = len(log["steps"]) / (len(log["epochs"]) - 1)
        y = np.array([s["loss"] for s in log["steps"]])
        k = 15
        smooth = np.convolve(y, np.ones(k) / k, mode="valid")
        x = (np.arange(len(smooth)) + k) / per
        left.plot(x, smooth, color=colour, lw=1.6, label=label)
        e = [r["epoch"] for r in log["epochs"]]
        m = [r["mrr10"] for r in log["epochs"]]
        right.plot(e, m, color=colour, lw=1.8, marker="o", ms=5, label=label)
        b = int(np.argmax(m))
        right.annotate(vn(m[b]), (e[b], m[b]), textcoords="offset points", xytext=(0, 7 if colour == DARK else -15), ha="center", fontsize=10)
    right.annotate(vn(m[0]), (0, m[0]), textcoords="offset points", xytext=(-3, -24), ha="left", fontsize=10)
    left.set_title("Hàm mất mát trên tập huấn luyện", fontsize=11)
    left.set_xlabel("Epoch")
    left.set_ylim(0)
    left.set_yticks(left.get_yticks(), [vn(t, 1) for t in left.get_yticks()])
    right.set_title("MRR@10 trên tập kiểm tra", fontsize=11)
    right.set_xlabel("Epoch")
    right.set_ylim(0.74, 0.86)
    right.set_yticks([0.74, 0.78, 0.82, 0.86], ["0,74", "0,78", "0,82", "0,86"])
    for ax in (left, right):
        ax.set_xticks(range(6))
        ax.yaxis.grid(True, color=GRID, zorder=0)
        ax.tick_params(length=0)
    if len(runs) > 1:
        fig.legend(*right.get_legend_handles_labels(), loc="upper center", frameon=False, ncol=2)
    fig.tight_layout(rect=(0, 0, 1, 0.92 if len(runs) > 1 else 1), w_pad=2)
    fig.savefig(path)
    plt.close(fig)


def mrr_with_ci(path, models):
    """MRR@10 of every model on both sets, with the 95 % bootstrap interval."""
    fig, axes = plt.subplots(1, 2, figsize=(15.8 * CM, 7.6 * CM), sharey=True)
    for ax, (key, title) in zip(axes, (("zalo", "Zalo, 788 câu"), ("eakwp", "EAKWP, 127 câu"))):
        for y, m in enumerate(reversed(models)):
            r = read(f"compare/{m}.json")[key]
            lo, hi = r["mrr10_ci"]
            colour = DARK if m == "tuned" else GREY if (key, m) == ("zalo", "bkai") else LIGHT
            ax.barh(y, r["mrr10"], 0.62, color=colour, zorder=2)
            ax.plot([lo, hi], [y, y], color=INK, lw=1.3, zorder=3)
            ax.text(hi + 0.015, y, vn(r["mrr10"]), va="center", fontsize=10)
        ax.set_yticks(range(len(models)), [NAMES[m] for m in reversed(models)])
        ax.set_xlim(0, 1.0)
        ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8], ["0", "0,2", "0,4", "0,6", "0,8"])
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("MRR@10")
        ax.xaxis.grid(True, color=GRID, zorder=0)
        ax.tick_params(length=0)
    fig.tight_layout(w_pad=1.5)
    fig.savefig(path)
    plt.close(fig)


def recall_at_k(path, models):
    """Share of questions whose answer is among the first k results; the two E5-Small stand out."""
    ks = [1, 3, 5, 10, 20]
    fig, axes = plt.subplots(1, 2, figsize=(15.8 * CM, 8 * CM), sharey=True)
    for ax, (key, title) in zip(axes, (("zalo", "Zalo"), ("eakwp", "EAKWP"))):
        ends = []
        for m in models:
            r = read(f"compare/{m}.json")[key]
            y = [r[f"hit{k}"] for k in ks]
            colour, lw, z = {"tuned": (DARK, 2.4, 4), "e5-small": (LIGHT, 2.4, 3)}.get(m, (GREY, 1.2, 2))
            ax.plot(range(len(ks)), y, color=colour, lw=lw, zorder=z, marker="o", ms=4 if lw > 2 else 2.5)
            ends.append((y[-1], m))
        ends.sort()
        at = []
        for y, m in ends:                              # spread the labels so that they do not overlap
            at.append(max(y, at[-1] + 0.036) if at else y)
        top = 1.05
        for i in range(len(at) - 1, -1, -1):           # and back down from the top of the plot
            at[i] = min(at[i], top)
            top = at[i] - 0.036
        for (y, m), t in zip(ends, at):
            ax.text(len(ks) - 0.85, t, NAMES[m].replace(" tinh chỉnh", "*"), fontsize=9, va="center",
                    fontweight="bold" if m in ("tuned", "e5-small") else "normal")
        ax.set_xticks(range(len(ks)), [f"k={k}" for k in ks], fontsize=9)
        ax.set_xlim(-0.2, len(ks) + 0.55)
        ax.set_title(title, fontsize=11)
        ax.yaxis.grid(True, color=GRID, zorder=0)
        ax.tick_params(length=0)
    low = min(line.get_ydata().min() for ax in axes for line in ax.lines)
    axes[0].set_ylim(np.floor(low * 10) / 10, 1.06)
    ticks = [t for t in np.arange(0, 1.01, 0.1) if t >= axes[0].get_ylim()[0] - 1e-9]
    axes[0].set_yticks(ticks, [vn(t, 1) for t in ticks])
    axes[0].set_ylabel("Recall@k")
    fig.tight_layout(w_pad=1)
    fig.savefig(path)
    plt.close(fig)


def query_time(path, models):
    models = [m for m in models if m not in ("tuned", "bm25")]
    fig, ax = plt.subplots(figsize=(12 * CM, 5.6 * CM))
    for y, m in enumerate(reversed(models)):
        r = read(f"compare/{m}.json")
        ms = r.get("ms_query_cpu") or r["eakwp"]["ms_query_cpu"]
        ax.barh(y, ms, 0.62, color=DARK if m == "e5-small" else LIGHT, zorder=2)
        ax.text(ms, y, "  " + (vn(ms, 1) if ms < 10 else f"{ms:.0f}"), va="center", fontsize=10)
    ax.set_yticks(range(len(models)), [NAMES[m] for m in reversed(models)])
    ax.set_xlabel("ms cho một câu hỏi, chạy trên CPU")
    ax.set_xlim(0, ax.get_xlim()[1] * 1.1)
    ax.xaxis.grid(True, color=GRID, zorder=0)
    ax.tick_params(length=0)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def scores(path, name="e5-small"):
    """Best cosine and best cross-encoder score: questions with an answer against those without."""
    r = read(f"analysis/{name}.json")
    fig, axes = plt.subplots(1, 2, figsize=(15.8 * CM, 5.6 * CM), sharey=True)
    rng = np.random.default_rng(0)
    for ax, key, title in zip(axes, ("cosine", "cross"), ("Cosine cao nhất", "Điểm cross-encoder cao nhất")):
        for y, (group, colour) in enumerate((("out_of_scope", RED), ("answerable", DARK))):
            x = [q[key] for q in r[group]]
            ax.scatter(x, y + rng.uniform(-0.2, 0.2, len(x)), s=14, color=colour, alpha=0.65, lw=0, zorder=3)
        ax.set_title(title, fontsize=11)
        ax.xaxis.grid(True, color=GRID, zorder=0)
        ax.tick_params(length=0)
        ax.spines["left"].set_visible(False)
    axes[0].set_xticks(axes[0].get_xticks(), [vn(t, 2) for t in axes[0].get_xticks()])
    axes[1].axvline(-1.5, color=INK, lw=1.2, ls=(0, (4, 3)), zorder=2)
    axes[1].text(-1.7, 1.48, "cổng −1,5", ha="right", va="center", fontsize=9, color=INK_2)
    axes[1].set_xticks(axes[1].get_xticks(), [f"{t:g}".replace("-", "−").replace(".", ",") for t in axes[1].get_xticks()])
    axes[0].set_yticks([0, 1], ["13 câu không\ncó đáp án", "127 câu có\nđáp án"])
    axes[0].set_ylim(-0.5, 1.6)
    fig.tight_layout(w_pad=1.5)
    fig.savefig(path)
    plt.close(fig)


def vector_map(path, name="e5-small"):
    """t-SNE of the passages of seven documents; the document is written next to its cluster."""
    labels = {"Dieu le cong ty 2026": ("Điều lệ 2026", "#257de0", "o"), "Noi quy lao dong": ("Nội quy lao động", "#e07b25", "s"),
              "Quy chế hoạt động Hội đồng Quản trị": ("Quy chế HĐQT", "#1a9e77", "^"),
              "Chính sách an ninh thông tin": ("An ninh thông tin", "#c8452c", "D"),
              "Luật Chứng khoán số 54/2019/QH14": ("Luật Chứng khoán", "#8a5bc7", "v"),
              "Bộ luật Lao động số 45/2019/QH14": ("Bộ luật Lao động", "#a08a1c", "P"),
              "NIST SP 800-61r3 Incident Response Recommendations for Cybersecurity Risk Management": ("NIST SP 800-61", "#6b6b6b", "X")}
    pts = read(f"analysis/{name}.json")["map"]
    fig, ax = plt.subplots(figsize=(14.5 * CM, 9.4 * CM))
    for title, (label, colour, marker) in labels.items():
        xy = np.array([(p["x"], p["y"]) for p in pts if p["title"] == title])
        ax.scatter(*xy.T, s=15, color=colour, marker=marker, alpha=0.75, lw=0, label=f"{label} ({len(xy)} đoạn)")
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=10, markerscale=1.5)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def architectures(path):
    """The two retrieval models side by side: separate towers, or one tower that reads both texts."""
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(15.8 * CM, 9.6 * CM))

    def box(x, y, w, text, strong=False, h=0.95):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.12",
                                    fc=DARK if strong else "#e8f1fc", ec=DARK, lw=0.9, zorder=2))
        ax.text(x, y, text, ha="center", va="center", fontsize=9.2, color="white" if strong else INK, zorder=3)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=INK_2, lw=1, shrinkA=0, shrinkB=0), zorder=1)

    for x, name in ((2.1, "Câu hỏi"), (6.1, "Đoạn văn")):
        box(x, 0.6, 3.3, name)
        box(x, 2.3, 3.3, "Tách token, nhúng")
        box(x, 5.7, 3.3, "Gộp, chuẩn hóa")
        for y in (0.6, 2.3, 4.0):
            arrow(x, y + 0.475, x, y + 1.225)
    box(4.1, 4.0, 7.3, "Cùng một encoder, đọc riêng từng bên", True)
    box(4.1, 7.5, 3.9, "Cosine của hai vector")
    arrow(2.1, 6.175, 3.4, 7.025), arrow(6.1, 6.175, 4.8, 7.025)
    box(12.0, 0.6, 6.0, "Câu hỏi và đoạn văn nối nhau")
    box(12.0, 2.3, 6.0, "Tách token, nhúng")
    box(12.0, 4.0, 6.0, "Encoder 12 khối, đọc cả hai", True)
    box(12.0, 5.7, 6.0, "Vector token đầu, tầng tuyến tính")
    box(12.0, 7.5, 3.6, "Điểm liên quan")
    for y in (0.6, 2.3, 4.0):
        arrow(12.0, y + 0.475, 12.0, y + 1.225)
    arrow(12.0, 6.175, 12.0, 7.025)
    ax.text(4.1, 8.6, "Bi-encoder", ha="center", fontsize=11.5, fontweight="bold")
    ax.text(12.0, 8.6, "Cross-encoder", ha="center", fontsize=11.5, fontweight="bold")
    ax.set_xlim(0.2, 15.2), ax.set_ylim(0, 9)
    ax.axis("off")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


if __name__ == "__main__":
    import sys
    jobs = {
        "H3_kien_truc": architectures,
        "H3_attention": attention,
        "H3_huan_luyen": lambda p: training(p, [r for r in (("inbatch", "Mẫu âm trong lô", LIGHT), ("hardneg", "Thêm mẫu âm khó", DARK))
                                                if (ML / r[0] / "log.json").exists()]),
        "H3_mrr_ci": lambda p: mrr_with_ci(p, list(NAMES)),
        "H3_recall_k": lambda p: recall_at_k(p, list(NAMES)),
        "H3_thoi_gian": lambda p: query_time(p, list(NAMES)),
        "H3_diem_tu_choi": scores,
        "H3_ban_do_vector": vector_map,
    }
    for name in sys.argv[1:] or jobs:
        jobs[name](OUT / f"{name}.png")
        print("wrote", name)
