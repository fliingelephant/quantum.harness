#!/usr/bin/env python3
"""Render the empty size ladder for the scope-excluded Onsager-Ising x VMC cell."""

import json
from pathlib import Path

import matplotlib.pyplot as plt


cell_dir = Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
assert result["status_runtime"] == "UNSUITABLE"
assert result["runs"] == []

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 8,
        "axes.labelsize": 9,
        "axes.titlesize": 10,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
    }
)

fig, ax = plt.subplots(figsize=(5.2, 3.2))
ax.set_title("2D classical Ising x VMC size ladder")
ax.set_xlabel("Linear size L")
ax.set_ylabel("Internal energy per site u(T)")
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_xticks([])
ax.set_yticks([])
ax.text(
    0.5,
    0.57,
    "UNSUITABLE",
    ha="center",
    va="center",
    fontsize=15,
    fontweight="bold",
    color="#D55E00",
)
ax.text(
    0.5,
    0.37,
    "No ladder runs\nVMC card scope: zero-temperature ground-state energy minimization\nOracle target: finite-temperature classical Boltzmann ensemble",
    ha="center",
    va="center",
    fontsize=8,
    linespacing=1.45,
    color="#333333",
)
for spine in ax.spines.values():
    spine.set_color("#777777")
    spine.set_linewidth(0.8)

fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=300, bbox_inches="tight")
