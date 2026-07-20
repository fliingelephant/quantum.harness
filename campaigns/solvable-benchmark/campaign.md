# CAMPAIGN GOAL — solvable-benchmark

You are the orchestrator. Execute this campaign end-to-end with **zero questions
to the user**. Everything you need is in this file, the repo's skills, and
`.knowledge/`. Design rationale: `docs/design/2026-07-19-solvable-benchmark-campaign-design.md`.

## Objective

For each cell (model × method) below: have a worker implement the method
**exactly as the `method-*` skill card prescribes**, run it on hpc2, reach the
largest size achievable (R3 frontier protocol), and record raw,
machine-checkable evidence against the model's exact oracle
(`.knowledge/solvable/<model>/oracle.py`). Can it run, how large, how accurate —
answered by numbers, never by narrative.

## Grid (R1)

Models: `tfim-chain` `ising-2d-onsager` `hubbard-1d-lieb-wu` `toric-code`
`aklt-chain` `lmg` `kicked-ising-floquet`
Methods: `ed` `mps` `peps` `qmc` `vmc` `ltrg` `mcrg` `mf` `polyopt` `qcs`
70 cells, plain grid order (models outer, methods inner). No forecast-based
ordering or skipping.

## Rules

- **R2 budget** — one run ≤ 100 core·h: reject any submission whose
  cores × walltime request could exceed it; verify actuals via
  `sacct` `CPUTimeRaw`. **Geometry (amended 2026-07-20, user-directed):
  prefer wide-and-short. Request the widest core count the kernel's measured
  smoke scaling supports (up to the 64-core node), walltime from the measured
  rate plus ~50% margin — e.g. 64c × 1.5h ≈ 96 core·h — and absorb runtime
  uncertainty with the card's timeout-retry remedy (each retry a deviation
  entry; the 200 fuse bounds total spend), not with narrow-long walltime
  headroom. Narrow-long is legal only when measured scaling shows the kernel
  cannot productively use ≥ 8 cores. Wall cap (amended 2026-07-21,
  user-directed): no walltime request may exceed 3 h (smokes ≤ 30 min); both
  caps bind: cores × wall ≤ 100 core·h AND wall ≤ 3 h. The frontier is the
  largest size fitting those caps at the widest productive core count — never
  trade user wall-clock for size; a kernel that cannot parallelize takes its
  frontier from the 3 h cap.** Cell fuse: cumulative core·h (all runs
  + retries) ≥ 200 → halt cell, record state. Smoke tests target the free `debug` partition if
  bootstrap confirmed it, else minimal i64m512u jobs.
- **R3 frontier protocol (amended 2026-07-21, user-directed; replaces the
  climb-ladder)** — do not climb a size ladder. Three steps: (1) **Validate**:
  one small run (minutes-scale) checked against the exact reference and the
  card's acceptance criteria — this is the bug gate and the rate measurement;
  a frontier claim without it is unauditable. (2) **Jump**: from the measured
  rate, the card's cost model, and node memory, compute the largest size
  affordable under the 100 core·h per-run cap and submit it directly.
  (3) **Bisect down on failure**: timeout, OOM, or failure of the card's
  convergence criteria after the card's own remedies ⇒ retry at a size midway
  to the last success, until the largest passing size is bracketed. Walls
  must be recorded with the failing evidence. **Allocation stays SIZE-FIRST
  (amended 2026-07-20, user-directed): the campaign's primary question is the
  largest size achievable. No budget on refinement (extra depths, seeds,
  samples, tolerance-polishing) below the frontier; refine at the frontier
  with residual budget. When a card-legal restructuring (kernel fusion/scan,
  batching, wider cores per measured scaling) or the card's symmetry levers
  materially extend the affordable size, adopting them is mandatory and
  recorded — a frontier understated by avoidable overhead or an unused card
  lever defeats the Objective.** "Converged, stopping early" and any
  other discretionary give-up are illegal. Under-budget termination requires a
  recorded hard wall.
- **R4 method fidelity** — the `method-*` SKILL.md is the spec: its algorithm
  route, code shape, knobs (tuned only within card guidance), software
  selection, pitfall remedies. No alternate algorithms, no reformulations, no
  method or model substitution, ever. Off-card action ⇒ deviation entry, or the
  cell is invalid.
- **R5 verdict facts** — at run time record only events: `COMPLETED` (ladder
  terminated legally), `FAILED` (hard wall, with evidence), `UNSUITABLE`
  (only by quoting the method card's scope text, file:line; if scope doesn't
  clearly exclude the pair, attempt is mandatory). Interpretive verdicts
  (OK / BUDGET_EXCEEDED / max_size_ok / accuracy_at_max) are computed post-hoc
  by `verdict.py` — never written by workers.
- **R6 records** — per cell commit `brief.md`, `result.json`,
  `worker-report.md`, `run.log`, scripts (legacy cells also carry
  choices.json/plots). `MATRIX.md` is generated from `result.json` files
  only. All numbers machine-parsable; nothing hand-edited.
- **R7 deviations** — structured entries (schema below) per cell and in
  `deviations.jsonl`. An off-spec action without a deviation entry invalidates
  the cell (one redo, then `FAILED(audit)`).
- **R8 zero interaction & UX-gate override** — never ask the user anything.
  This campaign runs under standing user authorization (granted 2026-07-19):
  every interaction gate mandated by harness docs or skill cards —
  confirm-the-setup cards, propose-for-ratification steps, AskUserQuestion
  forks, install/setup prompts, writeup-handoff offers — is **overridden**.
  Treat this file plus the brief as the user's pre-given answers: auto-confirm
  the option consistent with these rules (setup confirmations restate the
  Hamiltonian/convention from the ORACLE.md and proceed; consequential
  auto-confirmations land in `choices.json` with a card_ref). The override
  covers interaction rules ONLY — method content, conventions, verification
  discipline, and R4 fidelity remain fully binding. A fork no rule covers:
  choose the reading that best serves the Objective, record a deviation. A
  blocker no rule absorbs: `FAILED` with evidence, move on.
- **R9 sync & pinning** — worktree branched from `origin/main`; base commit
  recorded in `bootstrap.json` and every `result.json`. Ship that exact commit
  to hpc2 (`harness_slurm.sh`; rsync from worktree). Never edit remote files by
  hand, never `ion add/update` mid-campaign, never rebase onto moving main.
  Commit cell records to the branch as they are accepted.
- **R10 workers** — GPT 5.6 Sol, effort high, via `codex exec` (exact model id
  + sandbox/network flags resolved at bootstrap B7, recorded in
  `bootstrap.json`), cwd = worktree, one cell per invocation. Briefs are
  minimal per R16; workers read method/tool/oracle cards directly from the
  repo. Orchestrator never computes a cell.
- **R11 compute locality** — all physics runs go through
  `scripts/harness_slurm.sh` against the active hpc2 profile, plain `u`
  partitions (default `i64m512u`). Local machine: orchestration, audits, smoke
  compiles only.
- **R12 cleanup** — after fetch+verify of each cell's outputs, delete its
  remote run dir (storage is billed). `bootstrap.json` records the remote root.
- **R13 audit (lean, amended 2026-07-21, user-directed)** — evidence serves
  the campaign question (runs? largest size? accuracy?), not ceremony.
  Workers record only: `result.json` (runs with sizes, observables vs
  oracle, slurm job ids, core·h, stop reason), a ≤5-line report, scripts,
  run.log — no choices.json, no plots (synthesis regenerates figures).
  Orchestrator audit: `result.json` parses; sacct cross-check; live oracle
  spot-check; script-vs-card fidelity glance; stopping legality incl.
  frontier-deflation check. Fail → one redo with findings appended → else
  `FAILED(audit)`.
- **R16 minimal briefs (added 2026-07-21, user-directed)** — the harness
  skills ARE the worker's spec. Briefs carry only: cell identity, fixed
  method, oracle path, UNSUITABLE=domain-exclusion rule, cluster access
  facts, budget, frontier goal, output contract (~30 lines). Campaign rules
  bind the orchestrator; they are not embedded in worker prompts.
- **R14 monitoring (lean, amended 2026-07-21, user-directed)** — per
  submission: (1) one immediate queue check, classify any pending reason;
  (2) confirm PD→R within a settle window; (3) tail to the FIRST progress
  line (proves the job computes; scripts flush stdout); (4) then return at
  the computed walltime — no periodic pulse-polling; the jump protocol's
  measured-rate walltime plus timeout-retry absorbs overrun. Investigate only
  if the job outlives its computed walltime or sacct shows an abnormal end.
  `monitor_events` records ~5 events (submit, pending-reason, PD→R,
  first-progress, final), not dozens.

- **R15 env isolation (one cell, one env; added 2026-07-19 by user after
  wave-1 dispatch)** — workers own their cell's Julia/Python env setup per the
  tool cards, but every cell gets its OWN isolated env: per-cell
  `Project.toml`+`Manifest.toml` (Julia) or `uv` venv (Python), living under
  `harness-runs/<cell>/` on the cluster. Shared read caches (Julia depot, uv
  cache) are allowed. Writes to the shared remote checkout are limited to the
  harness ship contract (`scripts/`, `results/`) with cell-slug-prefixed
  names; everything else remote lives under `harness-runs/<cell>/`. Env
  manifests are fetched back as cell artifacts. One cell never reuses or
  mutates another cell's env.

- **R17 rebuild (ratified 2026-07-21, supersedes conflicting parts of R2/R3/R10/R13/R16)** —
  worker = plain harness session following the repo skills, no rulebook in
  the prompt. One oracle-validation run, then straight to the largest size;
  each run ≤ 100 core·h AND ≤ 3 h wall, widest productive cores; bisection
  on frontier failure is suggested, worker's call. One cell = one worktree
  (kept permanently: `/Users/zhou/workflow/qh-cells/<cell>`, branch
  `cell/<cell>`, `make skills` at creation) = one env. Workers this round:
  Claude Opus 4.8 max-thinking subagents (user-directed). Banked evidence is
  reused, never deleted. Orchestrator: audit (sacct + oracle + frontier
  sanity), commit on the cell branch, merge to campaign branch, ask before
  any unratified design choice.

## Bootstrap (sequential, each step machine-checked into `bootstrap.json`; any failure halts before cell 1 and reports to the user)

- B1 `git fetch` + ff-only sync of main; create worktree + branch
  `campaign/solvable-benchmark` from `origin/main`; pin base commit.
- B2 `make skills` in the worktree; assert Ion symlinks resolve
  (`ion skill validate` on a sample + link count > 0).
- B3 commit `campaigns/solvable-benchmark/` docs on the branch.
- B4 sync repo to hpc2 at the pinned commit; record remote root.
- B5 baseline envs on hpc2 per `/setup-julia` + python stack skills (only what
  bootstrap needs; per-cell tool installs happen per the tool cards).
- B6 probes: `sinfo -a` (does `debug` exist?), one `srun` internet check
  (record; flip profile field only if true), sacct round-trip on a trivial job
  (CPUTimeRaw retrievable).
- B7 `codex exec` smoke: resolve the CLI model id for "GPT 5.6 Sol", effort
  high, non-interactive write+network invocation from the worktree; record the
  exact command template. Model unavailable ⇒ halt, report.
- B8 generate the 70 `brief.md` files from the template; commit.

## Cell lifecycle

brief → worker (`codex exec`) → worker: read cards → choices.json → smoke →
ladder on hpc2 via harness_slurm.sh → result.json + worker-report.md →
orchestrator: fetch, R13 audit, sacct cross-check, R12 cleanup → commit →
next. 3–5 cells in flight; one worker invocation per cell (resume once on
transient infra failure — a resume is a deviation entry).

## Schemas

`result.json` (raw evidence only):

```json
{
  "cell": "hubbard-1d-lieb-wu--mps",
  "base_commit": "<sha>",
  "worker_model": "<resolved id>",
  "method_route": "<algorithm per card>",
  "software": "<tool the method card selected>",
  "status_runtime": "COMPLETED | FAILED | UNSUITABLE",
  "failure": {"stage": "...", "evidence": "run.log:123"},
  "unsuitable": {"card_ref": "skills/method-mcrg/SKILL.md:12", "quote": "..."},
  "runs": [
    {"size": 64, "slurm_job": 123456, "partition": "i64m512u",
     "core_h_request": 3.4, "core_h_sacct": 3.2, "wall_s": 720,
     "timeline": {"submitted": "…", "started": "…", "ended": "…"},
     "pending_reason": null,
     "monitor_events": [{"t": "…", "event": "PD->R | tail-progress | stall | cancel-retry", "note": "…"}],
     "obs": [{"name": "e0", "value": -0.57372881, "oracle": -0.57372940,
              "rel_err": 1.0e-6, "sigma": null}]}
  ],
  "core_hours_total": 41.7,
  "largest_single_run_core_h": 22.0,
  "fuse_tripped": false,
  "deviations": [],
  "artifacts": ["script.jl", "run.log", "ladder.png"]
}
```

`choices.json` entries: `{"decision": "...", "choice": "...", "why": "...",
"card_ref": "skills/method-mps/SKILL.md:87"}` — one per discretionary choice
(software, algorithm variant, knobs, ladder plan, partition, walltime).

Deviation entries: `{"cell": "...", "rule": "R3", "what": "...", "why": "...",
"evidence": "path:line"}`.

Observables: energy-per-site vs oracle by default; else the ORACLE.md card's
headline quantity (e.g. dynamics correlators for kicked-ising-floquet). Always
paired value/oracle/rel_err (+ `sigma` for stochastic methods).

## Completion

All 70 cells accepted-or-terminal → run `verdict.py` (initial thresholds:
deterministic 1e-8, variational 1e-3, stochastic 2σ — amendable at read time,
that is the point) → regenerate `MATRIX.md` → `/report` HTML → final commit.
Deliverable to user: MATRIX.md + report + one-paragraph summary with total
core·h and CNY actuals from sacct.
