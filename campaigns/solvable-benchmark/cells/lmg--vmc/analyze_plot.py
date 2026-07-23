#!/usr/bin/env python3
"""Analyze + plot lmg--vmc results.

Reads all result JSONs (produced by lmg_vmc.py) in a directory, tabulates the
frontier ladder, fits the wall-time scaling exponent, and renders a 3-panel
figure: convergence curves, e0/N vs N with the exact oracle, and rel_err vs N.
"""
import glob
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load(d):
    runs = []
    for path in sorted(glob.glob(os.path.join(d, "*.json"))):
        try:
            obj = json.load(open(path))
        except Exception:
            continue
        if "result" not in obj:
            continue
        r = obj["result"]
        r["_file"] = os.path.basename(path)
        r["_history"] = obj.get("history", [])
        runs.append(r)
    # keep only converged-protocol runs (>=100 iters); 5-iter probes and the
    # 60-iter shortfall run are rate data, recorded separately
    return [r for r in runs if r.get("n_iter", 0) >= 100]


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "."
    runs = load(d)
    if not runs:
        print("no result JSONs found in", d)
        return
    runs.sort(key=lambda r: (r["N"], r.get("_file", "")))

    print(f"{'file':22s} {'N':>6s} {'ansatz':6s} {'value':>14s} {'oracle':>14s} "
          f"{'rel_err':>10s} {'var':>10s} {'R_hat':>7s} {'wall_s':>8s} {'npar':>7s}")
    for r in runs:
        print(f"{r['_file']:22s} {r['N']:6d} {r['ansatz']:6s} {r['value']:14.8f} "
              f"{r['oracle']:14.8f} {r['rel_err']:10.2e} {r['variance']:10.2e} "
              f"{r.get('R_hat', float('nan')):7.3f} {r['wall_s']:8.1f} "
              f"{r['n_parameters']:7d}")

    # wall-time scaling fit (use the rate-probe / frontier runs)
    Ns = np.array([r["N"] for r in runs], float)
    walls = np.array([r["wall_s"] for r in runs], float)
    mask = Ns >= 50
    if mask.sum() >= 2:
        p = np.polyfit(np.log(Ns[mask]), np.log(walls[mask]), 1)
        print(f"\nwall-time scaling: wall ~ N^{p[0]:.2f} "
              f"(over N in {Ns[mask].astype(int).tolist()})")

    # ---- figure ----
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.3))

    ax = axes[0]
    for r in runs:
        h = r["_history"]
        if not h:
            continue
        steps = [x["step"] for x in h]
        rel = [x["rel_err"] for x in h]
        ax.semilogy(steps, rel, label=f"N={r['N']}")
    ax.set_xlabel("SR step")
    ax.set_ylabel("rel. error vs oracle")
    ax.set_title("VMC convergence")
    ax.legend(fontsize=8)
    ax.grid(True, which="both", alpha=0.3)

    ax = axes[1]
    frontier = {}
    for r in runs:
        if r["N"] not in frontier or r["rel_err"] < frontier[r["N"]]["rel_err"]:
            frontier[r["N"]] = r
    fr = sorted(frontier.values(), key=lambda r: r["N"])
    Nf = np.array([r["N"] for r in fr])
    vf = np.array([r["value"] for r in fr])
    of = np.array([r["oracle"] for r in fr])
    errf = np.array([r.get("error_of_mean", 0.0) for r in fr])
    ax.plot(Nf, of, "k-", label="oracle (exact)")
    ax.errorbar(Nf, vf, yerr=errf, fmt="o", color="C3", label="VMC", capsize=3)
    ax.axhline(-0.3125, ls="--", color="0.5", label="thermodynamic -5/16")
    ax.set_xlabel("N (spins)")
    ax.set_ylabel("e0 per spin")
    ax.set_title("Ground energy per spin")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)

    ax = axes[2]
    relf = np.array([r["rel_err"] for r in fr])
    ax.semilogy(Nf, relf, "o-", color="C0")
    ax.set_xlabel("N (spins)")
    ax.set_ylabel("rel. error vs oracle")
    ax.set_title("Frontier accuracy")
    ax.grid(True, which="both", alpha=0.3)

    fig.tight_layout()
    out = os.path.join(d, "lmg_vmc_summary.png")
    fig.savefig(out, dpi=130)
    print("\nwrote", out)


if __name__ == "__main__":
    main()
