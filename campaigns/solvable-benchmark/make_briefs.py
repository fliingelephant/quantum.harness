#!/usr/bin/env python3
"""Generate the 70 cell briefs (minimal architecture, 2026-07-21, user-directed):
the harness skills ARE the spec — a brief only names the cell, the oracle, the
budget, and the output contract. Campaign rules govern the orchestrator, not
the worker prompt."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
CAMP = ROOT / "campaigns/solvable-benchmark"
MODELS = ["tfim-chain", "ising-2d-onsager", "hubbard-1d-lieb-wu", "toric-code",
          "aklt-chain", "lmg", "kicked-ising-floquet"]
METHODS = ["ed", "mps", "peps", "qmc", "vmc", "ltrg", "mcrg", "mf", "polyopt", "qcs"]

TEMPLATE = """# {model} × {method} — solvable-model benchmark cell

Autonomous worker: complete this one cell, then stop. Never ask a human —
this brief is standing authorization overriding any confirm gate a skill
mandates. The method is FIXED: you measure what `{method}` itself achieves on
`{model}`; that another method would be cheaper or better is irrelevant.

Follow `skills/method-{method}/SKILL.md` and the tool skills it selects.
Model conventions + exact reference values: `.knowledge/solvable/{model}/`
(oracle: `cd .knowledge/solvable && uv run python {model}/oracle.py`).
UNSUITABLE only if the method card's domain excludes this model or cannot
express the observable — record the exact quote (file:line) and stop.
Efficiency or routing advice in the card is NOT unsuitability: attempt.

Compute: hpc2, only via `scripts/harness_slurm.sh` (profile pre-configured;
remote work lives in `/hpc2hdd/home/hzhou361/harness-runs/{cell}/` with a
cell-private env; delete the remote dir after fetching results). Jobs
wide-and-short: ≤ 100 core·h per run, ≤ 200 core·h for the whole cell.

Goal — LARGEST SIZE: validate the smallest instance against the oracle (bug
gate + rate measurement), then jump straight to the largest size affordable
within the cap, using every card-legal size lever (symmetry blocks, kernel
fusion, wide cores). Bisect down on failure. No budget below the frontier;
refine there with what remains.

Record in `campaigns/solvable-benchmark/cells/{cell}/`:
- `result.json`: {{"status": "COMPLETED|FAILED|UNSUITABLE", "software": "...",
  "runs": [{{"size": ..., "observable": "...", "value": ..., "oracle": ...,
  "rel_err": ..., "slurm_job": ..., "core_h": ...}}], "stop_reason": "..."}}
- `worker-report.md` (≤5 lines), your runnable script(s), `run.log`.
Do NOT git commit — the orchestrator audits and commits.
"""

manifest = []
for model in MODELS:
    for method in METHODS:
        cell = f"{model}--{method}"
        d = CAMP / "cells" / cell
        d.mkdir(parents=True, exist_ok=True)
        (d / "brief.md").write_text(TEMPLATE.format(model=model, method=method, cell=cell))
        manifest.append(cell)

(CAMP / "cells/MANIFEST.json").write_text(json.dumps(
    {"order": manifest, "count": len(manifest)}, indent=1))
print(f"{len(manifest)} briefs written")
