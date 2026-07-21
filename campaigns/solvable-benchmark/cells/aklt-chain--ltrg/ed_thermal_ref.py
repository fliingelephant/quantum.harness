"""Exact finite-T reference for the AKLT PBC ring: u(beta), f(beta).

Uses the oracle's own aklt_H(L, pbc=True), so the Hamiltonian convention is
guaranteed identical to the benchmark oracle
    H = sum_bond [ S_i.S_j + (1/3)(S_i.S_j)^2 ].
Full dense diagonalization; u = <H>/L, f = -(1/(beta L)) ln Tr e^{-beta H}.
These are the apples-to-apples targets for a *finite-L* LTRG run (same L, PBC),
independent of the beta->inf ground-state limit -- a strict engine bug gate.
"""
import json
import sys
from pathlib import Path

import numpy as np

ORACLE_DIR = Path("/Users/zhou/workflow/qh-cells/aklt-chain--ltrg/.knowledge/solvable")
sys.path.insert(0, str(ORACLE_DIR))
import importlib.util

spec = importlib.util.spec_from_file_location("aklt_oracle", ORACLE_DIR / "aklt-chain" / "oracle.py")
oracle = importlib.util.module_from_spec(spec)
sys.modules["_lib"] = importlib.import_module("_lib")  # ensure package importable
spec.loader.exec_module(oracle)


def thermal(L, betas):
    H = oracle.aklt_H(L, pbc=True).toarray()
    H = 0.5 * (H + H.conj().T)
    w = np.linalg.eigvalsh(H)          # eigenvalues only (u, f need trace quantities)
    Hfull = H
    evals, evecs = np.linalg.eigh(Hfull)
    out = {}
    for beta in betas:
        shift = evals.min()
        boltz = np.exp(-beta * (evals - shift))
        Z = boltz.sum()
        u = float((evals * boltz).sum() / Z / L)          # <H>/L
        lnZ = np.log(Z) - beta * shift                    # ln Tr e^{-beta H}
        f = float(-lnZ / (beta * L))                      # free energy per site
        out[f"{beta:g}"] = {"u": u, "f": f}
    return out, float(evals.min() / L)


if __name__ == "__main__":
    betas = [0.5, 1.0, 2.0, 4.0, 8.0, 16.0]
    result = {"convention": "H = sum_bond [S_i.S_j + (1/3)(S_i.S_j)^2], PBC",
              "oracle_e0_per_site": -2.0 / 3.0, "L": {}}
    for L in (6, 8):
        thermo, e0L = thermal(L, betas)
        result["L"][str(L)] = {"e0_per_site_finiteL": e0L, "thermal": thermo}
        print(f"L={L}: e0/site(finite,beta=inf) = {e0L:.10f}")
        for b in betas:
            d = thermo[f"{b:g}"]
            print(f"   beta={b:5g}  u={d['u']:.10f}  f={d['f']:.10f}")
    out_path = Path(__file__).parent / "ed_thermal_ref.json"
    out_path.write_text(json.dumps(result, indent=2))
    print(f"wrote {out_path}")
