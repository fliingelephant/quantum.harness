#!/usr/bin/env python3
import json
import pathlib

import matplotlib.pyplot as plt


cell_dir = pathlib.Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
sizes = [run["size"] for run in result["runs"]]
core_hours = [run["core_h_sacct"] for run in result["runs"]]
names = [
    "internal_energy_per_site_T2",
    "magnetization_T2",
    "tc",
]
labels = ["u/N at T=2", "m at T=2", "T_c"]
colors = ["#0072B2", "#D55E00", "#009E73"]
markers = ["o", "s", "^"]
styles = ["-", "--", "-."]

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 8,
        "axes.labelsize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
    }
)
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8))
for name, label, color, marker, style in zip(names, labels, colors, markers, styles):
    errors = [
        next(obs["rel_err"] for obs in run["obs"] if obs["name"] == name)
        for run in result["runs"]
    ]
    axes[0].plot(
        sizes,
        errors,
        label=label,
        color=color,
        marker=marker,
        linestyle=style,
        linewidth=1.2,
        markersize=4,
    )
axes[0].set_xscale("log", base=2)
axes[0].set_yscale("log")
axes[0].set_xlabel("Linear size L")
axes[0].set_ylabel("Relative error")
axes[0].legend(frameon=False)

axes[1].plot(
    sizes,
    core_hours,
    color="#CC79A7",
    marker="D",
    linewidth=1.2,
    label="Measured",
)
next_size = result["ladder_termination"]["next_size"]
projected = result["ladder_termination"]["projected_next_core_h"]
axes[1].plot(
    [sizes[-1], next_size],
    [core_hours[-1], projected],
    color="#666666",
    linestyle="--",
    marker="x",
    linewidth=1.0,
    label="Projected",
)
axes[1].axhline(100, color="#000000", linestyle=":", linewidth=1.0, label="R2 limit")
axes[1].set_xscale("log", base=2)
axes[1].set_yscale("log")
axes[1].set_xlabel("Linear size L")
axes[1].set_ylabel("Core-hours")
axes[1].legend(frameon=False)

for label, axis in zip(["A", "B"], axes):
    axis.text(-0.14, 1.04, label, transform=axis.transAxes, fontweight="bold", fontsize=10)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)

fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=600, bbox_inches="tight")
fig.savefig(cell_dir / "ladder.pdf", bbox_inches="tight")
