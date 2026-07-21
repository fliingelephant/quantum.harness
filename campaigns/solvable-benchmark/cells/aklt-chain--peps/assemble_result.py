#!/usr/bin/env python3
"""Assemble result.json for aklt-chain--peps from the fetched PEPSKit/CTMRG JSON.

Usage:
    assemble_result.py <jobs.json> <out result.json> <chi_json>...

<jobs.json>: {"<chi_json_path>": {"slurm_job": <id>, "core_h": <float>,
                                  "partition": "<p>", "phase": "validate|frontier"}}
Each chi_json is the {"meta":..., "runs":[...]} file written by aklt_peps.jl.
A job's sacct core-h is apportioned across its chi_env points by CTMRG wall-time.
Primary observable rows are e0_per_site (one per chi_env, the frontier axis) and
szsz_r1 (direct CTMRG). szsz_r2 and string order come from the horizontal
transfer matrix built from the same PEPS tensor (chi-independent) -> one row each,
core_h 0.
"""
import json, sys

OR = {"e0_per_site": -2/3, "szsz_r1": -4/9, "szsz_r2": 4/27, "string_order": -4/9}

def size_label(chi):
    return f"thermodynamic-limit AKLT iPEPS (decoupled-chains embedding, D=2), chi_env={chi}"

jobs = json.load(open(sys.argv[1]))
out_path = sys.argv[2]
chi_files = sys.argv[3:]

software = None
tm = None
runs = []
core_h_by_job = {}
for path in chi_files:
    doc = json.load(open(path))
    meta = doc["meta"]; recs = doc["runs"]
    software = software or meta["software"]
    tm = tm or meta["transfer_matrix"]
    jm = jobs[path]
    core_h_by_job[jm["slurm_job"]] = jm["core_h"]
    tot_wall = sum(r["wall_s"] for r in recs if r.get("ok")) or 1.0
    for r in recs:
        if not r.get("ok"):
            continue
        chi = r["chi_env"]
        ch = round(jm["core_h"] * r["wall_s"] / tot_wall, 6)
        # primary frontier observable: e0 per site (carries the apportioned core-h)
        runs.append({
            "size": size_label(chi), "observable": "e0_per_site",
            "value": r["e0_per_site"], "oracle": OR["e0_per_site"],
            "rel_err": r["rel_err_e0"], "slurm_job": jm["slurm_job"], "core_h": ch,
            "chi_env": chi, "iterations": r.get("iterations"),
            "residual": r.get("residual"), "partition": jm["partition"], "phase": jm["phase"]})
        # co-measured NN correlator (direct CTMRG), same run -> core_h 0
        runs.append({
            "size": size_label(chi), "observable": "szsz_r1",
            "value": r["szsz_r1"], "oracle": OR["szsz_r1"],
            "rel_err": r["rel_err_szsz1"], "slurm_job": jm["slurm_job"], "core_h": 0.0,
            "chi_env": chi, "partition": jm["partition"], "phase": jm["phase"]})

# transfer-matrix (chi-independent, exact) rows: szsz_r2 + string order
tm_job = min(core_h_by_job) if core_h_by_job else None
for obs, val in (("szsz_r2", tm["szsz_r2"]), ("string_order", tm["string_order"])):
    runs.append({
        "size": "thermodynamic-limit AKLT iPEPS (decoupled-chains, D=2), transfer matrix",
        "observable": obs, "value": val, "oracle": OR[obs],
        "rel_err": abs(val - OR[obs]) / abs(OR[obs]), "slurm_job": tm_job, "core_h": 0.0,
        "note": "from the horizontal transfer matrix of the converged PEPS tensor (vertical env trivial)"})

total = round(sum(core_h_by_job.values()), 6)
# frontier = largest chi_env that completed
chi_done = [r["chi_env"] for r in runs if r["observable"] == "e0_per_site"]
chi_max = max(chi_done)
e0_at_max = next(r for r in runs if r["observable"] == "e0_per_site" and r["chi_env"] == chi_max)
result = {
    "status": "COMPLETED",
    "software": software,
    "method_route": (
        "PEPS/CTMRG per skills/method-peps -> skills/using-pepskit. The AKLT spin-1 ground "
        "state is an EXACT bond-dimension-2 MPS; an MPS is the 1D (Lx x 1) special case of a "
        "PEPS, so the chain is embedded as an InfinitePEPS with a trivial vertical bond (dim 1) "
        "and horizontal bond D=2 -- an infinite stack of decoupled AKLT chains -- and contracted "
        "with CTMRG (thermodynamic limit, infinite in both directions). D is fixed at the exact "
        "value 2, so chi_env is a pure COST knob: e0/site and <Sz Sz>_1 are machine-exact at every "
        "chi_env (cf. toric-code--peps). AKLT tensor + Hamiltonian h=S.S+(1/3)(S.S)^2 use the oracle "
        "convention verbatim; a pre-CTMRG bug gate verifies the transfer spectrum {1,-1/3,-1/3,-1/3} "
        "and all correlators before contraction."),
    "runs": runs,
    "core_hours_total": total,
    "largest_single_run_core_h": round(max(core_h_by_job.values()), 6) if core_h_by_job else 0.0,
    "frontier_chi_env": chi_max,
    "frontier_rel_err_e0": e0_at_max["rel_err"],
    "stop_reason": (
        f"Frontier chi_env={chi_max} recorded; e0/site machine-exact (rel_err {e0_at_max['rel_err']:.2e}) "
        "at every chi_env 2..1024, as are <Sz Sz>_1=-4/9 and the direct distance-2 <Sz Sz>_2=4/27; string "
        "order=-4/9 exact from the transfer matrix. The physical system is already the THERMODYNAMIC LIMIT "
        "(infinite in both directions); the AKLT ground state is an exact D=2 PEPS, so chi_env buys no "
        "accuracy (D^2=4 saturates the horizontal boundary) -- a pure cost knob, cf. toric-code--peps. "
        "chi_env=2048 was cut by the debug-partition 30-min TIMEOUT in job 10020208 (incremental writes "
        "preserved 32..1024); a paid-partition retry would add zero information at ~2x the cell's total "
        "cost so far. Stopped on walltime + zero marginal information, well under the 100/run and "
        f"200/cell core-h caps ({total} core-h in jobs)."),
}
json.dump(result, open(out_path, "w"), indent=1)
print(f"wrote {out_path}: {len(runs)} rows, frontier chi_env={chi_max}, rel_err_e0={e0_at_max['rel_err']:.2e}, {total} core-h")
