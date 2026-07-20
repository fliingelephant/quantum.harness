#!/usr/bin/env python3
"""Transient-resolved frontier analysis.

Pool the seeds of each (deltau, N_wlk) grid point block-index-wise (every seed
shares the block-beta grid), fit the pooled block means to

    e(beta) = e_inf + A * exp(-beta * Delta)

with Delta shared across grid points (the slow mode is a property of L, not of
deltau/N_wlk), amplitudes per point.  The fitted e_inf per point feeds the same
2D weighted fit  e_inf = c0 + a*deltau^2 + b/N_wlk  as the banked ladder.  Also
quote the anchor-prior variant: e_inf(anchor) - a_fit*deltau^2 - b_prior/N_wlk
with the banked population-bias prior b = 0.05 +/- 0.02.

usage: analyze_frontier.py results/<run>
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy.io as sio
from scipy.optimize import least_squares

ORACLE = -0.5737293678984545
B_PRIOR, B_PRIOR_SIG = 0.05, 0.02  # banked ladder population-control slope


def main(run_dir):
    run_dir = Path(run_dir)
    spec = json.loads((run_dir / "run_spec.json").read_text())
    raw = defaultdict(list)   # (dt, nw) -> list of block-energy arrays (per seed)
    meta = {}
    for c in spec["cells"]:
        cd = run_dir / "cells" / c["cell_id"]
        mats = list(cd.glob("*.mat"))
        if not mats:
            continue
        m = sio.loadmat(mats[0])
        L = int(m["Lx"][0, 0])
        dt = float(m["deltau"][0, 0]); nw = int(m["N_wlk"][0, 0])
        raw[(dt, nw)].append(np.asarray(m["E"]).ravel().real / L)
        meta[(dt, nw)] = {
            "L": L, "n_eqblk": int(m["N_eqblk"][0, 0]),
            "n_blksteps": int(m["N_blksteps"][0, 0]),
        }

    # pooled per-block-index means and errors; beta grid per point
    pts = []
    for key in sorted(raw):
        dt, nw = key
        E = np.vstack(raw[key])                    # seeds x blocks
        n_seeds, n_blk = E.shape
        mm = meta[key]
        block_beta = mm["n_blksteps"] * dt
        beta = block_beta * (mm["n_eqblk"] + 1 + np.arange(n_blk))
        mean = E.mean(axis=0)
        sem = E.std(axis=0, ddof=1) / math.sqrt(n_seeds)
        pts.append({"dt": dt, "nw": nw, "beta": beta, "mean": mean, "sem": sem,
                    "n_seeds": n_seeds, "n_blk": n_blk})
        print(f"point dt={dt} nw={nw}: {n_seeds} seeds x {n_blk} blocks, "
              f"beta [{beta[0]:.0f},{beta[-1]:.0f}], first/last pooled "
              f"{mean[0]:.5f}/{mean[-1]:.5f} (sem ~{sem.mean():.1e})")

    # joint fit: shared Delta, per-point (e_inf, A)
    n = len(pts)

    def resid(theta):
        delta = theta[0]
        out = []
        for i, p in enumerate(pts):
            e_inf, amp = theta[1 + 2 * i], theta[2 + 2 * i]
            model = e_inf + amp * np.exp(-p["beta"] * delta)
            out.append((model - p["mean"]) / p["sem"])
        return np.concatenate(out)

    theta0 = [0.02]
    for p in pts:
        theta0 += [p["mean"][-3:].mean(), 0.01]
    lo = [1e-4] + [-1.0, -0.5] * n
    hi = [1.0] + [0.0, 0.5] * n
    fit = least_squares(resid, theta0, bounds=(lo, hi))
    delta = fit.x[0]
    dof = sum(p["n_blk"] for p in pts) - len(fit.x)
    chi2 = float((fit.fun ** 2).sum())
    # parameter covariance from J^T J
    J = fit.jac
    cov = np.linalg.inv(J.T @ J) * chi2 / dof
    print(f"\nshared Delta_eff = {delta:.4f} +/- {math.sqrt(cov[0,0]):.4f}   "
          f"chi2/dof = {chi2:.1f}/{dof} = {chi2/dof:.2f}")

    rows = []
    for i, p in enumerate(pts):
        e_inf = fit.x[1 + 2 * i]; amp = fit.x[2 + 2 * i]
        sig = math.sqrt(cov[1 + 2 * i, 1 + 2 * i])
        rows.append({"deltau": p["dt"], "N_wlk": p["nw"], "e_inf": e_inf,
                     "sigma": sig, "amplitude": amp, "n_seeds": p["n_seeds"]})
        print(f"  dt={p['dt']:<6} nw={p['nw']:<4} e_inf={e_inf:.6f} +/- {sig:.1e}  "
              f"A={amp:+.4f}")

    # 2D bias fit on transient-corrected e_inf
    X = np.array([[1.0, r["deltau"] ** 2, 1.0 / r["N_wlk"]] for r in rows])
    y = np.array([r["e_inf"] for r in rows])
    w = np.array([1.0 / r["sigma"] ** 2 for r in rows])
    Xw = X * np.sqrt(w)[:, None]
    beta_ls, *_ = np.linalg.lstsq(Xw, y * np.sqrt(w), rcond=None)
    cov2 = np.linalg.inv(Xw.T @ Xw)
    c0, a, b = beta_ls
    resid2 = y - X @ beta_ls
    chi2_2 = float((w * resid2 ** 2).sum())
    sig_c0 = math.sqrt(cov2[0, 0])
    rel = abs(c0 - ORACLE) / abs(ORACLE)
    print(f"\n2D fit on e_inf: c0={c0:.6f} +/- {sig_c0:.1e}  a={a:+.3f}  b={b:+.4f}"
          f"  chi2/dof={chi2_2:.2f}/{len(rows)-3}")
    print(f"  rel_err vs oracle = {rel:.3e}")

    # anchor-prior variant
    anchor = max(rows, key=lambda r: r["n_seeds"])
    corr = anchor["e_inf"] - a * anchor["deltau"] ** 2 - B_PRIOR / anchor["N_wlk"]
    sig_a = math.sqrt(cov2[1, 1])
    sig_corr = math.sqrt(anchor["sigma"] ** 2 + (sig_a * anchor["deltau"] ** 2) ** 2
                         + (B_PRIOR_SIG / anchor["N_wlk"]) ** 2)
    rel_corr = abs(corr - ORACLE) / abs(ORACLE)
    print(f"anchor-prior: e0 = {corr:.6f} +/- {sig_corr:.1e}  "
          f"(anchor dt={anchor['deltau']} nw={anchor['N_wlk']}, banked b={B_PRIOR})"
          f"  rel_err = {rel_corr:.3e}")

    out = {
        "L": pts[0] and meta[(pts[0]["dt"], pts[0]["nw"])]["L"],
        "oracle": ORACLE,
        "delta_eff": delta,
        "points_e_inf": rows,
        "fit_2d": {"c0": c0, "sigma": sig_c0, "a": a, "b": b,
                   "chi2": chi2_2, "dof": len(rows) - 3, "rel_err": rel},
        "anchor_prior": {"e0": corr, "sigma": sig_corr, "rel_err": rel_corr,
                         "b_prior": B_PRIOR, "b_prior_sig": B_PRIOR_SIG},
    }
    (run_dir / "frontier-analysis.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"\nwrote {run_dir}/frontier-analysis.json")


if __name__ == "__main__":
    main(sys.argv[1])
