#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


cell_dir = Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
jobs = [10006755, 10006757, 10006761, 10006849]
runs = [next(run for run in result["runs"] if run["slurm_job"] == job) for job in jobs]
sizes = [run["size"] for run in runs]
energy = [run["obs"][0]["value"] for run in runs]
sigma = [run["obs"][0]["sigma"] or 0.0 for run in runs]
oracle = runs[-1]["obs"][0]["oracle"]
errors = [run["obs"][0]["rel_err"] for run in runs]

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 8,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
})
blue = "#0072B2"
orange = "#D55E00"
green = "#009E73"
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8), constrained_layout=True)

axes[0].plot(sizes[:3], energy[:3], color=blue, marker="o", linewidth=1.6, label="dense ED")
axes[0].errorbar(
    sizes[3:], energy[3:], yerr=sigma[3:], color=green, marker="s", linewidth=1.6,
    capsize=3, label="TPQ",
)
axes[0].plot(sizes[2:], energy[2:], color="0.55", linewidth=0.8, zorder=0)
axes[0].axhline(oracle, color=orange, linestyle="--", linewidth=1.4, label="Onsager L→∞")
axes[0].set_xlabel("Linear size L")
axes[0].set_ylabel("Internal energy per site")
axes[0].set_xticks(sizes)
axes[0].legend(frameon=False)

axes[1].plot(sizes[:3], errors[:3], color=blue, marker="o", linewidth=1.6)
axes[1].plot(sizes[2:], errors[2:], color="0.55", linewidth=0.8, zorder=0)
axes[1].plot(sizes[3:], errors[3:], color=green, marker="s", linewidth=1.6)
axes[1].set_yscale("log")
axes[1].set_xlabel("Linear size L")
axes[1].set_ylabel("Relative error in u/N")
axes[1].set_xticks(sizes)
axes[1].annotate(
    "L=6 projection\n322.3 core·h > 100",
    xy=(5, errors[-1]),
    xytext=(3.25, errors[0] * 1.08),
    arrowprops={"arrowstyle": "->", "color": "0.35", "linewidth": 0.8},
    fontsize=7,
)

for ax, label in zip(axes, ["a", "b"]):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.text(-0.16, 1.04, label, transform=ax.transAxes, fontweight="bold", fontsize=10)

fig.savefig(cell_dir / "ladder.png", dpi=300)
fig.savefig(cell_dir / "ladder.pdf")
