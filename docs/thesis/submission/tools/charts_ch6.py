"""Chapter 6: one question followed across the services (spans of Jaeger and the step times of ai-service).

    python tools/charts_ch6.py C:/eakwp_ml/out/one_request.json
"""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt

from charts import CM, DARK, GRID, INK, INK_2, LIGHT, OUT

rows = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["rows"]      # [service, what, start_ms, duration_ms]
fig, ax = plt.subplots(figsize=(15.5 * CM, 0.62 * CM * len(rows) + 1.9 * CM))
total = max(s + d for _, _, s, d in rows)
for y, (service, what, start, took) in enumerate(rows):
    inner = service == "ai-service" and what != "Xử lý câu hỏi"
    ax.barh(y, max(took, total * 0.002), left=start, height=0.62, color=LIGHT if inner else DARK, zorder=2)
    label = f"{took:,.0f} ms".replace(",", ".")
    inside = took > total * 0.75
    ax.text(start + took / 2 if inside else start + took + total * 0.008, y, label, va="center",
            ha="center" if inside else "left", fontsize=9, color="white" if inside else INK)
ax.set_yticks(range(len(rows)), [f"{s}: {w}" for s, w, _, _ in rows], fontsize=9)
ax.invert_yaxis()
ax.set_xlim(0, total * 1.1)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}".replace(",", "."))
ax.set_xlabel("Thời gian từ lúc gateway nhận yêu cầu (ms)", fontsize=10, color=INK_2)
ax.xaxis.grid(True, color=GRID, zorder=0)
ax.tick_params(length=0)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "H6_vet_yeu_cau.png")
print("wrote H6_vet_yeu_cau")
