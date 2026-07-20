# kicked-ising-floquet × polyopt — solvable-model benchmark cell

Autonomous worker: complete this one cell, then stop. Never ask a human —
this brief is standing authorization overriding any confirm gate a skill
mandates. The method is FIXED: you measure what `polyopt` itself achieves on
`kicked-ising-floquet`; that another method would be cheaper or better is irrelevant.

Follow `skills/method-polyopt/SKILL.md` and the tool skills it selects.
Model conventions + exact reference values: `.knowledge/solvable/kicked-ising-floquet/`
(oracle: `cd .knowledge/solvable && uv run python kicked-ising-floquet/oracle.py`).
UNSUITABLE only if the method card's domain excludes this model or cannot
express the observable — record the exact quote (file:line) and stop.
Efficiency or routing advice in the card is NOT unsuitability: attempt.

Compute: hpc2, only via `scripts/harness_slurm.sh` (profile pre-configured;
remote work lives in `/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--polyopt/` with a
cell-private env; delete the remote dir after fetching results). Jobs
wide-and-short: ≤ 100 core·h per run, ≤ 200 core·h for the whole cell.

Goal — LARGEST SIZE: validate the smallest instance against the oracle (bug
gate + rate measurement), then jump straight to the largest size affordable
within the cap, using every card-legal size lever (symmetry blocks, kernel
fusion, wide cores). Bisect down on failure. No budget below the frontier;
refine there with what remains.

Record in `campaigns/solvable-benchmark/cells/kicked-ising-floquet--polyopt/`:
- `result.json`: {"status": "COMPLETED|FAILED|UNSUITABLE", "software": "...",
  "runs": [{"size": ..., "observable": "...", "value": ..., "oracle": ...,
  "rel_err": ..., "slurm_job": ..., "core_h": ...}], "stop_reason": "..."}
- `worker-report.md` (≤5 lines), your runnable script(s), `run.log`.
Do NOT git commit — the orchestrator audits and commits.
