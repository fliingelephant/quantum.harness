"""AKLT chain x qcs frontier: largest-L ground-state observables via TensorCircuit-NG.

Route (see worker-report.md): the AKLT ground state is the EXACT bond-dimension-2
valence-bond-solid MPS, so accuracy is machine-limited at every L; the qcs frontier
is a *computational* wall.  We build the exact state as a qubit MPS (2 qubits/site,
Schwinger-triplet encoding) and load it into a TensorCircuit-NG MPSCircuit, then
measure with the circuit simulator's native expectation_ps.

Key qcs findings that set the route:
  * JAX + jit reproduces the tfim compile wall (XLA compile of the L-term objective
    grows ~4x per size doubling -> walls ~L=500).
  * AKLT is exact, so no VQE / no gradients / no jit are needed -> the *numpy*
    backend streams expectation_ps with NO compile wall, reaching far larger L.
  * expectation_ps re-canonicalizes per call (super-linear sweep), so the extensive
    total-energy sweep is parallelized across CPU workers (the "wide cores" lever):
    each worker rebuilds the (cheap, O(L)) MPS and measures a contiguous bond chunk.

Observables vs oracle (.knowledge/solvable/aklt-chain/oracle.py):
  * e0_per_site = E_total/(#bonds) -> -2/3   EXACT at every L (frustration-free);
    measured as the extensive sum over ALL L-1 OBC bonds (the size-defining quantity).
  * szsz_r1, szsz_r2 (bulk) -> -4/9, 4/27     (finite-L correction ~3^-L).
  * string_order (bulk window) -> -4/9.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aklt_qcs as aq  # noqa: E402

import tensorcircuit as tc  # noqa: E402

tc.set_backend("numpy")
tc.set_dtype("complex128")

_TERMS = aq.bond_pauli_terms()      # 34 Pauli strings for the 4-qubit bond operator
_TENSORS = None                     # per-process AKLT qubit-MPS (set by _init_worker)


def _pauli_expec(c, base, s):
    xs = [base + o for o, ch in enumerate(s) if ch == "X"]
    ys = [base + o for o, ch in enumerate(s) if ch == "Y"]
    zs = [base + o for o, ch in enumerate(s) if ch == "Z"]
    if not (xs or ys or zs):
        return 1.0
    return float(np.real(c.expectation_ps(x=xs, y=ys, z=zs)))


def _bond_energy(c, b):
    base = 2 * b
    return sum(co * _pauli_expec(c, base, s) for co, s in _TERMS)


def _chunk_energy(args):
    """Sum bond energies for bonds [lo, hi) on a freshly built MPSCircuit.
    _TENSORS is inherited via fork (copy-on-write) — never pickled to the worker."""
    L, lo, hi = args
    c = tc.MPSCircuit(2 * L, tensors=_TENSORS)
    return sum(_bond_energy(c, b) for b in range(lo, hi))


def measure_energy(L, tensors, workers):
    """Extensive total energy = sum over all L-1 OBC bonds, parallel across workers."""
    global _TENSORS
    _TENSORS = tensors                       # forked workers inherit this (no pickling)
    nb = L - 1
    if workers <= 1:
        return sum(_bond_energy(tc.MPSCircuit(2 * L, tensors=tensors), b) for b in range(nb))
    # contiguous chunks so each worker's canonical sweep is amortized
    edges = np.linspace(0, nb, workers + 1, dtype=int)
    tasks = [(L, int(edges[w]), int(edges[w + 1])) for w in range(workers) if edges[w + 1] > edges[w]]
    ctx = mp.get_context("fork")
    with ctx.Pool(len(tasks)) as pool:
        return float(sum(pool.map(_chunk_energy, tasks)))


def measure_szsz(c, i, r):
    ai, bi, aj, bj = 2 * i, 2 * i + 1, 2 * (i + r), 2 * (i + r) + 1
    val = 0.0
    for p in (ai, bi):
        for q in (aj, bj):
            val += float(np.real(c.expectation_ps(z=[p, q])))
    return 0.25 * val


def measure_string(c, i, j):
    """String order over a bulk window [i, j]; e^{i pi S^z}=-Z_a Z_b."""
    ai, bi, aj, bj = 2 * i, 2 * i + 1, 2 * j, 2 * j + 1
    interior = [q for k in range(i + 1, j) for q in (2 * k, 2 * k + 1)]
    sign = (-1.0) ** (j - i - 1)
    val = 0.0
    for p in (ai, bi):
        for q in (aj, bj):
            val += float(np.real(c.expectation_ps(z=[p] + interior + [q])))
    return 0.25 * sign * val


ORACLE = {"e0_per_site": -2.0 / 3.0, "szsz_r1": -4.0 / 9.0,
          "szsz_r2": 4.0 / 27.0, "string_order": -4.0 / 9.0}


def run_one(L, workers, string_window=40):
    t0 = time.time()
    tensors = aq.aklt_qubit_mps(L, pbc=False)
    t_build = time.time() - t0

    # extensive energy (all L-1 bonds), parallel
    t0 = time.time()
    E = measure_energy(L, tensors, workers)
    e0 = E / (L - 1)
    t_energy = time.time() - t0

    # bulk correlators + string order on a single central MPSCircuit
    t0 = time.time()
    c = tc.MPSCircuit(2 * L, tensors=tensors)
    c.normalize()
    i0 = L // 2
    szsz_r1 = measure_szsz(c, i0, 1)
    szsz_r2 = measure_szsz(c, i0, 2)
    w = min(string_window, L - 4)
    js = i0 + w
    string = measure_string(c, i0, js) if js <= L - 2 else measure_string(c, 1, L - 2)
    t_obs = time.time() - t0

    def rel(v, k):
        return abs(v - ORACLE[k]) / abs(ORACLE[k])

    return {
        "size": L, "workers": workers,
        "e0_per_site": e0, "e0_rel_err": rel(e0, "e0_per_site"),
        "E_total": E, "n_bonds": L - 1,
        "szsz_r1": szsz_r1, "szsz_r1_rel_err": rel(szsz_r1, "szsz_r1"),
        "szsz_r2": szsz_r2, "szsz_r2_rel_err": rel(szsz_r2, "szsz_r2"),
        "string_order": string, "string_rel_err": rel(string, "string_order"),
        "string_window": w,
        "t_build_s": t_build, "t_energy_s": t_energy, "t_obs_s": t_obs,
        "wall_s": t_build + t_energy + t_obs,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", type=int, nargs="+", required=True)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--out", type=str, default="manifest.json")
    ap.add_argument("--time-budget-s", type=float, default=9000.0,
                    help="stop before starting a rung that would risk the wall")
    args = ap.parse_args()

    out = Path(args.out)
    results = []
    t_start = time.time()
    last_L, last_wall = None, None       # for predicting the next rung's cost
    for L in args.sizes:
        elapsed = time.time() - t_start
        # predict this rung's wall from the previous rung (sweep ~ O(L^1.65)); stop
        # before starting a rung that would overrun the budget -> largest rung completes.
        if last_wall is not None:
            pred = last_wall * (L / last_L) ** 1.65
            if elapsed + 1.3 * pred > args.time_budget_s:
                print(f"[{elapsed:7.1f}s] STOP before L={L}: predicted {pred:.0f}s "
                      f"would overrun budget {args.time_budget_s}s", flush=True)
                break
        print(f"[{elapsed:7.1f}s] starting L={L} workers={args.workers}", flush=True)
        r = run_one(L, args.workers)
        last_L, last_wall = L, r["wall_s"]
        results.append(r)
        print(f"  L={L}: e0/site={r['e0_per_site']:.12f} rel={r['e0_rel_err']:.2e} "
              f"| szsz_r1 rel={r['szsz_r1_rel_err']:.2e} string rel={r['string_rel_err']:.2e} "
              f"| build={r['t_build_s']:.1f}s energy={r['t_energy_s']:.1f}s obs={r['t_obs_s']:.1f}s",
              flush=True)
        # incremental write: never lose a completed rung to a wall kill
        out.write_text(json.dumps({"cell": "aklt-chain--qcs", "runs": results}, indent=2))
        print(f"  wrote {out} ({len(results)} rungs)", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
