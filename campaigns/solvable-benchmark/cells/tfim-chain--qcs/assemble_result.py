#!/usr/bin/env python3
"""Assemble result.json for the tfim-chain x qcs cell.

Reads each completed rung's fetched manifest (results/<run_id>/manifest.json),
the per-job sacct capture (sacct-<jobid>.txt: JobID|State|Elapsed|CPUTimeRAW|MaxRSS),
pairs every value with the exact Jordan-Wigner oracle, and writes result.json.

Usage: python3 assemble_result.py   (from the cell dir)
"""
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
CELL = pathlib.Path(__file__).resolve().parent

# Exact e0_per_site (PBC, h=J=1, critical) from the Jordan-Wigner oracle:
#   cd .knowledge/solvable && uv run python tfim-chain/oracle.py --L <L> --h 1.0
# Verified against the live oracle 2026-07-20.
ORACLE_E0 = {
    64: -1.2733673854519645,
    128: -1.2732715032297468,
    256: -1.2732475342535265,
    512: -1.2732415421081735,
    1024: -1.2732400440780043,
}

# Completed rungs this round: (size, run_id, slurm_job, partition, cores).
RUNGS = [
    (256, "tfim-chain--qcs-L256", 10015914, "i64m512u", 1),
    (512, "tfim-chain--qcs-L512", 10015984, "i64m512u", 1),
    (1024, "tfim-chain--qcs-L1024", 10016867, "a128m512u", 8),
]

# Banked salvage-round evidence, re-verified against the oracle this round.
# Values from campaigns/solvable-benchmark/salvage-results/.../manifest.json;
# core_h from the salvage sacct captures (10015316 = 114 s, 10015329 = 458 s).
BANKED = [
    {"size": 64, "value": -1.2581914656819092, "slurm_job": 10015316,
     "partition": "i64m512u", "cores": 1, "core_h": 114 / 3600.0},
    {"size": 128, "value": -1.2604659897012653, "slurm_job": 10015329,
     "partition": "i64m512u", "cores": 1, "core_h": 458 / 3600.0},
]

# Non-completed runs this round (cost ledger; no observables).
FAILED_RUNS = [
    {"size": 1024, "slurm_job": 10015985, "partition": "i64m512u", "cores": 1,
     "state": "TIMEOUT", "core_h": 10528 / 3600.0,
     "note": "killed at 02:55:28 still mid-XLA-compile (serial compile > wall); no manifest"},
    {"size": 256, "slurm_job": 10015845, "partition": "i64m512u", "cores": 1,
     "state": "CANCELLED-by-worker", "core_h": 708 / 3600.0,
     "note": "cold-start Nelder-Mead stuck at e=-1.206 (~5% err) on the flat critical landscape; superseded by warm-start rerun"},
]


def sacct_core_h(jobid):
    f = CELL / f"sacct-{jobid}.txt"
    if not f.exists():
        return None, None
    for line in f.read_text().splitlines():
        parts = line.split("|")
        if parts and parts[0] == str(jobid):
            cpu_raw = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else None
            return (cpu_raw / 3600.0 if cpu_raw else None), cpu_raw
    return None, None


def main():
    runs = []
    for b in BANKED:
        orac = ORACLE_E0[b["size"]]
        runs.append({
            "size": b["size"], "observable": "e0_per_site", "value": b["value"],
            "oracle": orac, "rel_err": abs(b["value"] - orac) / abs(orac),
            "variational_bound_ok": b["value"] >= orac,
            "slurm_job": b["slurm_job"], "partition": b["partition"],
            "cores": b["cores"], "core_h": b["core_h"],
            "chi": 16, "depth": 4, "source": "banked-salvage (verified this round)",
        })
    for size, run_id, jobid, partition, cores in RUNGS:
        man = REPO / "results" / run_id / "manifest.json"
        if not man.exists():
            print(f"skip L={size}: no manifest at {man}", file=sys.stderr)
            continue
        j = json.loads(man.read_text())
        rec = j["best"]
        e = rec["energy_per_site"]
        orac = ORACLE_E0[size]
        core_h, cpu_raw = sacct_core_h(jobid)
        runs.append({
            "size": size, "observable": "e0_per_site", "value": e,
            "oracle": orac, "rel_err": abs(e - orac) / abs(orac),
            "variational_bound_ok": e >= orac,
            "slurm_job": jobid, "partition": partition, "cores": cores,
            "core_h": core_h, "cpu_time_raw_s": cpu_raw,
            "wall_s": j.get("total_wall_s"), "manifest_status": j.get("status"),
            "chi": rec["chi"], "depth": rec["depth"],
            "compile_s": rec["compile_s"], "optimizer_loop_s": rec["optimizer_loop_s"],
            "iterations": rec["iterations"], "source": "this-round",
        })

    this_round = [r for r in runs if r.get("source") == "this-round"]
    total_this_round = sum(r["core_h"] for r in this_round) + sum(f["core_h"] for f in FAILED_RUNS)

    result = {
        "cell": "tfim-chain--qcs",
        "base_commit": "94c86774f88bb196eabb128690fe30a3b18a143a",
        "worker_model": "claude-fable-5",
        "method_route": "VQE, MPS-circuit forward simulation, Hamiltonian-variational ansatz (open entangler layer, PBC Hamiltonian), gradient-free Nelder-Mead (AD invalid on truncated-SVD MPS), warm-started from banked L=128 optimum",
        "software": "TensorCircuit-NG 1.8.0 / JAX 0.10.2 (CPU backend), complex128, greedy contractor",
        "status": "COMPLETED",
        "runs": runs,
        "failed_runs": FAILED_RUNS,
        "core_hours_total_this_round": round(total_this_round, 4),
        "largest_single_run_core_h": max(r["core_h"] for r in this_round),
        "largest_size": max(r["size"] for r in runs),
        "fuse_tripped": False,
        "stop_reason": (
            "L=2048 exceeds the per-run caps from both sides: XLA compile of the unrolled 2L-term "
            "Pauli objective grows >=x4 per size doubling (measured 1c series 35/129/450/2447 s for "
            "L=64..512; 1c L=1024 TIMEOUT at 2:55:28 mid-compile; 8c L=1024 compile 4891 s), "
            "projecting an 8c L=2048 compile of ~5.5-7.5 h > 3 h walltime cap; compile parallelism is "
            "measured ~2.1x at 8c and wider geometry cannot rescue it within the 100 core-h cap. "
            "Frontier: L=1024 COMPLETED at rel_err 8.50e-3 (residual = depth-4 ansatz limit, chi=16 exact for this depth)."
        ),
        "deviations": [
            {"cell": "tfim-chain--qcs", "rule": "R4",
             "what": "added incremental write_manifest('partial') after each completed rung to the proven salvage-round script",
             "why": "salvage-on-timeout: the salvage round lost its converged L=256 value to a walltime kill after full convergence; change is I/O-only, numerics untouched",
             "evidence": "tfim_qcs.py:338; run.log ROUND 2 header"},
            {"cell": "tfim-chain--qcs", "rule": "R3",
             "what": "replaced failed cold start with warm-start from the banked L=128 chi=16/depth=4 optimum for all rungs (HVA angles are L-independent)",
             "why": "cold Nelder-Mead stuck at e=-1.206 (~5% err) at L=256 on the flat critical landscape; warm-start validated: iter=1 reproduces the converged energy at every size",
             "evidence": "run.log 19:05-19:24 entries; results/tfim-chain--qcs-L256/manifest.json"},
            {"cell": "tfim-chain--qcs", "rule": "R2",
             "what": "timeout-retry of the L=1024 rung, once, with geometry change 1c/i64m512u -> 8c/a128m512u",
             "why": "1c attempt TIMEOUT mid-compile; smoke-measured compile parallelism (1.61x at 8c) plus uncontended a128m512u node (1 idle, 0 pending vs 71 pending on i64m512u); 8c x 3h = 24 core-h request <= 100 cap",
             "evidence": "sacct-10015985.txt (TIMEOUT); sacct-10016867.txt (COMPLETED 40488 s); run.log 22:21-22:35"},
        ],
        "artifacts": ["tfim_qcs.py", "submit_rung.sh", "assemble_result.py", "plot_ladder.py",
                      "ladder.png", "run.log", "choices.json", "worker-report.md"],
    }
    (CELL / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    for r in runs:
        print(f"L={r['size']:5d}: value={r['value']:.10f} oracle={r['oracle']:.10f} "
              f"rel_err={r['rel_err']:.4e} bound_ok={r['variational_bound_ok']} core_h={r['core_h']:.3f} [{r.get('source','')}]")
    print(f"\nwrote {CELL / 'result.json'}  core_h_this_round={total_this_round:.4f}")


if __name__ == "__main__":
    main()
