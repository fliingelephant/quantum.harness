#!/usr/bin/env python3
"""Fit the projection transient E(beta) = E_inf + A*exp(-beta*Delta_eff) from a
fetched calibration run, per L, to size the frontier's beta_total.

For each chain: beta_k = N_blksteps*deltau*(N_eqblk + k) is the imaginary time at
measurement block k; E_k the block energy.  A 3-parameter exponential fit gives
E_inf (projected energy), Delta_eff (effective projection gap), and the residual
A*exp(-beta*Delta_eff) at candidate beta_total values.  Bias-corrected E_inf uses
the banked Trotter (0.46*deltau^2) and population (0.05/N_wlk) coefficients so it
can be compared to the Lieb-Wu oracle.  usage: analyze_convergence.py results/<run>
"""
import json
import sys
from pathlib import Path

import numpy as np
import scipy.io as sio
from scipy.optimize import curve_fit

ORACLE = -0.5737293678984545
A_TROTTER, B_POP = 0.46, 0.05  # banked bias coefficients


def main(run_dir):
    run_dir = Path(run_dir)
    spec = json.loads((run_dir / "run_spec.json").read_text())
    for c in spec["cells"]:
        cd = run_dir / "cells" / c["cell_id"]
        mats = list(cd.glob("*.mat"))
        if not mats:
            print(f"{c['cell_id']}: no .mat"); continue
        m = sio.loadmat(mats[0])
        E = np.asarray(m["E"]).ravel().real
        L = int(m["Lx"][0, 0])
        deltau = float(m["deltau"][0, 0]); n_wlk = int(m["N_wlk"][0, 0])
        n_eqblk = int(m["N_eqblk"][0, 0]); n_blksteps = int(m["N_blksteps"][0, 0])
        e = E / L
        beta = n_blksteps * deltau * (n_eqblk + 1 + np.arange(len(e)))
        bias = A_TROTTER * deltau ** 2 + B_POP / n_wlk

        # robust exp fit (fall back to late-block mean if it fails)
        def model(b, einf, amp, dlt):
            return einf + amp * np.exp(-b * dlt)
        einf = None
        try:
            p0 = [e[-4:].mean(), e[0] - e[-1], 0.1]
            popt, _ = curve_fit(model, beta, e, p0=p0, maxfev=20000,
                                bounds=([-1, -1, 1e-3], [0, 1, 5]))
            einf, amp, dlt = popt
        except Exception:
            amp = dlt = float("nan")
        late = e[len(e) // 2:].mean()
        print(f"\n{c['cell_id']} L={L} dt={deltau} Nw={n_wlk} beta=[{beta[0]:.0f},{beta[-1]:.0f}] "
              f"bias={bias:.2e}")
        print(f"  raw all-block e0={e.mean():.5f}  late-half e0={late:.5f}  "
              f"late-corr={late-bias:+.5f} (oracle {ORACLE:.5f})")
        if einf is not None:
            print(f"  fit E_inf={einf:.5f}  A={amp:+.4f}  Delta_eff={dlt:.4f}  "
                  f"E_inf-bias={einf-bias:+.5f} resid_vs_oracle={(einf-bias)-ORACLE:+.2e}")
            for bt in (120, 160, 200, 300):
                print(f"    residual at beta_total={bt}: {amp*np.exp(-bt*dlt):+.2e}")


if __name__ == "__main__":
    main(sys.argv[1])
