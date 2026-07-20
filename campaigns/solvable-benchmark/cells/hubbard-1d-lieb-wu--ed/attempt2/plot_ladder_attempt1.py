#!/usr/bin/env python3
"""Render the required ladder artifact for a cell blocked before any ED rung."""

from pathlib import Path

import matplotlib.pyplot as plt


OUTPUT = Path(__file__).with_name("ladder.png")
ORACLE_E0_U4 = -0.5737294

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 8,
        "axes.labelsize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
    }
)

fig, ax = plt.subplots(figsize=(3.5, 2.5))
ax.axhline(
    ORACLE_E0_U4,
    color="#0072B2",
    linestyle="--",
    linewidth=1.3,
    label="Lieb–Wu thermodynamic anchor (U=4)",
)
ax.text(
    0.5,
    0.52,
    "No ED rungs\ncurrent XDiag documentation lookup failed",
    transform=ax.transAxes,
    ha="center",
    va="center",
    color="#D55E00",
    fontsize=9,
)
ax.set_xlim(4, 16)
ax.set_ylim(-0.66, -0.52)
ax.set_xlabel("Chain length L")
ax.set_ylabel("Ground-state energy per site E₀/L")
ax.legend(frameon=False, loc="lower right", fontsize=7)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
fig.tight_layout()
fig.savefig(OUTPUT, dpi=300)
