#!/usr/bin/env python3
import json
import pathlib

import matplotlib.pyplot as plt


CELL_DIR = pathlib.Path(__file__).resolve().parent
result = json.loads((CELL_DIR / "result.json").read_text())
runs = [run for run in result["runs"] if run["obs"]]
sizes = [run["size"] for run in runs]
mf_energy = [run["obs"][0]["value"] for run in runs]
oracle_energy = [run["obs"][0]["oracle"] for run in runs]
relative_error = [run["obs"][0]["rel_err"] for run in runs]

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 8,
    "axes.labelsize": 9,
    "axes.titlesize": 9,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
})
blue = "#0072B2"
orange = "#E69F00"
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8))

axes[0].plot(sizes, mf_energy, color=orange, marker="o", linewidth=1.4, markersize=4, label="Weiss MF")
axes[0].plot(sizes, oracle_energy, color=blue, marker="s", linestyle="--", linewidth=1.2, markersize=3, label="Exact finite L")
axes[0].set_xscale("log", base=2)
axes[0].set_xlabel("Chain length L")
axes[0].set_ylabel("Ground-state energy per site")
axes[0].set_title("Energy ladder")
axes[0].legend(frameon=False)

axes[1].plot(sizes, relative_error, color=orange, marker="o", linewidth=1.4, markersize=4)
axes[1].set_xscale("log", base=2)
axes[1].set_yscale("log")
axes[1].set_xlabel("Chain length L")
axes[1].set_ylabel("Relative error")
axes[1].set_title("Accuracy against exact solution")

for label, axis in zip(("A", "B"), axes):
    axis.text(-0.16, 1.06, label, transform=axis.transAxes, fontweight="bold", fontsize=10, va="top")
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.grid(True, which="major", color="#D9D9D9", linewidth=0.5)

fig.tight_layout(w_pad=2.0)
fig.savefig(CELL_DIR / "ladder.png", dpi=300, bbox_inches="tight")
fig.savefig(CELL_DIR / "ladder.pdf", bbox_inches="tight")
