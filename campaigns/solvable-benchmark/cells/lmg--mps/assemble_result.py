#!/usr/bin/env python3
"""Assemble result.json for the lmg--mps cell.

Inputs (in this dir):
  run_N*_D*.json        per-point DMRG manifests fetched from the cluster
  sacct.tsv             TSV: JobID<TAB>State<TAB>ExitCode<TAB>Elapsed<TAB>CPUTimeRAW
                        (top-level job rows only, one per submission incl. cancelled)
  jobmap.json           {"<manifest_basename>": <job_id>, ...}  which job produced each point
Writes result.json.  core_h per run is attributed within a job proportional to
wall_physics_s so the per-run core_h sum equals that job's sacct CPUTimeRAW.
"""
import glob, json, os, sys, collections

here = os.path.dirname(os.path.abspath(__file__))

def load(p, default=None):
    fp = os.path.join(here, p)
    if not os.path.exists(fp):
        return default
    with open(fp) as f:
        return json.load(f)

# sacct: job_id -> (state, core_h)
sacct = {}
sacct_fp = os.path.join(here, "sacct.tsv")
with open(sacct_fp) as f:
    for line in f:
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 5 or parts[0] in ("JobID", ""):
            continue
        jid = parts[0].split(".")[0]           # keep top-level job rows
        if "." in parts[0]:
            continue
        state, cputimeraw = parts[1], parts[4]
        try:
            core_h = int(cputimeraw) / 3600.0
        except ValueError:
            core_h = 0.0
        sacct[jid] = {"state": state, "core_h": core_h}

jobmap = load("jobmap.json", {})

# manifests
mans = []
for f in sorted(glob.glob(os.path.join(here, "run_N*_D*.json"))):
    m = json.load(open(f))
    m["_basename"] = os.path.basename(f)
    m["_job"] = str(jobmap.get(os.path.basename(f), ""))
    mans.append(m)

# attribute core_h within each job by wall_physics_s share
wall_by_job = collections.defaultdict(float)
for m in mans:
    wall_by_job[m["_job"]] += m.get("wall_physics_s", 0.0)

runs = []
for m in sorted(mans, key=lambda x: (x["N"], x["D"])):
    job = m["_job"]
    job_core_h = sacct.get(job, {}).get("core_h", 0.0)
    share = (m["wall_physics_s"] / wall_by_job[job]) if wall_by_job[job] > 0 else 0.0
    runs.append({
        "size": m["N"], "D": m["D"], "observable": m["observable"],
        "value": m["value"], "oracle": m["oracle"], "rel_err": m["rel_err"],
        "maxbond": m.get("maxbond"), "sweeps": m.get("sweeps"),
        "wall_physics_s": m.get("wall_physics_s"),
        "slurm_job": int(job) if job else None,
        "core_h": round(job_core_h * share, 6),
    })

total_core_h = sum(v["core_h"] for v in sacct.values())
result = {
    "status": "COMPLETED",
    "software": "MPSKit.jl 0.13.13; MPSKitModels-free custom bond-3 long-range MPO; TensorKit.jl 0.17.1; Julia 1.11.6",
    "method_route": "finite DMRG (DMRG2) on the physical N-spin chain via an explicit "
                    "bond-dimension-3 long-range MPO for the all-to-all LMG coupling",
    "model_setup": "H = -(J/N) S_x^2 - h S_z, S_a=(1/2) sum sigma^a; J=1, h=0.5 (broken phase); "
                   "e0_per_spin vs exact j=N/2 collective-block oracle",
    "size_lever": "N = number of physical spins",
    "runs": runs,
    "slurm_accounting": {jid: v for jid, v in sorted(sacct.items())},
    "core_hours_total": round(total_core_h, 6),
    "stop_reason": "wall-scaling limit, not budget: measured per-sweep DMRG cost grows ~N^2 "
                   "(per-site rate doubles per 2x in N: 2.8/7.1/15.4 ms at N=16384/65536/131072, "
                   "D-independent at D=4 vs D=8) because any bond bipartition of the all-to-all "
                   "coupling has extensive effective-spectrum width, hardening the local Lanczos "
                   "solves. Next rungs all wall-killed mid-sweep-1 with zero yield: N=262144 in "
                   "10023105 (2h), N=2^20 in 10023251 (2h, single sweep extrapolates to ~18h), "
                   "N=2^21 in 10023264 (3h). Frontier: N=131072, internally converged "
                   "(2 sweeps, dE<1e-11), rel_err 1.87e-12; only 59.4 of 200 core·h spent — "
                   "additional budget cannot buy the next 4x rung under the 3h wall cap.",
}
with open(os.path.join(here, "result.json"), "w") as f:
    json.dump(result, f, indent=2)
print(f"wrote result.json: {len(runs)} runs, total {total_core_h:.3f} core.h across {len(sacct)} jobs")
for r in runs:
    print(f"  N={r['size']:>7} D={r['D']:>3} rel_err={r['rel_err']:.2e} "
          f"maxbond={r['maxbond']} core_h={r['core_h']:.3f} job={r['slurm_job']}")
