#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib.pyplot as plt


cell_dir = Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
completed = [run for run in result["runs"] if run.get("state") == "COMPLETED"]
sizes = [run["size"] for run in completed]
energies = [run["obs"][0]["value"] for run in completed]
core_hours = [run["core_h_sacct"] for run in completed]
oracle = completed[0]["obs"][0]["oracle"]

plt.rcParams.update({"font.family": "sans-serif", "font.size": 8})
fig, (ax_energy, ax_cost) = plt.subplots(
    2, 1, figsize=(5.2, 5.0), sharex=True, gridspec_kw={"height_ratios": [1.4, 1]}
)

ax_energy.plot(sizes, energies, "o-", color="#0072B2", label="XDiag Lanczos ED")
ax_energy.axhline(oracle, color="#D55E00", linestyle="--", label="Lieb-Wu N->infinity")
ax_energy.set_ylabel("Ground-state energy E0/L")
ax_energy.legend(frameon=False, fontsize=8)
ax_energy.spines[["top", "right"]].set_visible(False)

ax_cost.semilogy(sizes, core_hours, "o-", color="#009E73", label="sacct CPUTimeRaw")
ax_cost.axhline(100.0, color="#CC79A7", linestyle="--", label="per-run cap")
ax_cost.scatter([20], [1209.3232592592592], marker="x", s=48, color="#D55E00", zorder=5)
ax_cost.annotate(
    "L=20 projection\n1209.32 core-h",
    xy=(20, 1209.3232592592592),
    xytext=(18.1, 430),
    arrowprops={"arrowstyle": "->", "color": "#D55E00"},
    fontsize=7,
)
ax_cost.set_xlabel("Periodic chain length L")
ax_cost.set_ylabel("Actual / projected core-hours")
ax_cost.set_xticks([6, 10, 12, 14, 16, 18, 20])
ax_cost.legend(frameon=False, fontsize=8, loc="upper left")
ax_cost.spines[["top", "right"]].set_visible(False)

fig.suptitle("1D Hubbard U=4: ED size ladder", fontsize=10)
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=300)
