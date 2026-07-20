# CELL BRIEF — lmg × peps

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `lmg` — oracle: `.knowledge/solvable/lmg/oracle.py` (card: `.knowledge/solvable/lmg/ORACLE.md`, embedded below)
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

## Deliverables — write into `campaigns/solvable-benchmark/cells/lmg--peps/`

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
   `cd .knowledge/solvable && uv run python lmg/oracle.py --help`) — this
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


## Oracle card — .knowledge/solvable/lmg/ORACLE.md

# Lipkin–Meshkov–Glick model — exact-solution oracle

Technique: T6 (collective / large-N / random) · Tier: A (closed-form, exact) · Script: S

## Hamiltonian & conventions

$$ H = -\frac{J}{N}\,S_x^2 - h\,S_z, \qquad S_a = \tfrac{1}{2}\sum_{i=1}^{N}\sigma^a_i \ \ (\text{collective spin}) $$

Conventions: `S_a` are total-spin operators (`σ/2` per site, `_lib.ed.spin_ops`); `J` is the all-to-all Ising coupling (with the standard `1/N` Kac scaling), `h` the transverse field, both `≥ 0` and defaulting to `J = 1`, `h = 0.5`. This is the isotropic `γ = 0` member of the LMG family `H = −(J/N)(S_x² + γ S_y²) − h S_z`. See `.knowledge/conventions.md`.

## Solvability statement

T6 (collective / large-N): the Hamiltonian is built entirely from components of the **total** spin, so `[S², H] = 0` and `H` is block-diagonal in the total-spin sectors `j`. The ground state lives in the **maximal-spin sector `j = N/2`** (dimension `N+1`): both energy-lowering terms `−(J/N)S_x²` and `−h S_z` are minimized by the largest available spin length (ferromagnetic ordering), so the `(N+1)`-dimensional block carries the GS **exactly at any finite `N`** — an exponential `2^N → N+1` collapse. Quantizing along `x` makes `S_x` diagonal and `S_z` a ladder, so the block is **tridiagonal** and diagonalized to machine precision by `eigh_tridiagonal` for `N` up to millions. In the thermodynamic limit spin-coherent (mean-field) minimization becomes exact and gives closed-form energies in both phases, with a second-order QPT at `h = J`. **Not exact:** nothing is approximate at finite `N` (the block diagonalization is exact); the *closed-form* `e₀(h/J)` and the `N^{−1/3}` critical-gap scaling are thermodynamic-limit statements, approached as `O(1/N)` by the finite-`N` block. This is a Tier-A card: the GS sector is exactly solvable in full, and the whole `j = N/2` spectrum is available from the tridiagonal block.

## The collective-sector reduction

`S²` commutes with `H`, so eigenstates carry a good total spin `j ∈ {N/2, N/2−1, …}`. The identity-proof is numerical and exact: at `N ∈ {8, 10}` the `j = N/2` block ground energy equals the full `2^N` ED ground energy to `< 1e-12`, and the ED ground state carries `⟨S²⟩ = (N/2)(N/2+1)` — it *is* a maximal-spin state, not assumed to be one. The ferromagnetic ordering of sectors is checked directly: at `N = 8` the block minimum rises strictly as `j` drops (`j = 4 < 3 < 2` in energy) at every field, so `j = N/2` wins. The same tridiagonal formula builds any `j`, which is what makes the sector comparison a one-liner.

## Exact results

- Collective ground energy per spin (any `N`): lowest eigenvalue of the tridiagonal block `diagₖ = −(J/N)m_x²`, `offₖ = −(h/2)√(j(j+1)−m_x(m_x+1))`, `j = N/2` [@LipkinMeshkovGlick1965]
- Thermodynamic energy per spin — broken phase `h ≤ J`: `e₀ = −J/4 − h²/(4J)` (at `cos θ = h/J`) [@LipkinMeshkovGlick1965]
- Thermodynamic energy per spin — symmetric phase `h ≥ J`: `e₀ = −h/2` (fully `z`-polarized) [@LipkinMeshkovGlick1965]
- Quantum phase transition: `h = J`, second order — `e₀(h)` is `C¹` but has a second-derivative kink (`−1/(2J)` below, `0` above) [@BotetJullien1983]
- Symmetry-breaking order parameter (broken phase): `⟨S_x⟩/N = ½√(1−(h/J)²)`, vanishing at `h = J`
- Finite-size gap at criticality (`h = J`): closes as `Δ ∼ N^{−1/3}` — **observed** log-fit exponent `≈ −0.32` over `N ∈ {200,400,800,1600}` [@DusuelVidal2005]

## Oracle script

`python oracle.py --N 100 --h 0.5` → prints `e0_per_spin`, `e0_thermodynamic`, `gap`, `sx_order_thermo`, `phase`. Importable: `compute(N=100, h=0.5, J=1.0)`; helpers `collective_block(N,J,h,j)`, `block_lowest(N,J,h,k,j)`, `e0_thermo`, `gap_collective`.
Self-test anchors: (1) **identity-proof** — `j = N/2` block energy `==` full `2^N` ED at `N∈{8,10}` (`1e-12`) and `⟨S²⟩_GS = (N/2)(N/2+1)`; (2) **sector ordering** — block minimum rises with decreasing `j` at `N=8`; (3) **thermodynamic limit** — `N=4000` block matches the closed form `< 1e-4` both phases, deviation halving `2000→4000` (`O(1/N)`); (4) **QPT** — `e₀(h)` is `C¹` (`de₀/dh = −½`) with a second-derivative kink at `h=J`; (5) **critical gap** — `N^{−1/3}` log-fit within `±0.05` of `−1/3`.

## Benchmarks

| Quantity | Params | Exact value | Source |
|---|---|---|---|
| `e0_thermodynamic` | `h = J` (critical) | `−J/2` | [@LipkinMeshkovGlick1965] |
| `e0_thermodynamic` | broken, `h = 0.5, J = 1` | `−0.3125` | [@LipkinMeshkovGlick1965] |
| `e0_thermodynamic` | symmetric, `h = 1.5, J = 1` | `−0.75` | [@LipkinMeshkovGlick1965] |
| `sx_order_thermo` | broken, `h = 0.5, J = 1` | `√3/4 ≈ 0.4330` | [@LipkinMeshkovGlick1965] |
| critical gap exponent | `h = J`, `N ∈ {200..1600}` | `≈ −1/3` (observed `−0.32`) | [@DusuelVidal2005] |

## Verification recipes

- To check an ED/DMRG run at size `N`: `−(J/N)S_x² − h S_z` is permutation-symmetric, so a correct GS energy equals `oracle.py --N <N> --h <h>`'s `e0_per_spin × N` to `1e-10` (exact) — a mismatch flags a broken permutation symmetry or a stray `j < N/2` projection.
- To check a mean-field / large-`N` claim: compare `e0_per_spin` at large `N` (say `N=2000`) against `e0_thermodynamic`; they must agree to `O(1/N)` (`~1e-4` at `N=2000`, symmetric phase). Do **not** expect exact agreement at finite `N`.
- Cross-reference `curie-weiss-tfim` (the sibling T6 collective card): it is the *same* machinery in Pauli conventions with the Ising axis and field swapped — an independent check of the tridiagonal collective-block method.

## Key reference

[@LipkinMeshkovGlick1965] — Lipkin, Meshkov & Glick's paper I ("Exact solutions and perturbation theory"), the original solvable collective model and source of the exact `j = N/2` reduction and its mean-field limit; [@DusuelVidal2005] for the finite-size scaling exponents (`N^{−1/3}` critical gap). Rendered: bib stub — no PDF reachable (2026-07-14).

