#!/usr/bin/env python3
"""Generate the 70 cell briefs. Each brief is self-contained: campaign rules +
method card + oracle card embedded verbatim, so a worker needs no chat context."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
CAMP = ROOT / "campaigns/solvable-benchmark"
MODELS = ["tfim-chain", "ising-2d-onsager", "hubbard-1d-lieb-wu", "toric-code",
          "aklt-chain", "lmg", "kicked-ising-floquet"]
METHODS = ["ed", "mps", "peps", "qmc", "vmc", "ltrg", "mcrg", "mf", "polyopt", "qcs"]

campaign = (CAMP / "campaign.md").read_text()
rules = re.search(r"## Rules\n(.*?)\n## Bootstrap", campaign, re.S).group(1).strip()
schemas = re.search(r"## Schemas\n(.*?)\n## Completion", campaign, re.S).group(1).strip()

TEMPLATE = """# CELL BRIEF — {model} × {method}

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `{model}` — oracle: `.knowledge/solvable/{model}/oracle.py` (card: `.knowledge/solvable/{model}/ORACLE.md`, embedded below)
- method: `{method}` — spec: `skills/method-{method}/SKILL.md` (embedded below)
- **Your method assignment is FIXED.** The campaign measures what `{method}`
  itself can achieve on this model. That another method is cheaper, more
  accurate, or recommended by the card for this regime is expected and
  irrelevant — cross-method comparison is the matrix's job, not yours. You
  succeed by faithfully running `{method}` to its limit, or by evidencing
  precisely where and how it fails (R4, R5).
- working dir: this repo checkout (campaign worktree). Cluster: hpc2, pre-configured —
  submit/monitor/fetch ONLY via `scripts/harness_slurm.sh` (reads the active profile;
  remote repo `/hpc2hdd/home/hzhou361/quantum.harness`, runs under
  `/hpc2hdd/home/hzhou361/harness-runs`). Partitions: default `i64m512u`;
  smoke tests on `debug` only if `campaigns/solvable-benchmark/bootstrap.json`
  says it exists.

## Deliverables — write into `campaigns/solvable-benchmark/cells/{model}--{method}/`

`brief.md` is already there (this file). You produce: `result.json`,
`choices.json` (lean per R13: only choices among card alternatives or off a
card default, ≤8 entries), `worker-report.md` (≤10 lines), `run.log`, all
scripts. No plots — synthesis regenerates figures from `result.json`. Do NOT
`git commit` — the orchestrator audits then commits. Schemas below are
binding; every number machine-parsable; `result.json.runs[]` carries the ~5
monitor events per lean R14.

## Procedure

1. Read the embedded method card fully. If its scope clearly excludes this
   model, record `status_runtime: "UNSUITABLE"` with the exact quote +
   file:line in `unsuitable`, write the deliverables, stop. Otherwise attempt.
   Scope-gate precedent (audit ruling, 2026-07-19): UNSUITABLE requires a
   DOMAIN exclusion — the card defines the method for a domain that excludes
   this model, or the method cannot express its Hamiltonian/observable. Lines
   under "When NOT to use"-style sections that are efficiency or routing
   advice ("method X is cheaper/more accurate here", "ED is exact for small
   clusters") do NOT qualify: this campaign measures whether THIS method can
   run (R4 forbids switching methods regardless), so on such advice the
   attempt is mandatory.
2. Select software per the method card's own selection rules; read that
   `skills/using-*/SKILL.md` from the repo; record only non-obvious choices
   in `choices.json` with a card citation (file:line).
3. Implement the runnable script(s) following the card's code shape. Validate
   the smallest instance against `oracle.py` (run locally:
   `cd .knowledge/solvable && uv run python {model}/oracle.py --help`) — this
   one small run is the bug gate AND the rate measurement.
4. Frontier per amended R3: from the measured rate + card cost model + node
   memory, compute the largest size affordable ≤ 100 core·h (R2 wide-short),
   submit it directly, bisect down on failure. Use every card-legal size
   lever (symmetry blocks, fusion, width). Monitor per lean R14. Stop only on
   budget geometry or evidenced hard wall; write deliverables and stop.
   Do not spend budget below the frontier.

## Campaign rules (binding, verbatim)

{rules}

## Record schemas (binding, verbatim)

{schemas}

## Method card — skills/method-{method}/SKILL.md

{method_card}

## Oracle card — .knowledge/solvable/{model}/ORACLE.md

{oracle_card}
"""

manifest = []
for model in MODELS:
    oracle_card = (ROOT / f".knowledge/solvable/{model}/ORACLE.md").read_text()
    for method in METHODS:
        method_card = (ROOT / f"skills/method-{method}/SKILL.md").read_text()
        cell = f"{model}--{method}"
        d = CAMP / "cells" / cell
        d.mkdir(parents=True, exist_ok=True)
        (d / "brief.md").write_text(TEMPLATE.format(
            model=model, method=method, rules=rules, schemas=schemas,
            method_card=method_card, oracle_card=oracle_card))
        manifest.append(cell)

(CAMP / "cells/MANIFEST.json").write_text(json.dumps(
    {"order": manifest, "count": len(manifest)}, indent=1))
print(f"{len(manifest)} briefs written")
