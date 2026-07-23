#!/usr/bin/env python3
"""Rebuild run.log after the hpc2 re-run: cluster benchmark sections + local history."""
import json
import glob

VAL_JOB = "10047867"
front = json.load(open("result_frontier.json"))
rung = json.load(open("rung_cal.json"))
sanity = json.load(open("sanity_L1e6.json"))
cal_j = json.load(open("cal_jacobi_L1e8.json"))
cal_i = json.load(open("cal_inplace_L1e8.json"))
front_job = open("front_jobid.txt").read().strip()
sacct = open("sacct_final.txt").read().rstrip()

L = ["#" * 72,
     "# AKLT spin-1 chain x MF -- consolidated run log (hpc2 re-run, 2026-07-23)",
     "# oracle operator: H = sum_i [ S_i.S_{i+1} + (1/3)(S_i.S_{i+1})^2 ], PBC, spin-1",
     "# exact oracle e0/site = -2/3 (VBS); MF benchmark observable = ground_state_energy_per_site",
     "# Benchmark runs executed on hpc2 via scripts/harness_slurm.sh (supervisor-approved",
     "# re-run of the 2026-07-21 local-only record; see deviations.jsonl).",
     "#" * 72, "",
     "=" * 72,
     f"(1) L=8 ORACLE-SCALE VALIDATION -- hpc2 job {VAL_JOB} (debug, cpu1-75, 16 CPUs)",
     "    full gates: 2-site operator spectrum {-2/3 x4, +4/3 x5}; closed-form vs",
     "    direct bond energy 4e-16; 250-restart global min over periods 1-4 = -1/3;",
     "    SCF seed scan; dense-ED variational bound e_MF >= e_exact at L=2,4,6,8;",
     "    headline rel_err = 50.0000%.  Full transcript: slurm-10047867.out",
     "=" * 72, "",
     "engine cross-validation + timing calibration on cpu1-75 (same job):",
     f"  jacobi  L=1e8 16t: e0={cal_j['e_per_site']:.12f} wall={cal_j['wall_s']:.1f}s peak={cal_j['peak_rss_gb']:.1f}GB",
     f"  inplace L=1e8 16t: e0={cal_i['e_per_site']:.12f} wall={cal_i['wall_s']:.1f}s peak={cal_i['peak_rss_gb']:.1f}GB",
     "  (jacobi/inplace agree to float64; inplace = 24 B/site single-buffer red-black)", "",
     "=" * 72,
     f"(2) FRONTIER -- hpc2 job {front_job} (self-sized from on-node calibration)",
     "=" * 72,
     f"  sanity rung L=1e6 inplace: e0={sanity['e_per_site']:.12f} residual={sanity['scf_residual_max_change']:.1e}",
     f"  calibration rung L={rung['L']:.0e} inplace: e0={rung['e_per_site']:.12f} wall={rung['wall_s']:.1f}s "
     f"peak={rung['peak_rss_gb']:.1f}GB -> self-sized N from measured per-site cost",
     f"  FRONTIER L={front['L']:.3e} ({front['L']} sites) mode={front['mode']} threads={front['threads']}:",
     f"    e0_per_site = {front['e_per_site']:.14f}",
     f"    rel_err     = {front['rel_err']:.14f}",
     f"    SCF residual max_change = {front['scf_residual_max_change']:.3e} (sweeps={front['n_iter']})",
     f"    wall = {front['wall_s']:.1f} s, peak RSS = {front['peak_rss_gb']:.1f} GB", "",
     "sacct accounting (CPUTimeRaw seconds; cancelled-while-pending rows = 0):",
     sacct, "",
     "=" * 72,
     "(3) LOCAL HISTORY (2026-07-21 original record -- kept as cross-check history;",
     "    superseded as benchmark evidence by the cluster runs above)",
     "=" * 72,
     f"{'L (sites)':>14} {'e0_per_site':>18} {'rel_err':>14} {'wall_s':>9} {'peak_GB':>8}"]
for f in sorted(glob.glob("result_local_L*.json"), key=lambda p: json.load(open(p))["L"]):
    d = json.load(open(f))
    L.append(f"{d['L']:>14d} {d['e_per_site']:>18.14f} {d['rel_err']:>14.10f} "
             f"{d['wall_s']:>9.1f} {d['peak_rss_gb']:>8.2f}")
L += ["  (local Apple M-series; L=1e9 attempt OOM'd at 16 GB -> frontier_local_L1e9_OOM.log)", "",
      "physics gates transcript (2026-07-21 local, reproduced on-cluster in job "
      f"{VAL_JOB}): run_physics.log",
      "",
      "Every benchmark row: e0 = -1/3 exactly => rel_err = 0.5 (50%) INDEPENDENT of L.",
      "Exact oracle e0 = -2/3. Intrinsic MF bias = 50% (a product state cannot hold",
      "the VBS singlet bonds)."]
open("run.log", "w").write("\n".join(L) + "\n")
print("run.log rebuilt", len(L), "lines")
