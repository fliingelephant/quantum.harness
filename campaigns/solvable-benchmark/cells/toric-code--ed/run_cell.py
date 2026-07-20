#!/usr/bin/env python3
"""Driver for the toric-code x ED benchmark cell. Runs one phase, compares each
result to the exact oracle (gsd=4, gap_pair=4, E0/qubit=-1 for every L), writes a
JSON. Phases: validate | frontier5 | frontier6.
"""
import json
import sys
import time

import numpy as np

import toric_ed as T

ORACLE = {"gsd": 4, "gap_pair": 4.0, "e0_per_qubit": -1.0}


def annotate(res):
    res["oracle"] = dict(ORACLE)
    res["gap_rel_err"] = abs(res["gap_pair"] - ORACLE["gap_pair"]) / ORACLE["gap_pair"]
    res["e0_per_qubit_rel_err"] = abs(res["e0_per_qubit"] - ORACLE["e0_per_qubit"]) \
        / abs(ORACLE["e0_per_qubit"])
    res["gsd_match"] = (res["gsd"] == ORACLE["gsd"])
    res["accept"] = bool(res["gsd_match"]
                         and res["gap_rel_err"] < 1e-8
                         and res["e0_per_qubit_rel_err"] < 1e-8)
    print(f"  -> L={res['L']} n={res['n_qubits']} route={res['route']} "
          f"gsd={res['gsd']}(oracle 4) gap={res['gap_pair']:.12g} "
          f"gap_rel_err={res['gap_rel_err']:.2e} accept={res['accept']}", flush=True)
    return res


def write(phase, runs):
    out = f"{phase}_results.json"
    with open(out, "w") as fh:
        json.dump({"phase": phase, "runs": runs}, fh, indent=2, allow_nan=True)
    print(f"WROTE {out}", flush=True)


def main():
    phase = sys.argv[1]
    if phase == "validate":
        # bug gate: flux-free vs full-space cross-check at L=2,3; flux-free at L=4.
        runs = [annotate(T.solve_fullspace(2)), annotate(T.solve_fluxfree(2)),
                annotate(T.solve_fullspace(3)), annotate(T.solve_fluxfree(3)),
                annotate(T.solve_fluxfree(4))]
        write("validate", runs)

    elif phase == "frontier5":
        # Gate the LOBPCG solver path at L=4 first (must reproduce the
        # eigsh-validated values) before spending the L=5 frontier run on it.
        # Why LOBPCG at L=5: ARPACK eigsh is LP64 -- its Lanczos basis D*ncv =
        # 2^26*40 = 2.68e9 elements overflows int32 at basis column 32 ->
        # SIGSEGV (job 10017836). LOBPCG is 64-bit NumPy end-to-end.
        gate = annotate(T.solve_fluxfree(4, k=8, solver="lobpcg"))
        if not gate["accept"]:
            write("frontier5", [gate])
            raise SystemExit("LOBPCG gate at L=4 FAILED; aborting L=5")
        runs = [gate, annotate(T.solve_fluxfree(5, k=8, solver="lobpcg"))]
        write("frontier5", runs)

    elif phase == "frontier6":
        # Record the rigorous memory wall FIRST (survives an OOM-kill of the
        # allocation attempt below), then attempt a single vector allocation for
        # literal evidence. L=6 flux-free sector dim = 2^(L^2+1) = 2^37.
        L = 6
        k = T.fluxfree_setup(L)[2]           # L^2+1 = 37
        D = 1 << k
        vec_gb = D * 8 / 2**30
        wall = {
            "L": L, "n_qubits": 2 * L * L, "route": "fluxfree",
            "sector_dim": int(D), "sector_dim_log2": int(k),
            "vector_gb_float64": vec_gb,
            "min_memory_gb_bare_krylov": 4 * vec_gb,  # psi_prev, psi, M psi + uint64 idx
            "largest_node_memory_gb": 3000,   # i96m3tu high-mem node
            "wall": ("flux-free vector = 2^37 x 8 B = %.0f GB. ANY Krylov iteration "
                     "needs >=3 such vectors (psi_prev, psi, M psi) plus the uint64 "
                     "index array = %.1f TB; degeneracy-resolving variants need far "
                     "more (LOBPCG block-8 ~ 6 blocks = %.0f TB; ARPACK ncv~40 = "
                     "%.0f TB) -- all exceed the 3 TB max-memory node (i96m3tu). "
                     "Translation reduction (/L^2=36) requires enumerating 2^37 ~ "
                     "1.4e11 representative states, infeasible within the 3 h wall. "
                     "Frontier is memory-bound at L=5."
                     % (vec_gb, 4 * vec_gb / 1024, 6 * 8 * vec_gb / 1024,
                        40 * vec_gb / 1024)),
        }
        write("frontier6", [wall])
        print("MEMWALL " + wall["wall"], flush=True)
        # literal attempt (separate subprocess in the sbatch script; may OOM-kill)
        try:
            print(f"attempting np.zeros(2^{k}) = {vec_gb:.0f} GB ...", flush=True)
            t0 = time.time()
            v = np.zeros(D, dtype=np.float64)
            v[0] = 1.0
            print(f"UNEXPECTED: allocated {vec_gb:.0f} GB in {time.time()-t0:.1f}s",
                  flush=True)
        except MemoryError as e:
            print(f"MemoryError as expected: {e}", flush=True)

    else:
        raise SystemExit(f"unknown phase {phase}")


if __name__ == "__main__":
    main()
