# CELL BRIEF — kicked-ising-floquet × peps

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `kicked-ising-floquet` — oracle: `.knowledge/solvable/kicked-ising-floquet/oracle.py` (card: `.knowledge/solvable/kicked-ising-floquet/ORACLE.md`, embedded below)
- method: `peps` — spec: `skills/method-peps/SKILL.md` (embedded below)
- **Your method assignment is FIXED.** The campaign measures what `peps`
  itself can achieve on this model. That another method is cheaper, more
  accurate, or recommended by the card for this regime is expected and
  irrelevant — cross-method comparison is the matrix's job, not yours. You
  succeed by faithfully running `peps` to its limit, or by evidencing
  precisely where and how it fails (R4, R5).
- working dir: this repo checkout (campaign worktree). Cluster: hpc2, pre-configured —
  submit/monitor/fetch ONLY via `scripts/harness_slurm.sh` (reads the active profile;
  remote repo `/hpc2hdd/home/hzhou361/quantum.harness`, runs under
  `/hpc2hdd/home/hzhou361/harness-runs`). Partitions: default `i64m512u`;
  smoke tests on `debug` only if `campaigns/solvable-benchmark/bootstrap.json`
  says it exists.

## Deliverables — write into `campaigns/solvable-benchmark/cells/kicked-ising-floquet--peps/`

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
   `cd .knowledge/solvable && uv run python kicked-ising-floquet/oracle.py --help`) — this
   one small run is the bug gate AND the rate measurement.
4. Frontier per amended R3: from the measured rate + card cost model + node
   memory, compute the largest size affordable ≤ 100 core·h (R2 wide-short),
   submit it directly, bisect down on failure. Use every card-legal size
   lever (symmetry blocks, fusion, width). Monitor per lean R14. Stop only on
   budget geometry or evidenced hard wall; write deliverables and stop.
   Do not spend budget below the frontier.

## Campaign rules (binding, verbatim)

- **R2 budget** — one run ≤ 100 core·h: reject any submission whose
  cores × walltime request could exceed it; verify actuals via
  `sacct` `CPUTimeRaw`. **Geometry (amended 2026-07-20, user-directed):
  prefer wide-and-short. Request the widest core count the kernel's measured
  smoke scaling supports (up to the 64-core node), walltime from the measured
  rate plus ~50% margin — e.g. 64c × 1.5h ≈ 96 core·h — and absorb runtime
  uncertainty with the card's timeout-retry remedy (each retry a deviation
  entry; the 200 fuse bounds total spend), not with narrow-long walltime
  headroom. Narrow-long is legal only when measured scaling shows the kernel
  cannot productively use ≥ 8 cores.** Cell fuse: cumulative core·h (all runs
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
- **R6 records** — per cell commit `brief.md`, `choices.json`, `result.json`,
  `worker-report.md`, `run.log`, scripts, plots. `MATRIX.md` is generated from
  `result.json` files only. All numbers machine-parsable; nothing hand-edited.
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
  `bootstrap.json`), cwd = worktree, one cell per invocation. The brief embeds
  verbatim: this file's Rules, the cell's method-card text, the ORACLE.md, and
  the record schemas. Workers select tool skills per the method card and embed
  those cards too (read from `skills/`). Orchestrator never computes a cell.
- **R11 compute locality** — all physics runs go through
  `scripts/harness_slurm.sh` against the active hpc2 profile, plain `u`
  partitions (default `i64m512u`). Local machine: orchestration, audits, smoke
  compiles only.
- **R12 cleanup** — after fetch+verify of each cell's outputs, delete its
  remote run dir (storage is billed). `bootstrap.json` records the remote root.
- **R13 audit (lean, amended 2026-07-21, user-directed)** — evidence serves
  the campaign question (runs? largest size? accuracy?), not ceremony.
  Workers record: `result.json` (runs with sizes, observables vs oracle,
  sacct job ids and core·h, stopping reason), `choices.json` ONLY for
  decisions that pick among card alternatives or deviate from a card default
  (typically ≤8 entries — do not cite the obvious), a worker report of ≤10
  lines, no plots (synthesis regenerates figures from `result.json`).
  Orchestrator audit: `result.json` parses; sacct cross-check; live oracle
  spot-check; stopping legality incl. frontier-deflation check; 2–3 citation
  spot-checks. Fail → one redo with findings appended → else `FAILED(audit)`.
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

## Record schemas (binding, verbatim)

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

## Method card — skills/method-peps/SKILL.md

---
name: method-peps
description: Use when a PEPS, iPEPS, CTMRG, 2D tensor-network, environment dimension, or classical partition-function reproduction needs method-level route and tool selection.
---

# Method PEPS

PEPS is the tensor-network track for environment contraction, classical
partition functions, and PEPS optimization. Use it to decide which method card
and tool skill own the next step.

## Sources

- **Methodology reference** (reproduction-grade algorithm, parameters, validation, gap analysis): `references/peps-methodology.md`
- Track README: `tracks/peps/README.md`
- Tool skill: `/using-pepskit`

## Route

1. Use CTMRG/environment contraction when the figure depends on free energy, magnetization, transfer matrices, correlation length, or PEPS expectation values.
2. Distinguish fixed-tensor contraction from variational PEPS optimization before selecting parameters.
3. If the target is finite-temperature Linearized Tensor Renormalization Group, hand off to `/method-ltrg`; it owns the LTRG route, method card, and tool selection.
4. Recommend `/using-pepskit` for PEPSKit.jl / TensorKit.jl setup, CTMRG settings, and timing.
5. If the paper target is a package tutorial or official code, offer official code / web search before reimplementing formulas.

## Tool Handoff

Invoke `/using-pepskit` for PEPS or CTMRG routes. For LTRG, hand off to `/method-ltrg`.

## Details

Projected Entangled Pair States and associated contraction methods (CTMRG, simple/full update, variational optimization) for two-dimensional quantum and classical lattice problems, with CTMRG as the default environment-contraction route.

### Scope

Use this card for:

- Infinite 2D classical partition functions represented as local tensors.
- PEPS environment contractions through CTMRG.
- Visual finite-chi convergence studies of free energy, magnetization, energy,
  or correlation length.
- Simple classical onboarding figures, especially the 2D square-lattice Ising
  model.

Do not use this card as the full recipe for:

- Optimizing an iPEPS ground state.
- Finite PEPS contraction.
- Time evolution.
- Claiming reproduction of an original CTMRG paper before its primary source
  has been ingested under `.knowledge/literature/peps-based-algorithm/`.

### Onboarding Reproduction Target

Default visual target: the 2D classical Ising CTMRG example. Sweep temperature,
contract the infinite partition function, and plot magnetization or free energy
against the exact Onsager/Yang result. This is the cleanest CTMRG onboarding
route because it is classical, visual, fast, and has an analytic reference.

For a paper reproduction claim, first ingest the selected CTMRG paper with
`download-ref` into `.knowledge/literature/peps-based-algorithm/`, then let
`/reproduce-paper` derive the exact figure protocol from that primary source.

### Notation

- Local tensor: rank-4 tensor for a square-lattice classical model, or PEPS
  tensor / double-layer tensor for a quantum state.
- `D`: PEPS virtual bond dimension when contracting a PEPS.
- `chi_env`: CTMRG environment bond dimension.
- Corner tensors `C` and edge tensors `T`: environment tensors approximating the
  infinite network boundary.
- CTMRG residual: convergence metric returned by the boundary iteration.
- Transfer-matrix correlation length: diagnostic extracted from the converged
  environment.
- Free energy per site: for a classical partition function, obtained from the
  dominant network value and the chosen normalization convention.

### Pitfalls

- **Finite-chi rounding**: CTMRG smooths sharp critical behavior at finite
  `chi_env`. Show chi convergence before interpreting critical data.
- **Convergence slowdown**: near criticality, residuals and correlation lengths
  converge slowly. Increase both `chi_env` and `maxiter`.
- **Normalization mismatch**: free energy is sensitive to tensor normalization.
  Keep the partition-function construction and free-energy formula in the same
  script.
- **Symmetry breaking**: magnetization below the critical temperature can depend
  on initialization or explicit bias. Record the symmetry-breaking convention.
- **PEPS versus partition-function environments**: PEPS double-layer
  environments and classical partition-function environments have different edge
  tensor structure. Do not copy observable formulas across them blindly.

### Verification

- **Residual convergence**: record CTMRG residual and iteration count for every
  grid point.
- **Chi convergence**: repeat the curve for at least two `chi_env` values; near
  criticality, use more.
- **Analytic limits**: check high-temperature and low-temperature Ising limits
  before plotting a full curve.
- **Exact curve**: compare the 2D Ising free energy, magnetization, and/or
  energy against the analytic Onsager/Yang formulas used in the script.
- **Tiny-network cross-check**: for a small finite patch, compare the local
  tensor construction against direct enumeration before trusting the infinite
  contraction.

### Citations

- Nishino and Okunishi, *J. Phys. Soc. Jpn.* **65**, 891 (1996) — original
  CTMRG development. Ingest the primary source before using it for a reproduction
  claim.


## Oracle card — .knowledge/solvable/kicked-ising-floquet/ORACLE.md

# Self-dual kicked Ising Floquet model — exact-solution oracle

Technique: T7 (dualities & solvable dynamics) · Tier: A (exact spectral form factor) · Script: S

## Hamiltonian & conventions

$$ U_F = e^{-iH_K}\,e^{-iH_I}, \qquad H_I = J\sum_{j}\sigma^z_j\sigma^z_{j+1} + \sum_j h_j\,\sigma^z_j, \qquad H_K = b\sum_j \sigma^x_j, \qquad \text{PBC} $$

Conventions: Pauli operators, `L` qubits, periodic boundary. `J` is the Ising coupling, `b` the transverse kick, `h_j` a site-dependent **longitudinal** field (quenched disorder). The **self-dual point** is `|J| = |b| = π/4`. This is the *kicked* gauge in which Bertini–Kos–Prosen proved an exact spectral form factor [@BertiniKosProsen2018]; it is a space-time-similarity relative of the brickwork dual-unitary gate on the `dual-unitary-circuits` card — the same physics in a different gauge, but the two Floquet operators are **not identical and not isospectral** (the brickwork `e^{iJZZ}e^{ib(X+X)}e^{iJZZ}` gate is the symmetric-split form). See `.knowledge/conventions.md`. Physics relatives: `dual-unitary-circuits` (the space-time-duality structure) and `random-matrix-stats` (the COE ensemble the SFF reproduces).

## Solvability statement

T7: at the self-dual point the model is exactly solvable *for spectral statistics*. The exact statement is the **disorder-averaged spectral form factor** [@BertiniKosProsen2018]. Define, for integer Floquet time `t > 0`,

$$ K(t) = \big\langle\, \big|\,\mathrm{tr}\,U_F^{\,t}[h]\,\big|^2 \,\big\rangle_h , $$

the average over i.i.d. longitudinal fields `h_j`. In the **thermodynamic limit** the averaged SFF equals the circular-orthogonal-ensemble RMT result. BKP prove the **odd-`t`** case rigorously and conjecture even `t`:

$$ \lim_{L\to\infty} \overline{K(t)} = \begin{cases} 2t-1, & t \le 5 \\ 2t, & t \ge 7 \end{cases}\ (t\ \text{odd}), \qquad \lim_{L\to\infty}\overline{K(t)} = 2t+1\ (t>11,\ t\ \text{even}), $$

with the RMT comparison curve `K_{COE}(t) = 2t − t\ln(1 + 2t/N)`, `N = 2^L`. The **leading ramp is `2t`** (COE); the `∓1` are exact short-time `O(1)` corrections. Averaging over the `h_j` is the essential step — it opens a gap in a transfer matrix and selects the `2t` "universal" eigenvalues; the TL result is independent of the disorder distribution and variance. **Not exact / caveat:** at finite `L` (scripted here) `K(t)` carries finite-size and finite-sample corrections, so the card **band-asserts** the odd-`t` values `2t−1` rather than claiming equality; the sharp `t=1` value is the cleanest discriminator against the non-self-dual control. The plateau `K(t)=N` (`t \gtrsim N`) and level repulsion at `t \sim 2^L` are TL-inaccessible and out of scope.

## Exact results

- **U_F two ways.** The monolithic operator exponential `e^{-iH_K}e^{-iH_I}` and a brickwork-ordered product of local factors (the 2-site gate `e^{-iJσ^zσ^z}` imported from `dual-unitary-circuits`, over even then odd bonds, dressed with field phases `e^{-ih_jσ^z}` and kicks `e^{-ibσ^x}`) coincide to `10^{-12}` at `L=8`, PBC.
- **Self-dual SFF** [@BertiniKosProsen2018]: `\overline{K(t)} → 2t−1` (`t` odd, `t≤5`) in the TL. Reproduced at finite `L=8,10` within a disorder-average band (below).
- **Negative control:** away from self-duality (`b=π/5`, `J=π/4`) the averaged SFF leaves the band — most sharply at `t=1`, where the self-dual value `≈1` while the control is `≳7` (`L=8`), `≳14` (`L=10`).

## Oracle script

`python oracle.py --L 8 --nreal 48 --tmax 5 --seed 7` → prints `twoway_UF_residual` and `sff_selfdual_t{1..tmax}`, `sff_control_t{1..tmax}`. Importable: `compute(L=8, nreal=48, tmax=5, seed=7)`; helpers `uf_expm(L,J,b,h)`, `uf_brickwork(L,J,b,h)` (cross-loads `dual-unitary-circuits`), `spectral_form_factor(L,b,nreal,tmax,seed)`.
Self-test anchors: (1) `uf_expm` and `uf_brickwork` agree to `10^{-12}` (and are unitary) at `L=8` with disorder on. (2) at self-duality (`L=8`, 24 realizations, seed 7) `K(1) < 1.8` and `K(3) ∈ (3,7)` — the BKP odd-`t` band around `2t−1 = 1, 5` — while the `b=π/5` control has `K(1) > 3` and `K(1) > 3\,K_{\text{self-dual}}(1)`; the reported disorder band is non-zero.

## Benchmarks

| Quantity | Params | Exact value | Source |
|---|---|---|---|
| BKP odd-`t` SFF (thermodynamic limit) | `t` odd, `t≤5` | `\overline{K(t)} = 2t-1` | [@BertiniKosProsen2018] |
| BKP odd-`t` SFF (thermodynamic limit) | `t` odd, `t≥7` | `\overline{K(t)} = 2t` | [@BertiniKosProsen2018] |
| RMT comparison curve | COE, `N=2^L` | `K_{COE}=2t-t\ln(1+2t/N)` | [@BertiniKosProsen2018] |
| self-dual `K(1),K(3),K(5)` (measured) | `L=8`, 400 real, seed 7 | `1.01, 5.30, 8.06` (vs `1,5,9`) | this card (measured) |
| self-dual `K(1),K(3),K(5)` (measured) | `L=10`, 80 real, seed 7 | `0.94, 4.52, 8.50` (vs `1,5,9`) | this card (measured) |
| control `K(1)` (`b=π/5`) | `L=8 / L=10`, seed 7 | `8.7 / 13.9` (off band) | this card (measured) |

Measured values are finite-`L`, finite-sample estimates of `\overline{K(t)}` (disorder average over i.i.d. `h_j ∼ U(-π,π)`); the odd-`t` entries track the BKP `2t−1` prediction, the even-`t` and control values do not. `U_F` two-way residual: `< 10^{-12}` (`L=8`).

## Verification recipes

- To check a Floquet-SFF code at the self-dual point: build `U_F = e^{-ibΣσ^x}e^{-i(J Σσ^zσ^z + Σ h_jσ^z)}` with `J=b=π/4`, average `|tr U_F^t|^2` over `≳100` i.i.d. `h_j`, and confirm the odd-`t` values sit near `2t−1` (`t≤5`) within a `~1` band at `L=8,10`; a run reproducing the `b=π/5` control (much larger, non-monotonic `K(t)`) signals the self-dual condition is not met.
- To check a Floquet-operator assembly: compare `uf_expm` against the imported-gate brickwork `uf_brickwork`, tolerance `10^{-12}` (this catches bond-wiring and PBC bugs).

## Key reference

[@BertiniKosProsen2018] — B. Bertini, P. Kos & T. Prosen, "Exact Spectral Form Factor in a Minimal Model of Many-Body Quantum Chaos", Phys. Rev. Lett. **121**, 264101 (2018): the self-dual kicked-Ising model, the Floquet SFF definition `K(t)=⟨|tr U_F^t|^2⟩_h` (Eq. 6), the transfer-matrix method, and the exact odd-`t` result `\overline{K(t)}=2t−1` (`t≤5`), `2t` (`t≥7`) with the even-`t` conjecture (Eq. 24, 26). The space-time-duality structure is developed in [@BertiniKosProsen2019]. Rendered: ./10-1103-physrevlett-121-264101.md.

