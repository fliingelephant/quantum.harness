#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib.pyplot as plt


CELL = Path(__file__).resolve().parent
result = json.loads((CELL / "result.json").read_text())
runs = [run for run in result["runs"] if any(obs["name"] == "y_t" for obs in run["obs"])]
sizes = [run["size"] for run in runs]

fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8), constrained_layout=True)
colors = {"y_t": "#0072B2", "y_h": "#D55E00"}
markers = {"y_t": "o", "y_h": "s"}
for name, exact, axis in (("y_t", 1.0, axes[0]), ("y_h", 1.875, axes[1])):
    values, errors = [], []
    for run in runs:
        obs = next(item for item in run["obs"] if item["name"] == name)
        values.append(obs["value"])
        errors.append(obs["sigma"] or 0.0)
    axis.axhline(exact, color="black", linestyle="--", linewidth=1.0, label="Exact")
    axis.errorbar(sizes, values, yerr=errors, color=colors[name], marker=markers[name],
                  linewidth=1.3, capsize=3, label="VMCRG (SEM, 16 walkers)")
    axis.set_xlabel("Linear size L")
    axis.set_ylabel(name.replace("_", ""))
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False, fontsize=7)
axes[0].text(-0.18, 1.03, "A", transform=axes[0].transAxes, fontweight="bold")
axes[1].text(-0.18, 1.03, "B", transform=axes[1].transAxes, fontweight="bold")
fig.suptitle("2D Ising variational-MCRG size ladder", fontsize=10)
fig.savefig(CELL / "ladder.png", dpi=400)
fig.savefig(CELL / "ladder.pdf")

