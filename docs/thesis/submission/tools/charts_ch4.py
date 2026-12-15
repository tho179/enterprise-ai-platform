"""Chart of chapter 4: pass rate of the four configurations, on the real stores and on equal data.

    python tools/charts_ch4.py            (reads ai-service/data/eval/results/kb_*_20261214.json)
"""
import json

import matplotlib.pyplot as plt

from charts import CM, DARK, GRID, INK, LIGHT, OUT

RESULTS = OUT.parents[4] / "ai-service/data/eval/results"
NAMES = {"flat_rag": "Vector", "graph_rag": "Đồ thị", "hybrid_rag": "Hybrid", "agent": "Agent"}


def passed(mode, tag):
    return json.loads((RESULTS / f"kb_{mode}_{tag}.json").read_text(encoding="utf-8"))["summary"]["passed_count"]


fig, ax = plt.subplots(figsize=(14 * CM, 6.2 * CM))
for i, mode in enumerate(NAMES):
    for x, tag, colour in ((i - 0.19, "20261214", LIGHT), (i + 0.19, "fair20261214", DARK)):
        v = passed(mode, tag)
        ax.bar(x, v, 0.36, color=colour, zorder=2)
        ax.text(x, v + 1.5, str(v), ha="center", fontsize=10, color=INK)
ax.set_xticks(range(4), list(NAMES.values()))
ax.set_ylim(0, 108)
ax.set_yticks([0, 25, 50, 75, 100])
ax.set_ylabel("Số câu đạt trên 100")
ax.yaxis.grid(True, color=GRID, zorder=0)
ax.tick_params(length=0)
fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (LIGHT, DARK)],
           ["Kho thật", "Cùng dữ liệu"],
           loc="upper center", frameon=False, ncol=2, fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.92))
fig.savefig(OUT / "H4_bon_cau_hinh.png")
print("wrote H4_bon_cau_hinh")
