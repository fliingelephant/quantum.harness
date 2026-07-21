#!/usr/bin/env python3
"""Ladder plot for the close pass: attempt2 U(1) rungs + symmetry-resolved rungs."""
import json
from pathlib import Path

import matplotlib.pyplot as plt

cell_dir = Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
completed = [r for r in result["runs"]
             if r.get("state") == "COMPLETED" and any(o["name"] == "e0_per_site" for o in r.get("obs", []))]
by_route = {}
for run in completed:
    by_route.setdefault(run.get("route_tag", "u1"), []).append(run)
oracle = completed[0]["obs"][0]["oracle"]

plt.rcParams.update({"font.family": "sans-serif", "font.size": 8})
fig, (ax_energy, ax_cost) = plt.subplots(
    2, 1, figsize=(5.4, 5.2), sharex=True, gridspec_kw={"height_ratios": [1.4, 1]}
)

styles = {
    "u1": ("o-", "#0072B2", "U(1) only (attempt 2, salvaged)"),
    "sym": ("s-", "#009E73", "translation+parity resolved"),
}
for tag, runs in by_route.items():
    runs = sorted(runs, key=lambda r: r["size"])
    marker, color, label = styles[tag]
    ax_energy.plot([r["size"] for r in runs],
                   [next(o["value"] for o in r["obs"] if o["name"] == "e0_per_site") for r in runs],
                   marker, color=color, label=label, markersize=4.5)
ax_energy.axhline(oracle, color="#D55E00", linestyle="--", label="Lieb-Wu N→∞")
ax_energy.set_ylabel("Ground-state energy E0/L")
ax_energy.legend(frameon=False, fontsize=7)
ax_energy.spines[["top", "right"]].set_visible(False)

for tag, runs in by_route.items():
    runs = sorted(runs, key=lambda r: r["size"])
    marker, color, label = styles[tag]
    ax_cost.semilogy([r["size"] for r in runs], [max(r["core_h_sacct"], 1e-2) for r in runs],
                     marker, color=color, label=label, markersize=4.5)
ax_cost.axhline(100.0, color="#CC79A7", linestyle="--", label="per-run cap")
proj = result.get("l22_projection_core_h")
if proj:
    ax_cost.scatter([22], [proj], marker="x", s=48, color="#D55E00", zorder=5)
    ax_cost.annotate(f"L=22 projection\n{proj:.0f} core-h (>caps)", xy=(22, proj),
                     xytext=(18.6, proj * 0.06),
                     arrowprops={"arrowstyle": "->", "color": "#D55E00"}, fontsize=7)
ax_cost.set_xlabel("Periodic chain length L")
ax_cost.set_ylabel("sacct core-hours")
ax_cost.set_xticks([6, 10, 12, 14, 16, 18, 20, 22])
ax_cost.legend(frameon=False, fontsize=7, loc="upper left")
ax_cost.spines[["top", "right"]].set_visible(False)

fig.suptitle("1D Hubbard U=4 half filling: ED size ladder (close pass)", fontsize=10)
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=300)
print("wrote", cell_dir / "ladder.png")
