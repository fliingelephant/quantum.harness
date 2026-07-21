#!/usr/bin/env python3
"""Assemble result.json for aklt-chain--mps from the fetched MPSKit manifests.

Usage:
    assemble_result.py <jobs.json> <out result.json> <manifest.json>...

<jobs.json>: {"<manifest_path>": {"slurm_job": <id>, "core_h": <float>,
                                  "partition": "<p>", "phase": "validate|frontier"}}
Each job's sacct core-h is apportioned across its distinct physics runs
(one per VUMPS bond dim D or DMRG length L) by physics wall-time; auxiliary
observable rows (szsz/string share the D=2 VUMPS run) carry core_h 0.
"""
import json, sys

SOFTWARE = "MPSKit.jl 0.13.13 + MPSKitModels.jl 0.4.7 + TensorKit.jl 0.17.1 (Julia 1.11.6)"
METHOD = ("VUMPS uniform/infinite MPS (thermodynamic limit) + finite DMRG (OBC), per "
          "skills/method-mps -> skills/using-mpskit. The AKLT ground state is an EXACT "
          "bond-dimension-2 MPS, so D is a COST knob, not an accuracy knob (cf. toric-code--peps). "
          "Largest honest size = thermodynamic limit L=inf, reached directly at D=2 by VUMPS on a "
          "1-site uniform cell; all oracle observables (e0/site, <Sz Sz>_r, string order) come out "
          "machine-exact. Hamiltonian built manually as h = S.S + (1/3)(S.S)^2 to guarantee the "
          "oracle convention; correlators from the D=2 transfer matrix, replicating the oracle math.")

jobs = json.load(open(sys.argv[1]))
out_path = sys.argv[2]
manifests = sys.argv[3:]

# Optional bug-gate job recorded under the "__bug_gate__" key: its core-h counts
# toward the cell total and it is logged, but it adds no (duplicate) run rows.
bug_gate = jobs.pop("__bug_gate__", None)

runs = []
core_h_by_job = {}
for man_path in manifests:
    recs = json.load(open(man_path))
    meta = jobs[man_path]
    # distinct physics runs -> wall_s (group szsz/string under their D=2 e0 run)
    def key(r):
        return ("inf", r["D"]) if r["regime"] == "infinite" else ("fin", r["L"])
    wall = {}
    for r in recs:
        wall.setdefault(key(r), r["wall_s"])
    tot_wall = sum(wall.values()) or 1.0
    job_core_h = meta["core_h"]
    core_h_by_job[meta["slurm_job"]] = job_core_h
    seen = set()
    for r in recs:
        k = key(r)
        # primary row of each physics run carries the apportioned core-h; aux rows 0
        ch = round(job_core_h * wall[k] / tot_wall, 6) if k not in seen else 0.0
        seen.add(k)
        runs.append({
            "size": r["size"],
            "observable": r["observable"],
            "value": r["value"],
            "oracle": r["oracle"],
            "rel_err": r["rel_err"],
            "slurm_job": meta["slurm_job"],
            "core_h": ch,
            "regime": r["regime"],
            **({"D": r["D"]} if "D" in r else {}),
            **({"L": r["L"]} if "L" in r else {}),
            **({"bnorm": r["bnorm"]} if "bnorm" in r else {}),
            **({"xi": r["xi"]} if "xi" in r else {}),
            **({"n_schmidt_gt_1e-8": r["n_schmidt_gt_1e-8"]} if "n_schmidt_gt_1e-8" in r else {}),
            "partition": meta["partition"],
        })

bug_gate_core_h = bug_gate["core_h"] if bug_gate else 0.0
total_core_h = round(sum(core_h_by_job.values()) + bug_gate_core_h, 6)
result = {
    "cell": "aklt-chain--mps",
    "status": "COMPLETED",
    "software": SOFTWARE,
    "method_route": METHOD,
    "bug_gate": bug_gate,
    "runs": runs,
    "core_hours_total": total_core_h,
    "largest_single_run_core_h": round(max(list(core_h_by_job.values()) + [bug_gate_core_h]), 6),
    "stop_reason": (
        "Largest honest size = THERMODYNAMIC LIMIT (L=inf): the AKLT ground state is an exact "
        "bond-dimension-2 uniform MPS, so VUMPS at D=2 reproduces every oracle observable to machine "
        "precision (e0/site=-2/3, <Sz Sz>_1=-4/9, <Sz Sz>_2=4/27, string order=-4/9, xi=1/ln3). D is a "
        "cost knob, not an accuracy knob: the D-series 2->8 leaves the energy flat at -2/3 (rel_err ~1e-15) "
        "with exactly 2 non-zero Schmidt values, and finite DMRG gives E=-2(L-1)/3 exactly at every L up to "
        "512 (finite axis unbounded). No frontier to push -- the representation is exact -- so stopped well "
        f"under the 200 core-h budget ({total_core_h} core-h total)."),
}
json.dump(result, open(out_path, "w"), indent=1)
print(f"wrote {out_path}: {len(runs)} run rows, {total_core_h} core-h total")
