#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


cell_dir = Path(__file__).resolve().parent
data = json.loads((cell_dir / "ladder-data.json").read_text())
rows = data["sizes"]
sizes = np.array([row["L"] for row in rows], dtype=float)
values = np.array([row["estimate"] for row in rows])
errors = np.array([row["sigma"] for row in rows])
oracle = float(data["oracle"])
finite_fit = data.get("finite_size_fit")

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 8,
    "axes.labelsize": 9,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
})
fig, ax = plt.subplots(figsize=(3.5, 2.6))
ax.errorbar(
    1.0 / sizes**2,
    values,
    yerr=errors,
    color="#0072B2",
    marker="o",
    linestyle="-",
    linewidth=1.2,
    markersize=4,
    capsize=2,
    label="CPMC, Δτ→0 and N_walker→∞",
)
ax.axhline(oracle, color="#D55E00", linestyle="--", linewidth=1.1, label="Lieb–Wu thermodynamic oracle")
if finite_fit:
    x_fit = np.linspace(0.0, max(1.0 / sizes**2), 200)
    y_fit = finite_fit["e0_infinity"] + finite_fit["inverse_size2_coefficient"] * x_fit
    ax.plot(x_fit, y_fit, color="#0072B2", linestyle=":", linewidth=1.0, label="Linear 1/L² fit")
    ax.errorbar(
        [0.0], [finite_fit["e0_infinity"]], yerr=[finite_fit["sigma"]],
        color="#009E73", marker="s", linestyle="none", capsize=2,
        label="Finite-size extrapolation",
    )
for size, x, value in zip(sizes.astype(int), 1.0 / sizes**2, values):
    ax.annotate(f"L={size}", (x, value), xytext=(3, 4), textcoords="offset points", fontsize=6)
ax.set_xlabel("Inverse size squared, 1/L²")
ax.set_ylabel("Ground-state energy per site, E₀/L")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
handles, labels = ax.get_legend_handles_labels()
labels = [label.replace("N_walker", "N walkers") for label in labels]
ax.legend(handles, labels, frameon=False, fontsize=6, loc="best")
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=600)
fig.savefig(cell_dir / "ladder.pdf")
