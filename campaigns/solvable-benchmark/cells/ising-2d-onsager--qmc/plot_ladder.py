#!/usr/bin/env python3
"""Render energy and oracle-relative-error evidence across accepted QMC rungs."""

import json
from pathlib import Path

import matplotlib.pyplot as plt


cell_dir = Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
points = []
for run in result["runs"]:
    if not run["role"].startswith("accepted"):
        continue
    energy = next(obs for obs in run["obs"] if obs["name"] == "internal_energy_per_site")
    points.append((run["size"], energy["value"], energy["sigma"], energy["oracle"], energy["rel_err"]))

sizes, values, sigmas, oracles, errors = map(list, zip(*points))
figure, axes = plt.subplots(2, 1, figsize=(6.4, 6.4), sharex=True, constrained_layout=True)
axes[0].errorbar(sizes, values, yerr=sigmas, marker="o", capsize=3, label="Carlo QMC")
axes[0].axhline(oracles[0], color="black", linestyle="--", label="Onsager u(Tc) = -sqrt(2)")
axes[0].set_ylabel("internal energy / site")
axes[0].legend(frameon=False)
axes[0].grid(alpha=0.25)
axes[1].loglog(sizes, errors, marker="o")
axes[1].set_xlabel("linear size L")
axes[1].set_ylabel("relative error vs thermodynamic oracle")
axes[1].grid(alpha=0.25, which="both")
figure.suptitle("2D Ising at Tc: local-update QMC size ladder")
figure.savefig(cell_dir / "ladder.png", dpi=180)
