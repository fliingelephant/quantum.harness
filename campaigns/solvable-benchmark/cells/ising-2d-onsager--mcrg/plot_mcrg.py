#!/usr/bin/env python3
"""Render ladder.png: RG-exponent convergence vs blocking depth for the
validation (L=81) and production (L=6561) Swendsen MCRG runs, against the
exact Onsager values y_t = 1, y_h = 15/8. Run: python3 plot_mcrg.py"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
runs = [("L = 81 (validation)", "results/val-L81/L81-kc.manifest.json", "o"),
        ("L = 6561 (production)", "results/prod-L6561/manifest.json", "s")]

fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.8), dpi=160)
for (label, path, mark), color in zip(runs, ("#1f77b4", "#d62728")):
    m = json.load(open(HERE / path))
    ks = [p["pair"][0] for p in m["pairs"]]
    for ax, key in zip(axes, ("y_t", "y_h")):
        vals = [p[key] for p in m["pairs"]]
        errs = [p[key + "_se"] for p in m["pairs"]]
        ax.errorbar(ks, vals, yerr=errs, marker=mark, ms=5, lw=1.2,
                    capsize=3, label=label, color=color)
for ax, key, exact in zip(axes, ("y_t", "y_h"), (1.0, 1.875)):
    ax.axhline(exact, ls="--", lw=1, color="0.35",
               label=f"exact {key} = {exact}")
    ax.set_xlabel("blocking pair k (levels k, k+1; b = 3)")
    ax.set_ylabel(key)
    ax.legend(fontsize=7.5, loc="best")
axes[0].set_title("thermal exponent  y_t = 1/nu")
axes[1].set_title("magnetic exponent  y_h")
u = json.load(open(HERE / "results/prod-L6561/manifest.json"))[
    "observables"]["internal_energy_per_site"]
fig.suptitle(
    "Swendsen MCRG, 2D Ising at exact K_c - RG Jacobian eigen-exponents "
    f"(sampler gate: u(L=6561) = {u['value']:.6f} vs exact {u['exact']:.6f})",
    fontsize=8.5)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(HERE / "ladder.png")
print("wrote", HERE / "ladder.png")
