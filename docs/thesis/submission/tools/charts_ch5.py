"""Chapter 5: median time of each step over the hand-written questions (ai-service/scripts/47).

    python tools/charts_ch5.py C:/eakwp_ml/out/agent_llm_idle.json
"""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from charts import CM, DARK, GRID, INK, LIGHT, OUT

STEPS = [("embed", "Nhúng câu hỏi"), ("vector_search", "Tìm trong Qdrant"), ("graph", "Tìm trong Neo4j"), ("rerank", "Chấm lại"),
         ("answer_policy", "Chọn bằng chứng"), ("llm_generate", "LLM viết câu trả lời"), ("llm_verify", "LLM kiểm định")]


def column(path, key):
    rows = [r["timings_ms"] for r in json.loads(Path(path).read_text(encoding="utf-8")) if r["timings_ms"]]
    return [r[key] for r in rows if key in r]


fig, ax = plt.subplots(figsize=(15.5 * CM, 7.2 * CM))
for y, (key, label) in enumerate(STEPS):
    model = key.startswith("llm")
    v = column(sys.argv[1], key)
    mid, high = np.median(v), np.percentile(v, 95)
    ax.barh(y, mid, 0.6, color=LIGHT if model else DARK, zorder=2)
    ax.plot([mid, high], [y, y], color=INK, lw=1.3, zorder=3)
    text = f"{mid:,.0f} (p95: {high:,.0f})".replace(",", ".")
    ax.text(high, y, "  " + text, va="center", fontsize=9.5)
ax.set_yticks(range(len(STEPS)), [s[1] for s in STEPS])
ax.invert_yaxis()
ax.set_xlim(0, ax.get_xlim()[1] * 1.28)
ax.set_xlabel("ms, trung vị; vạch đen tới p95")
ax.xaxis.grid(True, color=GRID, zorder=0)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}".replace(",", "."))
ax.tick_params(length=0)
fig.tight_layout()
fig.savefig(OUT / "H5_thoi_gian_buoc.png")
print("wrote H5_thoi_gian_buoc")
