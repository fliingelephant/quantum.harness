#!/usr/bin/env python3
"""assemble_result.py — build result.json (brief schema) from fetched run manifests.

Reads each results/<run>/manifest.json produced by hubbard_polyopt.jl, plus a
{slurm_job: core_h} map (from sacct: Elapsed[h] x AllocCPUS), and emits the
cell's result.json. Observable is the certified lower bound on e0=E/L; oracle is
the thermodynamic Lieb-Wu value e0(U=4) = -0.5737293679.

Usage: assemble_result.py OUT.json COREH.json RESULTS_DIR run1 run2 ...
"""
import json, sys

out_path, coreh_path, results_dir, *runs = sys.argv[1:]
coreh = json.load(open(coreh_path))  # {"10016768": 1.5, ...}

rows = []
for run in runs:
    m = json.load(open(f"{results_dir}/{run}/manifest.json"))
    job = str(m.get("slurm_job"))
    rows.append({
        "size": m["size"],
        "observable": "e0_lower_bound_per_site",   # certified lower bound on E/L, half filling
        "value": m["e0_lb_per_site"],
        "oracle": m["oracle_e0_thermo"],
        "rel_err": m["rel_err_vs_thermo"],
        "slurm_job": m.get("slurm_job"),
        "core_h": coreh.get(job),
        # provenance (extra, beyond the required schema)
        "order": m["order"], "run": run,
        "termination_status": m["termination_status"],
        "moment_matrix_max_block": m["moment_matrix_max_block"],
        "clique_count": m["clique_count"],
        "valid_bound_vs_ed": m.get("valid_bound_vs_ed"),
        "assembly_s": m["assembly_s"], "solve_wall_s": m["solve_wall_s"],
    })

# Runs that consumed budget but produced no manifest (env failure / cancelled / walltime).
rows += [
    {"size": 6, "observable": "e0_lower_bound_per_site", "value": None, "oracle": -0.5737293678984545,
     "rel_err": None, "slurm_job": "10016709", "core_h": coreh.get("10016709"),
     "run": "hubbard-L6-U4-d2-val (attempt 1)",
     "termination_status": "FAILED_ENV (Julia 1.12 unavailable at resolve; fixed via cell-local 1.12.6)"},
    {"size": 32768, "observable": "e0_lower_bound_per_site", "value": None, "oracle": -0.5737293678984545,
     "rel_err": None, "slurm_job": "10016882", "core_h": coreh.get("10016882"),
     "run": "hubbard-L32768-U4-d2-frontier (attempt 1)",
     "termination_status": "CANCELLED (O(L^2) Hamiltonian-build stall in driver; superseded by pairwise-sum fix)"},
    {"size": 32768, "observable": "e0_lower_bound_per_site", "value": None, "oracle": -0.5737293678984545,
     "rel_err": None, "slurm_job": "10017246", "core_h": coreh.get("10017246"),
     "run": "hubbard-L32768-U4-d2-frontier2",
     "termination_status": "TIMEOUT (3h wall; compute_sparsity assembly alone exceeded remaining wall)"},
]

result = {
    "status": "COMPLETED",
    "software": "NCTSSoS.jl main (v0.1.0) + Clarabel on Julia 1.12.6",
    "method_route": "moment-SOHS (NPA) hierarchy, Fermionic (CAR) algebra, "
                    "particle-hole-symmetric Hubbard, correlative(MF)+term(MMD) sparsity, dual side",
    "observable_def": "e0 = E/L ground-state energy per site, half filling, PBC; certified LOWER bound. "
                      "Solved p-h-symmetric H_phs; e0 = objective/L + U/4 (Lieb: unconstrained GS at half filling).",
    "oracle_def": "thermodynamic Lieb-Wu e0(U=4) = -0.5737293679 (rel_err = |value-oracle|/|oracle|)",
    "runs": rows,
    "total_core_h": round(sum(r["core_h"] for r in rows if r["core_h"]), 2),
    "stop_reason": "Frontier fixed at L=16384 (32768 fermionic modes) by the 3h per-run walltime: "
                   "L=32768 TIMEOUT with measured superlinear phases (assembly ~L^1.36, solve ~L^1.12 "
                   "from L=256->16384 => ~5.3h at L=32768; both phases serial, wide cores no help). "
                   "Bound is the trivial kinetic bound -2t, exactly L-independent and identical at "
                   "order 2 and 3 (L=6 probe), so higher order cannot tighten it and no size below "
                   "the frontier carries extra information. Spend 49.6 of 200 core-h.",
}
json.dump(result, open(out_path, "w"), indent=2)
print(f"wrote {out_path} with {len(rows)} runs, total_core_h={result['total_core_h']}")
