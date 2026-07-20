#!/usr/bin/env python3
"""Render the QCS size-ladder evidence from result.json."""

import json
import pathlib

import matplotlib.pyplot as plt


cell_dir = pathlib.Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())

accepted = [run for run in result["runs"] if run["role"].startswith("accepted") and run["obs"]]
partial = [run for run in result["runs"] if run["role"] == "hard-wall-rung" and run["obs"]]
sizes = [run["size"] for run in accepted]
energies = [run["obs"][0]["value"] for run in accepted]
oracle = accepted[0]["obs"][0]["oracle"]

fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8))
blue = "#0072B2"
orange = "#D55E00"

axes[0].plot(sizes, energies, color=blue, marker="o", linewidth=1.5, label="QCS")
if partial:
    axes[0].scatter(
        [run["size"] for run in partial],
        [run["obs"][0]["value"] for run in partial],
        color=orange,
        marker="x",
        s=45,
        label="QCS partial (hard wall)",
    )
axes[0].axhline(oracle, color=orange, linestyle="--", linewidth=1.2, label="Onsager, L→∞")
axes[0].set_xlabel("Linear size L")
axes[0].set_ylabel("Internal energy per site")
axes[0].legend(frameon=False, fontsize=8)

run_x = [run["size"] + 0.025 * index for index, run in enumerate(result["runs"])]
run_cost = [run["core_h_sacct"] for run in result["runs"]]
axes[1].plot(run_x, run_cost, color=blue, marker="o", linewidth=1.2, label="Measured")
if "hard_wall" in result:
    projection = result["hard_wall"]
    axes[1].scatter(
        [projection["size"]],
        [projection["projected_core_h"]],
        color=orange,
        marker="x",
        s=45,
        label="Declared L=4 ladder projection",
    )
axes[1].axhline(100.0, color="black", linestyle="--", linewidth=1.0, label="Per-run cap")
axes[1].set_yscale("log")
axes[1].set_xlabel("Linear size L")
axes[1].set_ylabel("Actual / projected core·h")
axes[1].legend(frameon=False, fontsize=8)

for ax in axes:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=8)

fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=300, bbox_inches="tight")
fig.savefig(cell_dir / "ladder.pdf", bbox_inches="tight")
