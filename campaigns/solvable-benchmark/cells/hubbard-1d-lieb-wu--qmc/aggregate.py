#!/usr/bin/env python3
"""Aggregate a fetched frontier/calibration run into an e0 estimate vs the oracle.

For each array chain, read cells/<id>/manifest.json (one CPMC-Lab variant: its
mixed-estimator e0_per_site, sigma, deltau, N_wlk, and the tau_int / drift_z
convergence diagnostics).  Group chains by (deltau, N_wlk), inverse-variance
average the seeds in each group, then fit the additive bias model

    e0(deltau, N_wlk) = c0 + a * deltau^2 + b / N_wlk

by weighted least squares.  The intercept c0 is the constrained-path energy per
site at deltau->0, N_wlk->inf; compare it to the Lieb-Wu thermodynamic oracle.
Also report the single least-biased grid point (smallest deltau, largest N_wlk)
as a cross-check on the extrapolation.  usage: aggregate.py results/<run>
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ORACLE = -0.5737293678984545  # e0_thermodynamic(U=4), Lieb-Wu

DROP_BLOCKS = int(__import__("os").environ.get("DROP_BLOCKS", "0"))  # discard this
# many leading measurement blocks per chain (projection-transient control; with a
# uniform block-beta every grid point's kept window then starts at the same beta),
# re-averaging e0 from the .mat block energies instead of the driver's all-block mean.


def load_chain(cell_dir):
    man = cell_dir / "manifest.json"
    if not man.exists():
        return None
    m = json.loads(man.read_text())
    v = m["variants"]
    v = v[0] if isinstance(v, list) else v
    L = int(m["L"])
    e0 = float(v["e0_per_site"])
    sigma = float(v["sigma_per_site"])
    if DROP_BLOCKS > 0:
        mats = list(cell_dir.glob("*.mat"))
        if mats:
            import scipy.io as sio
            E = np.asarray(sio.loadmat(mats[0])["E"]).ravel().real
            late = E[DROP_BLOCKS:]
            if len(late) >= 2:
                e0 = float(late.mean()) / L
                sigma = float(late.std(ddof=1) / math.sqrt(len(late))) / L
    return {
        "deltau": float(v["deltau"]), "N_wlk": int(v["N_wlk"]),
        "e0": e0, "sigma": sigma,
        "tau_int": float(v["tau_int_blocks"]), "drift_z": float(v["drift_z"]),
        "L": L,
    }


def wmean(vals, sigs):
    w = np.array([1.0 / max(s, 1e-12) ** 2 for s in sigs])
    v = np.array(vals)
    m = float((w * v).sum() / w.sum())
    se = float(1.0 / math.sqrt(w.sum()))
    return m, se


def main(*run_dirs):
    run_dir = Path(run_dirs[0])
    chains = []
    for rd in map(Path, run_dirs):
        spec = json.loads((rd / "run_spec.json").read_text())
        for c in spec["cells"]:
            ch = load_chain(rd / "cells" / c["cell_id"])
            if ch:
                chains.append(ch)
    if not chains:
        raise SystemExit("no manifests found")
    L = chains[0]["L"]

    groups = defaultdict(list)
    for ch in chains:
        groups[(ch["deltau"], ch["N_wlk"])].append(ch)

    print(f"L={L}  chains={len(chains)}  points={len(groups)}  oracle={ORACLE:.10f}")
    print(f"{'deltau':>7} {'N_wlk':>6} {'n':>3} {'e0':>12} {'sigma':>10} "
          f"{'max_tau':>7} {'max_driftz':>10}")
    pts = []
    for (dt, nw) in sorted(groups):
        g = groups[(dt, nw)]
        m, se = wmean([c["e0"] for c in g], [c["sigma"] for c in g])
        mtau = max(c["tau_int"] for c in g)
        mdz = max(c["drift_z"] for c in g)
        pts.append({"deltau": dt, "N_wlk": nw, "e0": m, "sigma": se,
                    "n": len(g), "max_tau": mtau, "max_drift_z": mdz})
        print(f"{dt:>7.4g} {nw:>6} {len(g):>3} {m:>12.7f} {se:>10.2e} "
              f"{mtau:>7.3f} {mdz:>10.3f}")

    # weighted 2D fit  e0 = c0 + a*deltau^2 + b/N_wlk
    X = np.array([[1.0, p["deltau"] ** 2, 1.0 / p["N_wlk"]] for p in pts])
    y = np.array([p["e0"] for p in pts])
    w = np.array([1.0 / p["sigma"] ** 2 for p in pts])
    Xw = X * np.sqrt(w)[:, None]
    yw = y * np.sqrt(w)
    beta, *_ = np.linalg.lstsq(Xw, yw, rcond=None)
    cov = np.linalg.inv(Xw.T @ Xw)
    c0, a, b = beta
    sig_c0 = math.sqrt(cov[0, 0])
    resid = y - X @ beta
    chi2 = float((w * resid ** 2).sum())
    dof = max(len(pts) - 3, 1)

    # least-biased raw point (smallest deltau, then largest N_wlk)
    best = sorted(pts, key=lambda p: (p["deltau"], -p["N_wlk"]))[0]

    rel = abs(c0 - ORACLE) / abs(ORACLE)
    print()
    print(f"fit: e0 = {c0:.7f} + ({a:+.4f})*deltau^2 + ({b:+.5f})/N_wlk")
    print(f"  intercept e0(dt->0,Nwlk->inf) = {c0:.7f} +/- {sig_c0:.2e}")
    print(f"  chi2/dof = {chi2:.2f}/{dof} = {chi2/dof:.2f}")
    print(f"  rel_err vs oracle             = {rel:.3e}  ({(c0-ORACLE):+.2e} abs)")
    print(f"  least-biased raw point dt={best['deltau']} Nwlk={best['N_wlk']}: "
          f"{best['e0']:.7f} +/- {best['sigma']:.2e} "
          f"(rel {abs(best['e0']-ORACLE)/abs(ORACLE):.3e})")

    out = {
        "L": L, "oracle": ORACLE, "n_chains": len(chains),
        "e0_extrapolated": c0, "sigma": sig_c0, "rel_err": rel,
        "fit": {"a_deltau2": a, "b_inv_nwlk": b, "chi2": chi2, "dof": dof},
        "points": pts,
        "least_biased_point": best,
        "max_drift_z": max(p["max_drift_z"] for p in pts),
        "max_tau_int_blocks": max(p["max_tau"] for p in pts),
    }
    (run_dir / "aggregate.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"\nwrote {run_dir}/aggregate.json")


if __name__ == "__main__":
    main(*sys.argv[1:])
