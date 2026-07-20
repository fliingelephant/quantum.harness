#!/usr/bin/env python3
"""Append a fetched run manifest to the cell's result.json (Opus round-2).

Reads results/<run_name>/manifest.json (fetched via harness_slurm.sh fetch),
computes the oracle e0_per_site and rel_err, and appends a run entry in the
existing result.json schema. Slurm accounting (core_h, wall_s, state) is passed
explicitly from `sacct` so this script needs no cluster access.

Usage:
  append_runs.py --run-name R --job-id J --route translation|sparse \
                 --core-h C --wall-s W --state COMPLETED [--partition i64m512u]
"""
import argparse
import importlib.util
import json
import pathlib

p = argparse.ArgumentParser()
p.add_argument("--run-name", required=True)
p.add_argument("--job-id", type=int, required=True)
p.add_argument("--route", required=True, choices=("translation", "sparse"))
p.add_argument("--core-h", type=float, required=True)
p.add_argument("--wall-s", type=int, required=True)
p.add_argument("--state", default="COMPLETED")
p.add_argument("--partition", default="i64m512u")
p.add_argument("--cpus", type=int, default=1)
p.add_argument("--source", default="new-run", help="new-run or salvage-reuse")
args = p.parse_args()

cell_dir = pathlib.Path(__file__).resolve().parent
repo = cell_dir.parents[3]

# oracle
spec = importlib.util.spec_from_file_location(
    "tfim_oracle", repo / ".knowledge/solvable/tfim-chain/oracle.py"
)
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)

manifest_path = repo / "results" / args.run_name / "manifest.json"
m = json.loads(manifest_path.read_text())
size = int(m["size"])
value = float(m["energy_lower_bound_per_site"])
exact = float(oracle.compute(L=size, h=1.0, J=1.0)["e0_per_site"])
rel_err = abs(value - exact) / abs(exact)

obs = [{
    "name": "e0_lower_bound_per_site",
    "value": value,
    "oracle": exact,
    "rel_err": rel_err,
    "sigma": None,
}]

run = {
    "size": size,
    "order": int(m["order"]),
    "refinements": int(m.get("refinements", 0)),
    "route": args.route,
    "run_name": args.run_name,
    "run_status": args.state,
    "worker_model": "opus-4.8-sol (round 2)",
    "slurm_job": args.job_id,
    "partition": args.partition,
    "cpus": args.cpus,
    "core_h_sacct": args.core_h,
    "wall_s": args.wall_s,
    "provenance": args.source,
    "obs": obs,
    "solver_status": m.get("termination_status"),
    "raw_solver_status": m.get("raw_status"),
    "algorithm": m.get("algorithm"),
    "symmetry_reduction": m.get("symmetry_reduction"),
    "sign_symmetry": m.get("sign_symmetry"),
    "assembly_s": m.get("assembly_s"),
    "solve_wall_s": m.get("solve_wall_s"),
    "solver_time_s": m.get("solver_time_s"),
    "moment_matrix_block_count": m.get("moment_matrix_block_count"),
    "moment_matrix_max_block": m.get("moment_matrix_max_block"),
    "orbit_basis_size": m.get("orbit_basis_size"),
    "momentum_sector_count": m.get("momentum_sector_count"),
    "objective_history": m.get("objective_history"),
}

result_path = cell_dir / "result.json"
result = json.loads(result_path.read_text())
# de-dup: drop any prior append with the same run_name
result["runs"] = [r for r in result["runs"] if r.get("run_name") != args.run_name]
result["runs"].append(run)
result["core_hours_total"] = sum(r.get("core_h_sacct") or 0.0 for r in result["runs"])
result["largest_single_run_core_h"] = max(r.get("core_h_sacct") or 0.0 for r in result["runs"])
result["fuse_tripped"] = result["core_hours_total"] >= 200.0
result_path.write_text(json.dumps(result, indent=2) + "\n")

print(f"appended {args.run_name}: L={size} route={args.route} "
      f"E_lb/site={value:.12g} oracle={exact:.12g} rel_err={rel_err:.6e} "
      f"core_h={args.core_h:.4f} wall_s={args.wall_s} state={args.state}")
print(f"result.json core_hours_total={result['core_hours_total']:.4f} "
      f"runs={len(result['runs'])}")
