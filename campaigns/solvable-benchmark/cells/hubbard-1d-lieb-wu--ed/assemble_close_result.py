#!/usr/bin/env python3
"""Assemble the close-pass result.json for hubbard-1d-lieb-wu--ed.

Merges: attempt2 salvaged runs (condensed monitor events + archive pointer),
attempt3 validation + cancelled scale job, close-pass jobs (cancelled resubmit,
scale probe, L16 rung, L20 production). Cross-checks every core_h against a
fresh sacct pull (sacct-close.psv, pipe-separated, produced by close_sacct.sh).
"""
import csv
import json
import pathlib
import sys

cell_dir = pathlib.Path(__file__).resolve().parent
ORACLE_E0 = -0.5737293678984545

# --- fresh sacct (authoritative) -------------------------------------------
sacct = {}
for line in (cell_dir / "sacct-close.psv").read_text().strip().splitlines():
    f = line.split("|")
    jid = int(f[0].split("_")[0].lstrip("[").split("[")[0])
    sacct[jid] = {
        "state": f[1], "exit": f[2], "cpus": int(f[3] or 0),
        "elapsed_s": int(f[4] or 0), "cputime_raw_s": int(f[5] or 0),
        "submit": f[6], "start": f[7], "end": f[8], "partition": f[9],
    }

def core_h(jid):
    return sacct[jid]["cputime_raw_s"] / 3600.0

def timeline(jid):
    s = sacct[jid]
    return {"submitted": s["submit"], "started": s["start"], "ended": s["end"]}

def condense(events, keep=("submitted", "PD->R", "left-queue")):
    out = [e for e in events if e["event"] in keep]
    tails = [e for e in events if e["event"] == "tail-progress"]
    if tails:
        out.append(tails[0])
        if len(tails) > 1:
            out.append(tails[-1])
    return sorted(out, key=lambda e: e["t"])

# --- salvaged attempt2 runs -------------------------------------------------
a2 = json.loads((cell_dir / "attempt2" / "result.json").read_text())
runs = []
for i, run in enumerate(a2["runs"]):
    jid = run["slurm_job"]
    entry = dict(run)
    entry["route_tag"] = "u1"
    entry["monitor_events"] = condense(run["monitor_events"]) + [{
        "t": run["timeline"]["ended"], "event": "salvaged",
        "note": f"pre-reset attempt-2 run; full monitor trace archived at attempt2/result.json runs[{i}] and attempt2/monitor-events.jsonl",
    }]
    entry["core_h_sacct"] = core_h(jid)
    assert abs(entry["core_h_sacct"] - run["core_h_sacct"]) < 1e-9, (jid, entry["core_h_sacct"], run["core_h_sacct"])
    runs.append(entry)

# --- attempt3 validation (job 10015168) ------------------------------------
val_rows = list(csv.DictReader((cell_dir / "salvage-validation.tsv").open(), delimiter="\t"))
obs = []
for row in val_rows:
    L = int(row["L"])
    obs.append({
        "name": f"e0_per_site_L{L}_symmetry_vs_accepted_u1",
        "value": float(row["e0_per_site"]), "oracle": float(row["accepted"]),
        "rel_err": abs(float(row["e0_per_site"]) - float(row["accepted"])) / abs(float(row["accepted"])),
        "sigma": None,
    })
runs.append({
    "size": 14, "slurm_job": 10015168, "partition": sacct[10015168]["partition"],
    "route_tag": "sym-validate",
    "core_h_request": 8.0, "core_h_sacct": core_h(10015168),
    "wall_s": sacct[10015168]["elapsed_s"], "exit_code": sacct[10015168]["exit"],
    "state": "COMPLETED", "timeline": timeline(10015168), "pending_reason": "QOSMaxCpuPerUserLimit (throttle, ~2 min)",
    "monitor_events": [
        {"t": "2026-07-20T08:22:55Z", "event": "salvaged",
         "note": "pre-reset attempt-3 validation; monitor trace at run.log lines 1-18: submitted, QOS throttle x3, PD->R 08:24:35, dimension L=14 tails, manifest_ready 08:28:27, one false stall event after completion (same parser artifact as attempt-2 deviation monitor-events.jsonl:44)"},
    ],
    "obs": obs,
    "note": "symmetry-resolved code validation: all momentum sectors at L=6,10,12,14 reconstruct C(L,L/2)^2; ground momentum k=0 (L=6,10,14) / k=pi (L=12); parity +1; energies match accepted U(1) values to <=4e-13 abs",
})

# --- cancelled jobs (0 core-h, recorded) ------------------------------------
for jid, note in [
    (10015182, "attempt-3 L=18 scale probe on i64m512u: never started (PENDING reason=Priority ~1.7 h, monitor trace run.log lines 19-128); cancelled at campaign reset"),
    (10023456, "close-pass scale probe resubmission on i64m512u: PENDING reason=Priority ~2 h; node census showed zero i64m512u nodes with >=64 free CPUs; scancel and resubmitted to a128m512u as 10024039 (queue navigation)"),
]:
    runs.append({
        "size": 18, "slurm_job": jid, "partition": sacct[jid]["partition"],
        "route_tag": "scale-cancelled",
        "core_h_request": 16.0, "core_h_sacct": core_h(jid),
        "wall_s": sacct[jid]["elapsed_s"], "exit_code": sacct[jid]["exit"],
        "state": sacct[jid]["state"], "timeline": timeline(jid),
        "pending_reason": "Priority", "monitor_events": [
            {"t": sacct[jid]["end"], "event": "cancel", "note": note}],
        "obs": [],
    })

# --- close-pass scale probe 10024039 ---------------------------------------
scaling = []
for path in sorted(cell_dir.parents[3].glob("results/hubbard-1d-lieb-wu--ed-scale18/cells/scale/scale-*.tsv")):
    scaling.append(next(csv.DictReader(path.open(), delimiter="\t")))
scaling.sort(key=lambda r: int(r["julia_threads"]))
mon39 = [json.loads(l) for l in pathlib.Path(sys.argv[1]).read_text().splitlines() if l.startswith("{")]
runs.append({
    "size": 18, "slurm_job": 10024039, "partition": sacct[10024039]["partition"],
    "route_tag": "scale",
    "core_h_request": 16.0, "core_h_sacct": core_h(10024039),
    "wall_s": sacct[10024039]["elapsed_s"], "exit_code": sacct[10024039]["exit"],
    "state": "COMPLETED", "timeline": timeline(10024039), "pending_reason": None,
    "monitor_events": condense(mon39),
    "obs": [],
    "scaling": [{"threads": int(r["julia_threads"]), "matvec_s": float(r["matvec_s"]),
                 "block_dim": int(r["block_dim"])} for r in scaling],
    "note": "thread-scaling probe on the L=18 k=0 momentum-only block (D=131,328,068): matvec 10.311/6.007/3.663/2.659 s at 8/16/32/64 threads",
})

# --- L16 symmetry rung 10024040 --------------------------------------------
l16 = next(csv.DictReader(cell_dir.parents[3]
           .joinpath("results/hubbard-1d-lieb-wu--ed-L16sym/cells/L16/observables.tsv").open(), delimiter="\t"))
mon40 = [json.loads(l) for l in pathlib.Path(sys.argv[2]).read_text().splitlines() if l.startswith("{")]
v16 = float(l16["e0_per_site"]); acc16 = -0.5759019357483320
runs.append({
    "size": 16, "slurm_job": 10024040, "partition": sacct[10024040]["partition"],
    "route_tag": "sym",
    "core_h_request": 8.0, "core_h_sacct": core_h(10024040),
    "wall_s": sacct[10024040]["elapsed_s"], "exit_code": sacct[10024040]["exit"],
    "state": "COMPLETED", "timeline": timeline(10024040), "pending_reason": None,
    "monitor_events": condense(mon40),
    "obs": [
        {"name": "e0_per_site", "value": v16, "oracle": ORACLE_E0,
         "rel_err": abs(v16 - ORACLE_E0) / abs(ORACLE_E0), "sigma": None},
        {"name": "e0_per_site_L16_accepted_u1_crosscheck", "value": v16, "oracle": acc16,
         "rel_err": abs(v16 - acc16) / abs(acc16), "sigma": None},
    ],
    "sector": {"momentum": 8, "parity": 1, "block_dim": int(l16["block_dim"]),
               "residual": float(l16["residual"]), "hermiticity_error": float(l16["hermiticity_error"])},
})

# --- L20 production 10024059 (fields passed via json file arg 3) ------------
l20meta = json.loads(pathlib.Path(sys.argv[3]).read_text())
runs.append(l20meta)

total = sum(r["core_h_sacct"] for r in runs)
result = {
    "cell": "hubbard-1d-lieb-wu--ed",
    "base_commit": a2["base_commit"],
    "worktree_commit_close_pass": "a471eeed10507b207bd85aa049f1a7ea2e067817",
    "worker_model": "gpt-5.6-sol (attempts 1-3); claude-fable-5 (close pass)",
    "method_route": "matrix-free Lanczos ground-state eigenpair in fixed (N_up,N_down); translation momentum + reflection parity resolved for the frontier rung",
    "software": "XDiag.jl v0.5.0",
    "status_runtime": "COMPLETED",
    "failure": None,
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": total,
    "largest_single_run_core_h": max(r["core_h_sacct"] for r in runs),
    "fuse_tripped": total >= 200,
    "l22_projection_core_h": 910.0,
    "l22_projection": {
        "sector": "k=0 parity=+1 (L=22 == 2 mod 4)", "block_dim": 11309934110,
        "arithmetic": "measured L=20 anchor (job 10024059): 20.127 s/matvec at 64c on D=8.534e8, 192 effective matvecs; D22/D20 = 13.25 -> matvec 266.7 s; >=192 eff matvecs -> >=51,200 s = 14.2 h wall at 64c = ~910 core-h, over both the 100 core-h and 3 h caps; momentum-only 3-vector 543 GB > 500G node; L=24 parity 3-vector 3.66 TB > any node",
    },
    "deviations": a2["deviations"] + [{
        "cell": "hubbard-1d-lieb-wu--ed",
        "rule": "R14/R7",
        "what": "Monitoring of pending scale-probe job 10023456 lapsed for ~2 h when the worker session was cut by an API session limit; the job never started (sacct CPUTimeRAW=0) and was cancelled on resume after a node census showed its 64-core request could not be satisfied on i64m512u.",
        "why": "Infrastructure interruption of the worker itself, not a fire-and-forget choice; queue history is fully reconstructable from sacct and the submission record, and no compute ran unmonitored.",
        "evidence": "campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--ed/run.log:159",
    }, {
        "cell": "hubbard-1d-lieb-wu--ed",
        "rule": "R14/R7",
        "what": "The L=20 production monitor process was killed at 13:33:06Z, 11 minutes before job 10024059 ended (13:44:21Z), leaving the final stretch without live pulses; completion was confirmed post-hoc from the flushed slurm log (lanczos_done, residual, target_complete, manifest_ready) and sacct.",
        "why": "Background-task interruption on the worker host, not a fire-and-forget choice; monitor pulses cover 56 of 66.7 run minutes and the in-log 30 s heartbeats plus milestone lines cover the gap.",
        "evidence": "campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--ed/monitor-events.jsonl (last 10024059 event t=2026-07-21T13:33:06Z) + results/hubbard-1d-lieb-wu--ed-L20/slurm-10024059_1.out",
    }],
    "artifacts": [
        "brief.md", "reset-directive.md", "choices.json", "result.json",
        "worker-report.md", "run.log", "monitor-events.jsonl", "accounting.tsv",
        "sacct-close.psv", "salvage-validation.tsv", "l16-observables.tsv",
        "l20-observables.tsv", "scale-8.tsv", "scale-16.tsv", "scale-32.tsv",
        "scale-64.tsv", "close_sacct.sh", "hubbard_ed_symmetry.jl",
        "hubbard-1d-lieb-wu--ed_run.sh", "submit_rung.sh", "monitor_job.py",
        "assemble_close_result.py", "plot_ladder.py", "ladder.png",
        "collect_accounting.sh", "cleanup_remote.sh", "cleanup-evidence.json",
        "Project.toml", "salvage/", "attempt2/",
        "submission-10015168.json", "submission-10015182.json",
        "submission-10023456.json", "submission-10024039.json",
        "submission-10024040.json", "submission-10024059.json",
    ],
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
print(f"result.json written: {len(runs)} runs, core_hours_total={total:.6f}, "
      f"largest={result['largest_single_run_core_h']:.4f}, fuse_tripped={result['fuse_tripped']}")
