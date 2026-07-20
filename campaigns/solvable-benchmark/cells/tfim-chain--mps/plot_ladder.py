#!/usr/bin/env python3
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt


cell_dir = Path(__file__).resolve().parent
result_path = Path(sys.argv[1]) if len(sys.argv) > 1 else cell_dir / "result.json"
result = json.loads(result_path.read_text())
runs = [
    run
    for run in result["runs"]
    if run.get("attempt_status") == "COMPLETED"
    and run.get("obs")
    and run["obs"][0].get("rel_err") is not None
]
runs.sort(key=lambda run: run["size"])

D = [run["size"] for run in runs]
rel_err = [run["obs"][0]["rel_err"] for run in runs]
bnorm = [run["diagnostics"]["bnorm"] for run in runs]
wall_s = [run["diagnostics"]["wall_s_physics"] for run in runs]

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 8,
    "axes.labelsize": 9,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.spines.top": False,
    "axes.spines.right": False,
})
blue = "#0072B2"
orange = "#E69F00"
green = "#009E73"
purple = "#CC79A7"

fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.7))
axes[0].loglog(D, rel_err, "o-", color=blue, label="Relative energy error")
axes[0].loglog(D, bnorm, "s--", color=orange, label="Final gradient norm")
axes[0].axhline(1e-8, color=green, linestyle=":", linewidth=1.1, label="Energy target")
axes[0].axhline(1e-10, color=purple, linestyle="-.", linewidth=1.1, label="Gradient target")
axes[0].set_xlabel("Bond dimension D")
axes[0].set_ylabel("Dimensionless error")
axes[0].set_xticks(D, labels=[str(value) for value in D])
axes[0].legend(frameon=False)

axes[1].loglog(D, wall_s, "o-", color=blue)
axes[1].set_xlabel("Bond dimension D")
axes[1].set_ylabel("VUMPS wall time (s)")
axes[1].set_xticks(D, labels=[str(value) for value in D])

for label, axis in zip(("A", "B"), axes):
    axis.text(-0.16, 1.04, label, transform=axis.transAxes, fontweight="bold", fontsize=10)

fig.suptitle("Critical transverse-field Ising chain: VUMPS ladder", fontsize=10)
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=400, bbox_inches="tight")
fig.savefig(cell_dir / "ladder.pdf", bbox_inches="tight")
