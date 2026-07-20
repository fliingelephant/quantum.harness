#!/usr/bin/env python3
"""Render the Hubbard RBM-VMC size ladder from result.json."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


cell_dir = Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
runs = [run for run in result["runs"] if run.get("obs")]
sizes = np.asarray([run["size"] for run in runs], dtype=float)
energies = np.asarray([run["obs"][0]["value"] for run in runs])
oracles = np.asarray([run["obs"][0]["oracle"] for run in runs])
sigmas = np.asarray([run["obs"][0]["sigma"] for run in runs])
errors = np.asarray([run["obs"][0]["rel_err"] for run in runs])
passed = np.asarray([run["vmc"]["convergence_passed"] for run in runs])

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 8,
        "axes.labelsize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
    }
)
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8), constrained_layout=True)
blue = "#0072B2"
orange = "#E69F00"
red = "#D55E00"

axes[0].axhline(oracles[0], linestyle="--", color="black", linewidth=1.2, label="Lieb-Wu L→∞")
axes[0].errorbar(
    sizes[passed],
    energies[passed],
    yerr=sigmas[passed],
    fmt="o-",
    color=blue,
    markerfacecolor="white",
    capsize=2.5,
    linewidth=1.2,
    label="Passed VMC gate",
)
axes[0].errorbar(
    sizes[~passed],
    energies[~passed],
    yerr=sigmas[~passed],
    fmt="x",
    color=red,
    capsize=2.5,
    linewidth=1.2,
    markersize=6,
    label="Failed convergence gate",
)
tick_sizes = sorted({int(s) for s in sizes})
tick_labels = [str(s) for s in tick_sizes]
axes[0].set_xticks(tick_sizes, labels=tick_labels)
axes[0].set_xlabel("Chain length L")
axes[0].set_ylabel("Energy per site")
axes[0].legend(frameon=False, fontsize=7)

axes[1].plot(
    sizes[passed],
    errors[passed],
    "s-",
    color=orange,
    markerfacecolor="white",
    linewidth=1.2,
)
axes[1].plot(sizes[~passed], errors[~passed], "x", color=red, markersize=6)
axes[1].set_xticks(tick_sizes, labels=tick_labels)
axes[1].set_yscale("log")
axes[1].set_xlabel("Chain length L")
axes[1].set_ylabel("Relative error vs L→∞ oracle")

for label, axis in zip(("A", "B"), axes):
    axis.text(-0.16, 1.04, label, transform=axis.transAxes, fontweight="bold", fontsize=10)
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.grid(axis="y", color="0.9", linewidth=0.6)

fig.savefig(cell_dir / "ladder.png", dpi=600)
fig.savefig(cell_dir / "ladder.pdf")
