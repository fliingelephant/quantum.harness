#!/usr/bin/env python3
"""Assemble result.json for the hubbard-1d-lieb-wu--qcs cell from fetched run
manifests + sacct accounting. Usage: assemble_result.py (from the cell dir)."""
import json
import pathlib

cell = pathlib.Path(__file__).resolve().parent
results = cell.parents[3] / "results"
ORACLE_THERMO = -0.5737293678984545

jobs = {
    "hub-qcs-val-L6": {"slurm_job": 10017109, "role": "neel-baseline"},
    "val2": {"slurm_job": 10017306, "role": "validation"},
    "frontier": {"slurm_job": 10017343, "role": "frontier-ladder"},
    "salvage": {"slurm_job": 10021495, "role": "frontier-refine-cancelled"},
    "zeroshot14": {"slurm_job": 10022434, "role": "zero-shot-transfer"},
    "opt14": {"slurm_job": 10022435, "role": "frontier-opt-cancelled"},
}

runs = []
for run_id, meta in jobs.items():
    manifest_path = results / run_id / "manifest.json"
    if not manifest_path.exists():
        continue
    manifest = json.loads(manifest_path.read_text())
    sacct_path = cell / f"sacct-{meta['slurm_job']}.txt"
    core_h = None
    if sacct_path.exists():
        fields = sacct_path.read_text().strip().split("|")
        core_h = float(fields[5]) / 3600.0
    total_block_wall = sum(b.get("wall_s", 0.0) for b in manifest["per_L"]) or 1.0
    for block in manifest["per_L"]:
        best = block["best"]
        checks = {
            "gradient_ad_fd": (block.get("gradient_check") or {}).get("abs_diff"),
            "number_dev": (block.get("number_check") or {}).get("abs_dev"),
            "tc_crosscheck": (block.get("tc_crosscheck") or {}).get("abs_diff"),
            "anchor_max_diff": max((a["abs_diff"] for a in block.get("anchor_evals", [])),
                                   default=None),
        }
        runs.append({
            "size": block["L"],
            "observable": "e0_per_site",
            "value": best["energy_per_site"],
            "oracle": ORACLE_THERMO,
            "rel_err": best["rel_err_thermo"],
            "oracle_finite_L": block.get("e0_finite"),
            "rel_err_finite_L": best["rel_err_finite"],
            "best_depth": best["depth"],
            "zero_shot": bool(best.get("zero_shot_transfer", False)),
            "reference_state": block.get("reference", "neel"),
            "slurm_job": meta["slurm_job"],
            "role": meta["role"],
            "core_h": None if core_h is None else
                round(core_h * block.get("wall_s", 0.0) / total_block_wall, 3),
            "checks": checks,
        })

largest = max(r["size"] for r in runs)
largest_optimized = max(r["size"] for r in runs if not r["zero_shot"])

# Audit trail: every real Slurm submission, straight from sacct
# (JobIDRaw|State|ExitCode|AllocCPUS|ElapsedRaw|CPUTimeRaw|Start|End|MaxRSS).
slurm_jobs = []
total_core_s = 0
for run_id, meta in jobs.items():
    f = (cell / f"sacct-{meta['slurm_job']}.txt").read_text().strip().split("|")
    total_core_s += int(f[5])
    slurm_jobs.append({
        "slurm_job": int(f[0]), "run_id": run_id, "role": meta["role"],
        "state": f[1], "alloc_cpus": int(f[3]), "elapsed_s": int(f[4]),
        "core_s": int(f[5]), "core_h": round(int(f[5]) / 3600.0, 4),
        "start": f[6], "end": f[7],
    })
total_core_h = total_core_s / 3600.0

result = {
    "status": "COMPLETED",
    "software": "TensorCircuit-NG 1.8.0 / JAX (CPU, complex128); "
                "jnp scan+remat statevector engine cross-validated against "
                "tc.Circuit+PauliStringSum2MVP in-job",
    "method_route": "dimer-reference number-conserving Hamiltonian-variational "
                    "ansatz VQE; exact full-statevector forward simulation; "
                    "reverse-mode AD (custom-VJP quadratic-form energy); "
                    "L-BFGS-B; cross-L warm transfer of translation-invariant "
                    "angles; blocked Jordan-Wigner encoding (2L qubits)",
    "jw_mapping_cost": "H gains 4 wrap-bond Pauli strings of weight L "
                       "(O(L) extra Pauli weight); within the fixed-number "
                       "sector the ansatz JW wrap string reduces to a parity "
                       "sign wrap_sign=(-1)^{L/2+1}, so ansatz gates stay "
                       "2-local — mapping overhead scales as O(L), negligible "
                       "vs the 2^{2L} statevector",
    "runs": runs,
    "largest_size": largest,
    "largest_optimized_size": largest_optimized,
    "slurm_jobs": slurm_jobs,
    "total_core_s": total_core_s,
    "total_core_h": round(total_core_h, 4),
    "stop_reason": "Iteration-cost wall, not qubit count: one L=14 (28-qubit) "
                   "energy evaluation costs 557.6 s on 16 CPUs (17.2 GB "
                   "statevector, DRAM-bound), so L-BFGS-B at L=14 does not fit "
                   "the 3 h walltime cap — frontier ladder (10017343) timed out "
                   "after banking L=12 optimized (rel_err_thermo 2.50e-2), and "
                   "the L=14 optimization re-submissions (10021495, 10022435) "
                   "never left contested queues and were cancelled at 0 core·s. "
                   "L=14 banked as a zero-shot cross-L transfer evaluation "
                   "(rel_err_thermo 2.46e-1, nit=0). L=16 (32 qubits) needs a "
                   "68.7 GB complex128 statevector plus AD workspace — beyond "
                   "the memory budget of available partitions. Spend 104.2 of "
                   "200 core·h.",
}
out = cell / "result.json"
out.write_text(json.dumps(result, indent=2) + "\n")
print(f"wrote {out}: {len(runs)} runs, largest={largest}, "
      f"total_core_h={result['total_core_h']}")
