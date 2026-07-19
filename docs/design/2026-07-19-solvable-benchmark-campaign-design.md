# Solvable-Benchmark Campaign — Design

Date: 2026-07-19 · Status: awaiting user sign-off · Author: harness session with hzhou361

## Goal

Map the harness's real capability envelope on ground truth. For one representative
exactly solvable model per catalog technique type (T1–T7), attempt **every**
method skill exactly as its card prescribes, on hpc2, and record — in
machine-checkable numbers — whether each (model, method) pair runs, how large it
gets, and how accurate it is against the exact oracle. Failures, unsuitabilities,
and deviations are first-class findings. Supervisor directive (verbatim intent):
每个类型挑一个代表性的严格可解模型 × 所有方法都实现一遍算一遍 · 能不能算/能解多大多准 ·
每个项目 100 核时上限 · goal 驱动 · worktree 保存全部实验记录.

## Decision record

| # | Decision | Value | Decided by |
|---|---|---|---|
| D1 | Grid | 7 models × 10 methods = 70 cells (dfpt excluded) | user |
| D2 | Picks | tfim-chain, ising-2d-onsager, hubbard-1d-lieb-wu, toric-code, aklt-chain, lmg, kicked-ising-floquet | user |
| D3 | Budget | **100 core·h per single run** (supervisor's cap, user's reading); **200 core·h total-per-cell fuse** — harness safety rule, not supervisor's | user / harness |
| D4 | Goal architecture | one campaign goal → Claude orchestrator derives per-cell briefs | user |
| D5 | Agent locus | local agent drives hpc2 via ssh/sbatch (harness-native) | user |
| D6 | Records | **local** git worktree, branch `campaign/solvable-benchmark`; hpc2 is disposable staging | user |
| D7 | Software | chosen at run time by each `method-*` skill's own selection rules; never pre-pinned | user |
| D8 | Interaction | zero questions to user during execution; forks resolved by rule or recorded as deviation/FAILED | user |
| D9 | Verdicts | run time records raw evidence + events only; OK/BUDGET_EXCEEDED etc. computed **post-hoc** by a committed `verdict.py`; thresholds decidable/amendable at read time | user |
| D10 | Workers | **GPT 5.6 Sol, effort high**, via `codex exec`; Claude orchestrates + audits, never computes cells | user |
| D11 | Sync | bootstrap ff-syncs main, branch pinned to `origin/main` base commit; no mid-run skill or branch drift | user |
| D12 | Cluster | hpc2 profile `skills/using-slurm/profiles/hpc2.toml` (active); plain `u` partitions; smokes on free `debug` if it exists | user (profile ratified) |

Pre-run "expected workable" forecasts are **not part of this design** and have no
authority anywhere (user directive). Cells run in plain grid order.

## Architecture

- **Orchestrator** (Claude, this harness, local worktree cwd): assembles briefs,
  launches workers, tracks budget via sacct, audits returned cells for method
  fidelity, commits records, generates MATRIX.md. Never runs physics itself.
- **Workers** (GPT 5.6 Sol high, `codex exec`, cwd = worktree): one cell per
  invocation. No harness Skill tool — the brief embeds the full text of the
  method card, the tool-skill card it selects, the model's ORACLE.md, and the
  protocol rules. Codex picks up repo `AGENTS.md` automatically.
- **Compute**: every run ships through `scripts/harness_slurm.sh` (profile
  hpc2) — ship pinned commit → sbatch → monitor → fetch → clean remote.
  Local machine executes nothing heavier than smoke tests.
- **Records** (single source of truth = files in the worktree, committed as
  they land):

```text
campaigns/solvable-benchmark/
  campaign.md            # the goal instruction (verbatim orchestrator input)
  bootstrap.json         # machine-checkable bootstrap evidence (B0–B8)
  deviations.jsonl       # campaign-wide structured deviations
  MATRIX.md              # GENERATED from result.json files — never hand-edited
  verdict.py             # post-hoc verdict function (thresholds live here)
  cells/<model>--<method>/
    brief.md             # exact instruction the worker received
    choices.json         # every discretionary choice + one-line why + card citation
    result.json          # raw evidence: runs, sizes, values, oracle refs, core-h
    worker-report.md     # worker's own closing narrative
    run.log, scripts, ladder.png, slurm logs
```

## Budget mechanics

- Per single run: ≤ 100 core·h, checked before submit (cores × walltime request)
  and after via `sacct CPUTimeRaw`. A run whose *request* could exceed 100 core·h
  is never submitted.
- Ladder stops when the next rung's projection exceeds 100 core·h **or** a hard
  wall (crash/OOM/card-convergence failure after card-prescribed remedies).
  Discretionary give-up is illegal.
- Cell fuse: cumulative sacct core·h across all runs+retries ≥ 200 → cell halts,
  state recorded. Fuse trips are findings.
- Ceiling: 70 × 200 = 14 000 core·h ≈ 280 CNY at the 0.02 CNY/core·h Low tier,
  billed post-hoc to the supervisor's PBMS account. Realistic spend far lower.
  Worker token cost lands on the user's OpenAI plan (out of scope here).

## Method fidelity & audit

- The `method-*` SKILL.md is the binding spec: algorithm route, code shape,
  knobs (tunable only within card guidance), software selection, pitfall
  remedies. No alternate algorithms, reformulations, or method swaps.
- `UNSUITABLE` may only be claimed by quoting the card's scope text
  (file:line). If scope doesn't clearly exclude the pair → must attempt.
- Orchestrator audit before accepting a cell: every `choices.json` entry cites a
  resolvable card line; scripts match the card's code shape; any off-card action
  has a deviation entry. Audit failure → one redo → else `FAILED(audit)`.

## Phases

- **B (bootstrap, all machine-checked into `bootstrap.json`)**: ff-sync main →
  worktree on `campaign/solvable-benchmark` from `origin/main` (base commit
  pinned) → `make skills` in worktree + link check → commit campaign docs →
  clone/sync repo on hpc2 at pinned commit → baseline env (julia/python per
  setup skills) → srun internet + `debug` partition existence checks →
  `codex exec` smoke: resolve exact CLI id for "GPT 5.6 Sol", effort high,
  write+network sandbox flags → sacct accounting round-trip on a debug job.
  Any B-check failure halts **before launch** and returns to the user — the
  zero-interaction rule starts only when cells start.
- **1 (cells)**: orchestrator loops the 70 briefs, 3–5 in flight, plain grid
  order; each accepted cell commits immediately.
- **2 (synthesis)**: `verdict.py` → MATRIX.md → HTML `/report` for the
  supervisor. Branch stays local; PR-or-not is the user's later call.

## Risks (accepted)

- Codex workers get skills as pasted text, not enforced workflow — mitigated by
  brief construction + orchestrator audit; residual drift risk accepted by user.
- "GPT 5.6 Sol" availability/id unverified until B-check; halt-and-report if absent.
- `debug` partition may not exist (docs-only) — smokes then use i64m512u
  (minutes-scale cost, recorded).
- Compute-node internet unknown — bootstrap measures it; ship strategy assumes none.
