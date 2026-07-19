#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
result = json.loads((ROOT / "result.json").read_text())

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 8,
        "axes.labelsize": 9,
        "axes.titlesize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
    }
)
fig, (ax_err, ax_cost) = plt.subplots(1, 2, figsize=(6.8, 2.6))

points = []
for run in result["runs"]:
    for obs in run["obs"]:
        if obs["name"] == "e0":
            points.append((run["size"], obs["rel_err"], obs["sigma"]))

sizes, errors, _ = zip(*points)
ax_err.plot(sizes, errors, color="#0072B2", marker="o", linestyle="none")
ax_err.annotate(
    "12-step smoke\n(not converged)",
    xy=(sizes[0], errors[0]),
    xytext=(10.4, errors[0] * 1.08),
    arrowprops={"arrowstyle": "-", "color": "#555555", "lw": 0.8},
    va="bottom",
)
ax_err.set_title("Produced observable")
ax_err.set_xlabel("Chain length L")
ax_err.set_ylabel("Relative energy error")
ax_err.set_yscale("log")
ax_err.set_xlim(7.5, 19.5)
ax_err.set_ylim(errors[0] / 1.8, errors[0] * 2.2)
ax_err.set_xticks([9, 18])

projection = result["next_rung_projection"]
ax_cost.scatter([9], [32.0], color="#0072B2", marker="o", label="submitted request")
ax_cost.scatter(
    [projection["size"]],
    [projection["projected_core_h"]],
    color="#D55E00",
    marker="x",
    s=55,
    linewidth=1.8,
    label="minimum projected",
)
ax_cost.axhline(
    projection["single_run_cap_core_h"],
    color="#555555",
    linestyle="--",
    linewidth=0.9,
    label="100 core·h cap",
)
ax_cost.annotate(
    "644.7 core·h\nno submission",
    xy=(projection["size"], projection["projected_core_h"]),
    xytext=(14.1, 330),
    arrowprops={"arrowstyle": "-", "color": "#555555", "lw": 0.8},
    ha="center",
    va="top",
)
ax_cost.set_title("Ladder budget geometry")
ax_cost.set_xlabel("Chain length L")
ax_cost.set_ylabel("Requested/projected core·h")
ax_cost.set_yscale("log")
ax_cost.set_xlim(7.5, 19.5)
ax_cost.set_xticks([9, 18])
ax_cost.legend(frameon=False, fontsize=7, loc="lower right")

for ax in (ax_err, ax_cost):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

fig.tight_layout()
fig.savefig(ROOT / "ladder.png", dpi=300)
