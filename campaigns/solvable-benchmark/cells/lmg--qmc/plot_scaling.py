#!/usr/bin/env python3
"""Scaling figure for the lmg--qmc cell: SSE-QMC vs the exact LMG oracle.

Panel A: e0/N vs N — QMC points (error bars) over the exact finite-N oracle
curve, both approaching the thermodynamic limit −5/16.
Panel B: |rel_err| vs N with the statistical-error band expectation.

Usage: plot_scaling.py <out.png> <results.json> [<results.json> ...]
"""
import json
import sys

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, "/Users/zhou/workflow/qh-cells/lmg--qmc/campaigns/solvable-benchmark/cells/lmg--qmc")
from aggregate import main as aggregate_main, oracle_e0

OKABE_ITO = ["#0072B2", "#D55E00", "#009E73", "#E69F00", "#CC79A7", "#000000"]

mpl.rcParams.update({
    "font.family": "sans-serif", "font.size": 8, "axes.labelsize": 9,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.prop_cycle": mpl.cycler(color=OKABE_ITO),
})


def collect(paths):
    rows = aggregate_main(paths)
    # keep the largest-beta row per N (most converged); rows already combined over seeds
    best = {}
    for r in rows:
        if r["N"] not in best or r["beta"] > best[r["N"]]["beta"]:
            best[r["N"]] = r
    return sorted(best.values(), key=lambda r: r["N"])


def main(out, paths):
    rows = collect(paths)
    N = np.array([r["N"] for r in rows], float)
    e0 = np.array([r["e0"] for r in rows])
    err = np.array([r["err"] for r in rows])
    rel = np.array([r["rel_err"] for r in rows])

    Ngrid = np.geomspace(N.min() / 1.5, N.max() * 1.5, 40)
    oracle_curve = np.array([oracle_e0(int(n)) for n in Ngrid])

    fig, (axA, axB) = plt.subplots(1, 2, figsize=(7.0, 2.6))

    axA.semilogx(Ngrid, oracle_curve, "-", color=OKABE_ITO[5], lw=1,
                 label="exact oracle e₀(N)")
    axA.axhline(-0.3125, color=OKABE_ITO[2], lw=0.8, ls="--",
                label="thermodynamic −5/16")
    axA.errorbar(N, e0, yerr=err, fmt="o", ms=4, capsize=2.5,
                 color=OKABE_ITO[1], zorder=5, label="SSE-QMC (β→GS)")
    axA.set_xlabel("system size N (spins)")
    axA.set_ylabel("ground-state energy per spin")
    axA.legend(frameon=False, loc="upper right")
    axA.text(-0.18, 1.03, "A", transform=axA.transAxes, fontsize=10, fontweight="bold")

    axB.loglog(N, rel, "o-", ms=4, lw=0.8, color=OKABE_ITO[0], label="|rel. err| vs oracle")
    axB.loglog(N, err / 0.3125, "s--", ms=3, lw=0.8, color=OKABE_ITO[3],
               label="stat. error (1σ)")
    axB.set_xlabel("system size N (spins)")
    axB.set_ylabel("relative error of e₀")
    axB.legend(frameon=False)
    axB.text(-0.18, 1.03, "B", transform=axB.transAxes, fontsize=10, fontweight="bold")

    fig.tight_layout()
    fig.savefig(out, dpi=300)
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
