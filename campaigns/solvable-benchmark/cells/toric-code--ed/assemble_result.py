#!/usr/bin/env python3
"""Assemble result.json from fetched phase JSONs + sacct core-hours.

usage: assemble_result.py <fetch_dir> <base_commit> \
         <validate_job> <validate_core_h> <frontier_job> <frontier_core_h>

<fetch_dir> holds validate_results.json, frontier5_results.json,
frontier6_results.json fetched from the cluster.
"""
import json
import sys

fetch, base, vjob, vch, fjob, fch = sys.argv[1:7]
vch, fch = float(vch), float(fch)


def load(name):
    with open(f"{fetch}/{name}") as fh:
        return json.load(fh)["runs"]


def run_entry(r, job, core_h):
    """One benchmark run: primary observable gap_pair, companions gsd + e0/qubit."""
    entry = {
        "size": r["n_qubits"], "L": r["L"], "n_qubits": r["n_qubits"],
        "route": r["route"], "solver": r.get("solver"),
        "sector_dim": r["sector_dim"],
        "observable": "gap_pair",
        "value": r["gap_pair"], "oracle": 4.0, "rel_err": r["gap_rel_err"],
        "companions": [
            {"observable": "gsd", "value": r["gsd"], "oracle": 4,
             "rel_err": 0.0 if r["gsd"] == 4 else 1.0},
            {"observable": "e0_per_qubit", "value": r["e0_per_qubit"],
             "oracle": -1.0, "rel_err": r["e0_per_qubit_rel_err"]},
        ],
        "accept": r["accept"], "wall_s": r.get("wall_s"),
        "slurm_job": job, "core_h": core_h,
    }
    if "max_residual" in r:
        entry["max_residual"] = r["max_residual"]
    return entry


val = load("validate_results.json")
front5 = load("frontier5_results.json")
front6 = load("frontier6_results.json")

# validation runs share the (free) debug job; attribute its core_h to the first.
# frontier5 = [L=4 LOBPCG gate, L=5 frontier]; attribute the job's core_h to L=5.
val_runs = [run_entry(r, vjob, vch if i == 0 else 0.0) for i, r in enumerate(val)]
front_runs = [run_entry(r, fjob, fch if i == len(front5) - 1 else 0.0)
              for i, r in enumerate(front5)]

frontier = front5[-1]
FAILED_ARPACK_CORE_H = 1.3111  # job 10017836, sacct CPUTimeRAW 4720 s
result = {
    "cell": "toric-code--ed",
    "base_commit": base,
    "status": "COMPLETED",
    "software": ("custom NumPy/SciPy exact diagonalization; matrix-free "
                 "scipy.sparse.linalg eigensolvers -- ARPACK eigsh Lanczos "
                 "(validation, D<=2^17) and LOBPCG block-Krylov (frontier, "
                 "D=2^26, where LP64 ARPACK's D*ncv>2^31 workspace segfaults); "
                 "numpy 2.4.6, scipy 1.17.1 (cell-private uv venv, Python 3.11)"),
    "model": ("toric code H = -sum_v A_v - sum_p B_p on an LxL square torus, "
              "spin-1/2 on 2L^2 edges, A_v=prod sigma^x (star), B_p=prod sigma^z "
              "(plaquette), J=1, PBC x PBC; matches .knowledge/solvable/toric-code/"
              "ORACLE.md"),
    "method_route": ("exact diagonalization restricted to the flux-free symmetry "
                     "sector (all plaquette charges B_p=+1): the sector is the GF(2) "
                     "null space of the LxL plaquette parity-check matrix (dim L^2+1), "
                     "parameterized by L^2+1 free coordinates so each star A_v acts as "
                     "XOR-by-constant on the index; M=-sum_v A_v is diagonalized "
                     "matrix-free by Lanczos/Krylov iteration (ARPACK Lanczos at "
                     "validation sizes, LOBPCG block-Krylov at the frontier) and "
                     "H=M-L^2 I. gsd and gap emerge from the numerical spectrum "
                     "(not the analytic stabilizer count)."),
    "observable_primary": "gap_pair (oracle 4, size-independent); companions gsd "
                          "(oracle 4) and e0_per_qubit (oracle -1)",
    "runs": val_runs + front_runs,
    "largest_size": frontier["n_qubits"],
    "largest_L": frontier["L"],
    "frontier_wall": front6[0],
    "failed_attempts": [{
        "slurm_job": 10017836, "size": 50, "L": 5, "core_h": FAILED_ARPACK_CORE_H,
        "stage": "frontier L=5, ARPACK eigsh",
        "evidence": "slurm-frontier-10017836.out: SIGSEGV after ~30 matvecs; "
                    "sacct MaxRSS 21462848K = ncv*D*8 = 40*2^26*8",
        "diagnosis": ("scipy ARPACK is LP64 (32-bit Fortran ints); Lanczos basis "
                      "D*ncv = 2^26*40 = 2.68e9 elements -- column offset j*D "
                      "crosses 2^31 at basis vector j=32 -> int32 overflow -> "
                      "segfault. The method-ed card's 32-bit-index pitfall, hit in "
                      "the solver workspace rather than in D."),
        "remedy": "same-route solver switch to LOBPCG (64-bit NumPy end-to-end), "
                  "gated at L=4 against the eigsh-validated values",
    }],
    "core_hours_total": round(vch + fch + FAILED_ARPACK_CORE_H, 4),
    "largest_single_run_core_h": round(max(fch, FAILED_ARPACK_CORE_H), 4),
    "deviations": [{
        "cell": "toric-code--ed", "rule": "R4",
        "what": "custom NumPy/SciPy build instead of XDiag/QuSpin",
        "why": ("method-ed 'Select software' sanctions a custom build when neither "
                "tool expresses the target: XDiag has no constrained basis (feature "
                "matrix) and QuSpin's user_basis enumerates by pre-check over the full "
                "2^(2L^2) space (infeasible at L>=5), so neither expresses the local "
                "Z2 plaquette-flux stabilizer sectors. Flux-free GF(2) enumeration + "
                "scipy Lanczos/Krylov eigensolvers is the sanctioned custom build; it "
                "is the mandated size lever (R3) turning effective D from 2^(2L^2) "
                "into 2^(L^2+1)."),
        "card_ref": "skills/method-ed/SKILL.md (Select software: custom-build clause)",
        "evidence": "frontier5_results.json",
    }],
    "stop_reason": (
        "Largest square torus reachable under the caps is L=5 (n=50 qubits, flux-free "
        "sector D=2^26), oracle-verified gap_pair=%.12g (rel_err %.2e), gsd=4, "
        "e0/qubit=-1. Frontier is MEMORY-bound: L=6 (n=72) flux-free needs a 2^37x8B="
        "1.1 TB Krylov vector (>=3 vectors + uint64 index > the 3 TB max-memory "
        "node), and the translation-reduced route requires enumerating 2^37~1.4e11 "
        "representative states (>3 h wall). Cores are not the binding lever (the "
        "matvec is a memory-bandwidth-bound gather); L=5 solves inside the wall."
        % (frontier["gap_pair"], frontier["gap_rel_err"])),
}

with open("result.json", "w") as fh:
    json.dump(result, fh, indent=2, allow_nan=True)
    fh.write("\n")
print("WROTE result.json  largest_size=%d (L=%d) gap_rel_err=%.2e core_h=%.3f"
      % (result["largest_size"], result["largest_L"],
         frontier["gap_rel_err"], result["core_hours_total"]))
