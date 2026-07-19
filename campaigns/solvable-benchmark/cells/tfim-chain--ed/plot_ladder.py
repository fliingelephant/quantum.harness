#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib.pyplot as plt


cell_dir = Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
planned_sizes = [8, 12, 16, 20, 24, 28, 32, 36, 40]


def trivial_dihedral_dimension(L):
    from math import gcd

    rotations = sum(2 ** gcd(L, k) for k in range(L))
    if L % 2:
        reflections = L * 2 ** ((L + 1) // 2)
    else:
        reflections = (L // 2) * (2 ** (L // 2 + 1) + 2 ** (L // 2))
    return (rotations + reflections) // (2 * L)


fig, ax = plt.subplots(figsize=(5.2, 3.2))
dimensions = [trivial_dihedral_dimension(L) for L in planned_sizes]
ax.plot(planned_sizes, dimensions, "o--", color="#0072B2", label="Planned ED ladder")

if result["runs"]:
    completed = [run["size"] for run in result["runs"]]
    completed_dims = [trivial_dihedral_dimension(L) for L in completed]
    ax.scatter(completed, completed_dims, color="#009E73", s=45, zorder=3, label="Completed")
else:
    ax.scatter([planned_sizes[0]], [dimensions[0]], marker="x", color="#D55E00", s=70, zorder=3, label="Blocked before submission")
    ax.annotate(
        "Wrapper cannot ship cell script",
        xy=(planned_sizes[0], dimensions[0]),
        xytext=(11, dimensions[1] * 2),
        arrowprops={"arrowstyle": "->", "color": "#D55E00"},
        fontsize=8,
    )

ax.set_yscale("log")
ax.set_xlabel("Chain length L")
ax.set_ylabel("Dihedral-sector dimension D")
ax.set_title("TFIM chain × ED size ladder")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.legend(frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=300)
