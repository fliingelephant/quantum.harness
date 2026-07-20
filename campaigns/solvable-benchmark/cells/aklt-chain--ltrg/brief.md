# CELL BRIEF — aklt-chain × ltrg

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `aklt-chain` — oracle: `.knowledge/solvable/aklt-chain/oracle.py` (card: `.knowledge/solvable/aklt-chain/ORACLE.md`, embedded below)
- method: `ltrg` — spec: `skills/method-ltrg/SKILL.md` (embedded below)
- **Your method assignment is FIXED.** The campaign measures what `ltrg`
  itself can achieve on this model. That another method is cheaper, more
  accurate, or recommended by the card for this regime is expected and
  irrelevant — cross-method comparison is the matrix's job, not yours. You
  succeed by faithfully running `ltrg` to its limit, or by evidencing
  precisely where and how it fails (R4, R5).
- working dir: this repo checkout (campaign worktree). Cluster: hpc2, pre-configured —
  submit/monitor/fetch ONLY via `scripts/harness_slurm.sh` (reads the active profile;
  remote repo `/hpc2hdd/home/hzhou361/quantum.harness`, runs under
  `/hpc2hdd/home/hzhou361/harness-runs`). Partitions: default `i64m512u`;
  smoke tests on `debug` only if `campaigns/solvable-benchmark/bootstrap.json`
  says it exists.

## Deliverables — write into `campaigns/solvable-benchmark/cells/aklt-chain--ltrg/`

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
   `cd .knowledge/solvable && uv run python aklt-chain/oracle.py --help`) — this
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

## Method card — skills/method-ltrg/SKILL.md

---
name: method-ltrg
description: Use when a finite-temperature Linearized Tensor Renormalization Group (LTRG) reproduction needs method-level route and tool selection — Trotterized classical tensor network from a quantum lattice model, layer-by-layer boundary contraction with SVD truncation, thermodynamic observables (free energy, internal energy, specific heat, susceptibility).
---

# Method LTRG

LTRG is the finite-temperature tensor-network method class: map a `d`-dimensional quantum lattice model to a `(d+1)`-dimensional classical tensor network by Trotter-Suzuki decomposition, then contract layer by layer while truncating the growing boundary with SVD to bond dimension `Dc`. This card owns method selection (step 1), software routing (step 2), and method-level setup (step 3, method side). Method internals — including the algorithm — are in `## Details`; software parameter *values* and the ITensors primitives live in `/using-itensors`; paper- and model-specific facts live in `/reproduce-paper` and `.knowledge/models/`.

## Sources

- **Methodology reference** (reproduction-grade algorithm, parameters, validation, gap analysis): `references/ltrg-methodology.md`
- Tool skill: `/using-itensors`
- Primary literature: Li, Ran, Gong, Zhao, Xi, Ye, Su, *Linearized tensor renormalization group algorithm…* PRL (2011) `.knowledge/literature/ltrg/1011.0155_linearized-tensor-renormalization-group-algorithm-for-the-ca.md`.

## Select method — step 1

### Suited for

- Finite-temperature thermodynamics of low-dimensional quantum lattice models — 1D / quasi-1D chains and 2D lattices (e.g. honeycomb). Observables: free energy per site, internal energy, specific heat, susceptibility.
- Maps `d`-dim quantum → `(d+1)`-dim classical tensor network via Trotter-Suzuki, then decimates iTEBD-style; **sign-problem-free even in 2D**, a promising alternative to QMC for frustrated/fermionic 2D thermodynamics.
- Sizes reached: XY chain to length 2¹⁰⁰ (thermodynamic limit); temperature down to T/J ≈ 0.008 (β = 120); retained dimension Dc ≤ 150; 2D honeycomb Heisenberg benchmarked against QMC.

### Route elsewhere when

- The target is a **ground-state** property → `/method-mps` (DMRG) or `/method-peps`; LTRG is a finite-temperature method.
- An exact/analytic solution exists — use it only as a benchmark *after* the LTRG calculation, never as a substitute.

### Options & trade-offs

| Method | Good at | Weak at | Typical reach |
|---|---|---|---|
| LTRG (this card) | finite-T low-D, 2D sign-free, scalable transfer-network contraction | low-T needs large Dc; Trotter + truncation error to control | T/J ~ 0.008, Dc ≤ 150 |
| TMRG (transfer-matrix DMRG) | finite-T 1D, accurate | scales worse to 2D | 1D |
| coarse-graining TRG | 2D classical networks | discards O(Dcⁿ)/step → costlier | 2D |
| purification / METTS | finite-T via MPS, good low-T in 1D | 2D entanglement cost | 1D / quasi-1D |
| QMC (`/method-qmc`) | finite-T, large sizes | sign problem (frustrated/fermionic) | sign-free only |
| XTRG (later Wei Li work) | reaches lower T (logarithmic-in-β cooling) | more involved bookkeeping | very low T |

## Select software — step 2

### Open-source tools

- No official LTRG package ships with the paper — it is an algorithm-only PRL.
- The harness route is **ITensors.jl** (Julia): typed indices, SVD with truncation to `Dc`, and gate/transfer-tensor contraction, so the algorithm is expressed directly. The same algorithm is expressible in TeNPy or quimb.
- No reusable LTRG library function exists in-repo; the algorithm is in `## Details` below, and `/using-itensors` carries the ITensors **primitives** (typed indices, `svd` to `Dc`, gate exponentiation, incremental writes) to express it.

### Features to confirm

- Typed indices with explicit tags, `svd` with `maxdim`/`cutoff`, gate exponentiation `exp(-τ·h)`, incremental writes of convergence data — owned by `/using-itensors`.

### Options & trade-offs

| Tool | Ecosystem / examples | Efficiency | When |
|---|---|---|---|
| ITensors.jl (this route) | Julia; ITensors primitives in `/using-itensors`, algorithm in `## Details` | native SVD/contraction; core op is the O(D⁶·Dc³) SVD step | default |
| TeNPy / quimb | Python TN ecosystems | comparable; needs a hand-built LTRG loop | if Python-bound |

### Handoff

Invoke **`/using-itensors`** once the LTRG route is fixed — it owns ITensors.jl setup, index mechanics, SVD/truncation keywords, the ITensors primitives that express the algorithm, and runtime troubleshooting. This card owns the Trotter split, contraction order, normalization bookkeeping, and the convergence plan; the model/paper skills own the Hamiltonian and figure facts.

## Method setup — step 3 (method side)

Conceptual knobs and the tricks behind them — for each, the **intuition for choosing it** and how it moves the result; the trick is the guidance where there is no fixed default. Concrete ITensors values/code live in `/using-itensors`.

| Knob | Controls | Trick / how it affects results |
|---|---|---|
| `τ` | Trotter step | decomposition error ∝ τ² (symmetric split); paper uses 0.1/0.05/0.02/0.01; smaller τ → more layers |
| `K` | number of imaginary-time steps | fixes `β = Kτ`; more steps reach lower T but accumulate more truncations |
| `Dc` | retained SVD dimension | dominant accuracy/cost lever (like `M` in TMRG); paper uses 50/100/150 |
| `D` (q) | local Hilbert dimension | sets transfer-tensor size; do not confuse with `Dc` |
| contraction direction / gate order | layer-absorption scheme | two equivalent schemes (Trotter-first or spatial-first); alternate the two projections per full Trotter step |
| normalization convention | scale bookkeeping | divide each step by the largest singular value (and each trace matrix by its largest element); collect the log factors to rebuild Z and the free energy |

**Cost**: the local evolution (contract + SVD of the transfer tensor) scales as **O(D⁶·Dc³)** per step — the dominant cost; the spatial trace contracts `2^p` matrices in `p` pairwise steps (logarithmic in chain length); memory is dominated by the `Dc`-bond boundary tensors plus the transient enlarged tensor. Estimate from intended `τ`, target `β`, `q`, geometry, and the `Dc` sweep before a full run.

## Frontier — gaps, variants, future directions

Baseline LTRG (the algorithm in `## Details`) has known weak points; most are closed by a published successor from the same Wei Li / Gang Su lineage. Use this map to decide *what to read or try* before reinventing the contraction loop. The 2011 PRL is the floor, not the state of the art.

| Gap in baseline LTRG | Latest variant that closes it | What it buys | Reference (pull with `/download-ref`) |
|---|---|---|---|
| Trotter error dominates high-T; needs `τ→0` extrapolation | **SETTN** — series-expansion TTN: Taylor-expand `e^{−βH}`, express `H` and `Hⁿ` as MPOs | Trotter-error-free ("continuous-time") | PRB 95, 161104(R) (2017), arXiv:1609.01263 |
| Linear cooling: `K = β/τ` truncations accumulate → low-T cost/error | **XTRG** — exponential cooling `ρ(2β) ← ρ(β)·ρ(β)` | reaches β in ~log₂(β/τ₀) steps; far fewer truncations → lower T *and* better accuracy; runs on 2D cylinders | PRX 8, 031082 (2018), arXiv:1801.00142 |
| Single-layer asymmetry; density matrix not manifestly positive | **bilayer LTRG (LTRG++)** — evolve bra+ket layers together | higher accuracy; infinite-size LTRG++ ≡ TMRG in TN language | PRB 95, 144428 (2017), arXiv:1612.01896 |
| Finite-T fermions / 2D Hubbard out of reach | **tanTRG** — tangent-space optimization of the thermal MPO, O(D³) | low-T 2D Hubbard on width-8 cylinder / 10×10; matches DQMC at half filling | PRL 130, 226502 (2023), arXiv:2212.11973 |
| 2D limited to small width / honeycomb | XTRG on wider cylinders; finite-T PEPS / thermal CTMRG (`/method-peps`) | larger-area 2D thermodynamics | open direction |
| No symmetry exploitation → bigger bonds than necessary | U(1)/SU(2) quantum-number indices | block-sparse tensors, lower cost at fixed accuracy | `/using-itensors` QN indices |

### Want to improve on the baseline? Identify the need, then act

State the requirement; take the paired action — read the reference (`/download-ref <arXiv>`) and/or try the primitive change via `/using-itensors`. Do not bolt a variant on blindly: each one changes the step 1–3 cost model and the primitives handed to the tool skill.

| Your need | Recommendation |
|---|---|
| "Lower T without exploding Dc" | Switch linear → exponential cooling (XTRG): square the MPDO each step instead of absorbing one Trotter layer. Read arXiv:1801.00142; the new ITensors op is an MPO·MPO product + re-truncation. |
| "Kill the Trotter error / clean high-T" | Replace the gate product with a series expansion of `e^{−βH}` (SETTN). Read arXiv:1609.01263; needs `H` and `Hⁿ` as MPOs. |
| "Density matrix loses accuracy / positivity" | Go bilayer (LTRG++) — evolve bra and ket together. Read arXiv:1612.01896. |
| "Finite-T in 2D / Hubbard / fermions" | tanTRG. Read arXiv:2212.11973; budget O(D³) tangent-space sweeps plus Grassmann / Jordan-Wigner bookkeeping. |
| "Same physics, just cheaper" | Add U(1)/SU(2) symmetry to the indices (`/using-itensors`) before raising Dc. |

When a variant is chosen, re-run method selection (step 1) with *its* cost model and hand the new primitives — MPO·MPO product, `Hⁿ` MPOs, QN indices — to `/using-itensors`. The convergence plan in `## Verification` still applies, but the dominant error source shifts (e.g. XTRG removes the linear-cooling truncation pileup; SETTN removes Trotter error).

## Details

LTRG maps a `d`-dimensional quantum lattice model at finite temperature into a `(d+1)`-dimensional classical tensor network by Trotter-Suzuki decomposition, then contracts it layer by layer while truncating the growing boundary with SVD.

This card is generic methodology. Paper-specific Hamiltonian choices, figure protocols, and target claims belong in `/reproduce-paper`; model facts belong in `.knowledge/models/`.

### Notation

- `d` spatial dimension; `β` inverse temperature; `τ` Trotter step; `K` steps with `β = Kτ`.
- `Dc` retained SVD dimension; `q` (a.k.a. `D`) local Hilbert dimension.
- Boundary tensor network: the partially contracted region.
- Log scale factors: accumulated normalizations needed to recover `Z` and the free energy.

### Algorithm

1. Split the local quantum Hamiltonian into Trotter-Suzuki pieces; approximate `Z = Tr e^{−βH}` as a product of imaginary-time gates with `β = Kτ`.
2. Insert complete local bases between layers and read the result as a `(d+1)`-dim classical tensor network.
3. Build local transfer tensors from the gate matrix elements; SVD-factor them if the geometry requires.
4. Initialize the boundary tensor network; absorb one uncontracted layer.
5. Reshape and SVD; keep the largest `Dc` singular values; update the boundary.
6. Normalize, store the log scale factor; repeat layer absorption until the full imaginary-time extent is contracted.
7. Contract the remaining boundary; combine with the log factors to obtain `Z`, the free energy, and derived thermodynamics.

## Verification — implementation stage

### Intermediate (mid-run)

- Per-step normalization factors (largest singular value) stay finite and vary smoothly on a log scale — a divergence means a missing normalization.
- Discarded singular weight per SVD stays small and saturates as `Dc` grows.

### Final verification + expert criticism

- `τ → 0` extrapolation to remove Trotter error (dominant at high T).
- `Dc` convergence: the observable stops moving as `Dc` grows (e.g. Dc = 100 and 150 curves coincide); truncation error dominates at low T.
- Analytic/exact limits: benchmark vs the exact XY-chain solution (δf ≈ 7×10⁻⁶ at β = 120, Dc = 150); high- and low-T limits when the caller supplies them; β → large → ground-state energy e₀.
- Cross-check non-integrable models vs TMRG / QMC where available.
- Confirm every log scale factor is counted exactly once in the final quantity.
- **Criticize:** a single-(τ, Dc) number with no τ→0 and no Dc-convergence study; trusting low-T data at small Dc; no benchmark against an exact / QMC reference; and ignoring that high-T error is Trotter while low-T error is truncation.

## Citations

- `.knowledge/literature/ltrg/1011.0155_linearized-tensor-renormalization-group-algorithm-for-the-ca.md` — Li et al. (2011), original LTRG paper.
- Successors (not yet in `.knowledge`; pull with `/download-ref`): bilayer LTRG++ arXiv:1612.01896 (PRB 95, 144428); SETTN arXiv:1609.01263 (PRB 95, 161104(R)); XTRG arXiv:1801.00142 (PRX 8, 031082); tanTRG arXiv:2212.11973 (PRL 130, 226502).
- ITensors.jl setup, API primitives, and runtime live in `/using-itensors`.


## Oracle card — .knowledge/solvable/aklt-chain/ORACLE.md

# AKLT spin-1 chain — exact-solution oracle

Technique: T5 (frustration-free / exact eigenstates) · Tier: C (exact ground state only) · Script: S

## Hamiltonian & conventions

$$ H = \sum_{i=1}^{L} \left[ \mathbf{S}_i\cdot\mathbf{S}_{i+1} + \tfrac{1}{3}\left(\mathbf{S}_i\cdot\mathbf{S}_{i+1}\right)^2 \right], \qquad \text{PBC } (\mathbf{S}_{L+1}\equiv\mathbf{S}_1) $$

Conventions: spin-1 `S`-operators (`d=3`, `S^z = +1,0,-1`); the biquadratic coefficient is fixed at `1/3` (the AKLT point); coupling set to the energy unit `J=1`. See `.knowledge/conventions.md`.

Physics card: `.knowledge/models/aklt/MODEL.md`. That card uses the **same** spin-1 `S`-operator convention and the same `H = Σ [S_i·S_{i+1} + ⅓(S_i·S_{i+1})²]` form, and quotes the identical exact anchors (`E/N = −2/3`, string order magnitude `4/9`, correlation length `ξ = 1/ln 3`). No convention translation is needed between the two cards.

## Solvability statement

T5 (frustration-free / exact eigenstates): on each bond the local term equals `2P₂ − 2/3`, where `P₂` projects the bond onto total spin 2 (for two spin-1's the bilinear-plus-⅓-biquadratic form takes the value `4/3` in the spin-2 channel and `−2/3` in the spin-0 and spin-1 channels, i.e. `2P₂ − 2/3`). So `H = 2Σ_bond P₂ − 2N/3` with `P₂ ≥ 0` and `N = L` bonds (PBC). The valence-bond-solid (VBS) state — the exact bond-dimension-2 matrix-product state with `A^{+}=√(2/3)σ^+`, `A^{0}=−√(1/3)σ^z`, `A^{−}=−√(2/3)σ^-` — carries zero weight in every bond's spin-2 channel, so it is annihilated by every `P₂` and is the **exact** ground state with energy `E₀ = −2N/3`. It is unique on the periodic chain and 4-fold degenerate with open boundaries (two emergent spin-½ edge modes). What is exact is fully closed-form: the ground energy `−2/3` per site, the two-point function `⟨S^z_iS^z_{i+r}⟩ = (4/3)(−1/3)^r`, and the string order `O^z = −4/9`, all read off the 2×2 transfer matrix (eigenvalues `1, −1/3`). **Not exact:** everything except the ground state. The generic excited spectrum is *not* solvable in closed form, and in particular the Haldane gap above the VBS is **not** a closed-form quantity — it is only known numerically (ED `≈ 0.70` on the `L=8` PBC cluster reported here; the rigorous lower bound of AKLT/Knabe is a bound, not the gap). This is a genuine Tier-C card: only the ground state (and its exact correlators) is exact, not the spectrum.

## The exact VBS / MPS story

Put a spin-½ "Schwinger boson" pair on each site and project onto the site's `S=1` symmetric subspace; link neighbouring sites by a singlet (a valence bond). The result is the AKLT VBS, written as a periodic MPS `|ψ⟩ = Σ_{\{m\}} \mathrm{Tr}(A^{m_1}\cdots A^{m_L})\,|m_1\dots m_L⟩` with the three 2×2 matrices above. Because a valence bond caps the total spin of any bond at 1, the state has no spin-2 weight on any bond and is annihilated term-by-term by `Σ P₂` — the defining *frustration-free* property. The 2×2 transfer matrix `E = Σ_m A^m\otimes \bar A^m` has eigenvalues `{1, −1/3, −1/3, −1/3}`; the subdominant `−1/3` sets both the exponential decay of `⟨S^z_iS^z_{i+r}⟩` (correlation length `ξ = 1/\ln 3`) and, through the `e^{iπS^z}`-decorated transfer matrix, the non-vanishing string order that diagnoses the hidden `Z₂×Z₂` order of the Haldane phase.

## Exact results

- Ground energy per site: `e₀ = −2/3` (exact, VBS); total `E₀ = −2L/3` on the `L`-bond periodic chain [@AKLT1987]
- Ground-state degeneracy: `1` (PBC); `4` (OBC — two spin-½ edge modes) [@AKLT1987]
- Spin correlator: `⟨S^z_iS^z_{i+r}⟩ = (4/3)(−1/3)^r` (`r ≥ 1`); full `⟨\mathbf{S}_i·\mathbf{S}_{i+r}⟩ = 4(−1/3)^r`; correlation length `ξ = 1/\ln 3 ≈ 0.910` [@AKLT1987]
- String order parameter: `O^z = \lim_{|i-j|→∞} ⟨S^z_i\,e^{iπ\sum_{i<k<j}S^z_k}\,S^z_j⟩ = −4/9` [@AKLT1987]
- Haldane gap: **not closed form** — numerical only (ED `≈ 0.700` at `L=8` PBC, this convention; thermodynamic value `≈ 0.35 J` from DMRG in the literature)

## Oracle script

`python oracle.py --L 8` → prints `e0_per_site` (`−2/3`), `e0_total_pbc` (`−2L/3`), `szsz_r1` (`−4/9`), `szsz_r2` (`4/27`), `string_order` (`−4/9`), `gap_pbc_ed` (numerical Haldane gap at `L`). Importable: `compute(L=8)`; helpers `aklt_H(L, pbc)`, `aklt_mps_state(L)`, `szsz_correlator(r)`, `string_order()`.

Self-test anchors: (1) **ground truth** — PBC `E₀ == −2L/3` and unique GS at `L∈{6,8}` by ED; (2) OBC `L=6` gives `E₀ = −2·5/3` with 4-fold GS; (3) the explicit MPS state is an **operator-level** exact eigenstate — `‖H|ψ⟩ − E|ψ⟩‖ < 1e-10` with `E = −2L/3`, and `|⟨ψ_MPS|ψ_ED⟩| = 1`; (4) the transfer-matrix correlator equals `(4/3)(−1/3)^r` to `1e-12` for `r=1..4`, and the finite-`L=8` trace formula matches the direct MPS-state expectation to `1e-10`; (5) the string order equals `−4/9` to `1e-12`.

## Benchmarks

| Quantity | Params | Exact value | Source |
|---|---|---|---|
| `e0_per_site` | AKLT point, any `L` | `−2/3` | [@AKLT1987] |
| `szsz_r1` = `⟨S^z_iS^z_{i+1}⟩` | infinite chain | `−4/9` | [@AKLT1987] |
| `szsz_r2` = `⟨S^z_iS^z_{i+2}⟩` | infinite chain | `4/27` | [@AKLT1987] |
| `string_order` `O^z` | infinite chain | `−4/9` | [@AKLT1987] |
| GS degeneracy | PBC / OBC | `1` / `4` | [@AKLT1987] |
| Haldane gap | `L=8` PBC (numerical) | `≈ 0.700` (not closed form) | ED (this card) |

## Verification recipes

- To check a DMRG/MPS run: the AKLT ground state is an exact `χ=2` MPS, so DMRG must converge to `E/L = −2/3` to machine precision at bond dimension `2` — failure flags a setup error. Compare `⟨S^z_iS^z_{i+r}⟩` against `(4/3)(−1/3)^r` and the string order against `−4/9` (tolerance `1e-8`).
- To check an ED run at size `L`, PBC: compare the ground energy against `−2L/3` (exact) and confirm the GS is unique; with OBC expect a 4-fold near-degenerate ground manifold (the spin-½ edges).
- Do **not** compare a measured Haldane gap to a closed form — there is none; use the numerical `gap_pbc_ed` at matched `L` (finite-size) or the literature thermodynamic `≈ 0.35 J`.

## Key reference

[@AKLT1987] — Affleck, Kennedy, Lieb & Tasaki's rigorous construction of the valence-bond ground state, the proof of the spectral gap, the exponentially decaying correlations, and the hidden topological (string) order used above. Rendered: bib stub — no PDF reachable (2026-07-14).

