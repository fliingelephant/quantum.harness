# CELL BRIEF — kicked-ising-floquet × ed

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `kicked-ising-floquet` — oracle: `.knowledge/solvable/kicked-ising-floquet/oracle.py` (card: `.knowledge/solvable/kicked-ising-floquet/ORACLE.md`, embedded below)
- method: `ed` — spec: `skills/method-ed/SKILL.md` (embedded below)
- **Your method assignment is FIXED.** The campaign measures what `ed`
  itself can achieve on this model. That another method is cheaper, more
  accurate, or recommended by the card for this regime is expected and
  irrelevant — cross-method comparison is the matrix's job, not yours. You
  succeed by faithfully running `ed` to its limit, or by evidencing
  precisely where and how it fails (R4, R5).
- working dir: this repo checkout (campaign worktree). Cluster: hpc2, pre-configured —
  submit/monitor/fetch ONLY via `scripts/harness_slurm.sh` (reads the active profile;
  remote repo `/hpc2hdd/home/hzhou361/quantum.harness`, runs under
  `/hpc2hdd/home/hzhou361/harness-runs`). Partitions: default `i64m512u`;
  smoke tests on `debug` only if `campaigns/solvable-benchmark/bootstrap.json`
  says it exists.

## Deliverables — write into `campaigns/solvable-benchmark/cells/kicked-ising-floquet--ed/`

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

## Method card — skills/method-ed/SKILL.md

---
name: method-ed
description: Use when an exact diagonalization track, ED reproduction, full spectrum, symmetry sector, scar, ETH, level statistics, quench dynamics, finite-temperature ED (FTLM/TPQ), spectral function, interior-spectrum / MBL eigenstates, or finite-cluster oracle needs method-level route and tool selection.
---

# Method ED

## Overview

Exact diagonalization (ED) writes the many-body Hamiltonian in an explicit finite basis — or applies it matrix-free — and extracts eigenvalues, eigenvectors, dynamics, or thermal traces with **no approximation beyond the finite cluster**. It is the small-system oracle every approximate method (DMRG, QMC, VMC, NQS, VQE) is calibrated against, and the only method that natively returns the full spectrum with all eigenvectors. Everything scales with **D, the dimension of the symmetry-reduced block** — never the site count N alone. Dense and Lanczos eigenpairs are exact to machine precision (residual-checked); FTLM/TPQ and KPM carry a controlled stochastic error; the only physics bias is the finite cluster itself.

> **When this card is invoked, before any choice, orient the user with this table (interaction principles below), filling the right column with *their* actual problem. If those aren't fixed yet, use the table to elicit them.**

| Ingredient | What it is | Your setup |
|---|---|---|
| Hamiltonian H | the model and couplings on a finite cluster | *(user's model + couplings)* |
| Basis / constraint | local space per site; any constrained Hilbert space (e.g. Rydberg blockade) | *(spin-½ / electron / constrained rule)* |
| Boundary & cluster | OBC/PBC; for 2D the cluster shape, aspect ratio, allowed momenta | *(boundary, cluster)* |
| Symmetry sectors | conserved quantum numbers that block-diagonalize H: Sz / particle number, momentum k, parity p, spin flip z | *(which are imposed, which deliberately not)* |
| Target observable | what the figure needs: spectrum, states, dynamics, T>0 curves, spectral function | *(the plotted quantity + which states)* |
| Route | decided by what the figure needs from the spectrum — the route table in *Select method* | *(route + why)* |
| Block dimension D | the symmetry-reduced dimension — sets memory and wall time | *(compute before any estimate)* |

> **Interaction principles — all user-facing surfacing in this card.** Plain language, no jargon: define every term, symbol, and axis before first use. No walls of words — a few sentences or one compact table per turn. One decision at a time, recommendation-first with one-line pros/cons. Precise and concise; let the user feel each choice, never a silent default.

## Sources

- **Methodology reference** (reproduction-grade algorithms and the numeric anchors: basis construction, symmetry adaptation, Lanczos, continued fraction, FTLM/TPQ estimators, validation benchmarks): `references/ed-methodology.md`
- **Method-zoo cards** (M1–M14 property tables, cost classes): `.knowledge/methods/ed-full`, `ed-lanczos`, `ftlm-tpq`, `kpm`; `fci` is the quantum-chemistry sibling (same wall, different tooling). Model → method gate: `.knowledge/method-property-map.md`.
- **Knowledge cards**: `.knowledge/symmetry-cheatsheet.md` (conserved quantities, lattice point groups — the sector inventory), `.knowledge/conventions.md` (sign / normalization defaults), `.knowledge/limits.md` (exact limits for anchor checks).
- Tool skills: `/using-xdiag` — **XDiag.jl** (Julia), the canonical symmetry-resolved ED stack; `/using-quspin` — **QuSpin** (Python), the fallback and the constrained-basis route.
- Expert sources — the routing, sector, and verification judgment in this card is distilled from: `docs/ed/interview.html` (practitioner interview), `docs/ed/review.html` (2026 landscape: feasibility ceilings, 16-tool catalog, tricks).
- Track README: `tracks/ed/README.md`
- Literature (rendered under `.knowledge/literature/ed/`): Sandvik `1101.3281`; Weiße & Fehske `10-1007-978-3-540-74686-7-18`; XDiag `2505.02901`; QuSpin `1610.03042`.

## Select method — step 1

### Suited for

- **Full spectrum with every eigenvector** — scar towers, ETH diagnostics, level statistics, eigenstate entanglement, exact thermodynamics. No other method returns this at all.
- **Exact oracle** — ground/low-lying states on small clusters to calibrate DMRG / QMC / VMC / NQS at the same size.
- **Exact real-time dynamics** — quenches, revivals, Loschmidt echoes with no Trotter error and no truncation.
- **Finite temperature** — exact canonical sums at full-spectrum sizes; FTLM/TPQ pushes 10–15 sites further.
- **Spectral functions on finite clusters** — S(q,ω), A(ω), σ(ω) by continued fraction or KPM.
- The selecting judgment: **choose ED for what other methods cannot do.** If the target only needs a ground-state expectation at large size, ED is the cross-check, not the workhorse.

### Worked examples — the ED track target

The track paper (Turner et al., Nature Physics 14, 745 (2018) — PXP quantum many-body scars) exercises three routes on one model; `.knowledge/models/rydberg-pxp/MODEL.md` owns the model facts, including the exact constrained-space counts. The blockaded chain has Fibonacci-scale dimension D ~ φ^N ≈ 1.618^N, not 2^N — at N = 32 (PBC) that is ≈ 4.9×10⁶ vs 4.3×10⁹, three orders of magnitude, which decides both feasibility and tooling.

| Figure | Target | Route | Sector discipline |
|---|---|---|---|
| Fig 2 | \|Z₂⟩ quench revivals, fidelity vs t | Krylov time evolution in the constrained basis | constrained enumeration correct: dim = the model card's exact count |
| Fig 3 | scar tower: \|⟨Z₂\|E_n⟩\|² vs E | dense full spectrum in one fully specified sector | k = 0 and k = π blocks (with inversion), where \|Z₂⟩ has weight |
| Fig 4 | level statistics (ETH-like bulk) | dense full spectrum, gap-ratio statistic | **one fully resolved sector**; degeneracies and the zero-energy subspace removed |

### Route elsewhere when

| Target | Better tool | Why |
|---|---|---|
| Block D beyond the frontier even after all symmetries (see *Cost & resource estimate*) | `/method-mps`, `/method-qmc`, `/method-vmc` | the d^N wall is physical; approximate methods exist for exactly this |
| 1D / quasi-1D ground state at large L, no full spectrum needed | `/method-mps` (DMRG) | polynomial in L instead of exponential |
| Sign-free finite-T at large size | `/method-qmc` (SSE) | stochastic trace without the Hilbert-space wall |
| 2D ground states beyond small tori | `/method-peps`, `/method-qmc` | ED tops out near N = 36–48 even at the frontier |
| Quantum-chemistry Hamiltonians (orbitals + integrals) | `fci` zoo card | same method, different tooling (selected-CI / FCIQMC ecosystems) |

### Options & trade-offs — the route table

**First identify what the figure needs from the spectrum: a few eigenpairs, an energy window, the full spectrum — or no eigenpairs at all** (dynamics, thermal averages, spectral functions). That fixes the branch; the block dimension D then fixes feasibility within it (numbers in *Cost & resource estimate*).

| The figure needs | Route | Zoo card | Consequence |
|---|---|---|---|
| **full spectrum** — every eigenpair of a block (scars, ETH, level stats, exact thermodynamics) | **Dense full ED** | `ed-full` | complete information, but matrix + eigenvectors in memory — feasible only while D permits; beyond that, reformulate (energy window, stochastic trace) or shrink the system |
| **a few extremal eigenpairs** — ground state, gap, low-lying tower | **Lanczos / Krylov** | `ed-lanczos` | few exact eigenpairs at a-few-vectors memory; the oracle route |
| **eigenpairs in an energy window** — MBL, scar towers beyond dense reach | **Shift-invert / polynomial filter** | `ed-lanczos` | interior access, but only with an explicit memory or filter budget |
| **no eigenpairs** — a quench: ψ(t), revivals, echoes | **Krylov time evolution** | `ed-lanczos` | exact dynamics, no Trotter error; cost = matvecs per step × steps |
| **no eigenpairs** — T > 0 curves beyond full-spectrum sizes | **FTLM / TPQ** | `ftlm-tpq` | stochastic trace over R random vectors; error shrinks with R and with D |
| **no eigenpairs** — S(q,ω), A(ω), σ(ω) | **Continued fraction / KPM** | `ed-lanczos` / `kpm` | one extra Lanczos run / M Chebyshev matvecs; CF sharp at poles, KPM smooth for continua |

### Routing — surface to the user

> **Surface the route as the forcing chain** — first *how much of the spectrum the figure needs*, then what that forces — e.g. *"scar overlaps need many eigenstates ⇒ full spectrum ⇒ dense in one fully specified sector while D permits; beyond that, the eigenstates in an energy window (shift-invert / polynomial filter)"*, *"a revival curve is a quench ⇒ no eigenpairs needed ⇒ Krylov time evolution from \|Z₂⟩"*. Present 2–3 options only at a genuine fork; when reproducing, the paper's route wins — confirm it first, deviate only with the deviation recorded.

## Select software — step 2

### Routing rule

**`/using-xdiag` by default** for research-grade ED: symmetry-adapted blocks (generic space-group irreps), Lanczos, Krylov time evolution, Julia harness runs. **`/using-quspin` when** the paper/official code is Python or QuSpin, a QuSpin example matches the target, or the Hilbert space is *constrained* — QuSpin's constrained-basis machinery is the clean route. If neither tool expresses the target cleanly, the fork is official paper code / web search / custom build — writing the basis enumeration and Hamiltonian construction by hand (recipes in `references/ed-methodology.md`) and handing the matrix to a standard eigensolver; a larger, more error-prone effort — recorded as a deviation. This card supplies capability facts only (e.g. neither harness tool has GPU kernels — feature matrix below); hardware and compute placement are surfaced and confirmed with the user per reproduce-paper, never defaulted here.

### The packages

- **XDiag** (C++17 core, `XDiag.jl` Julia wrapper; Wietek group, MPI-PKS Dresden; Apache-2.0) — the only public implementation of sublattice coding + generic space-group irreps in an ITensors-style API; spin-½ to N ≈ 50 distributed. Lanczos, Krylov real/imaginary time evolution, dense extraction for small blocks. Expert judgment: the canonical choice; advanced sparse solvers and spectral transformations. Sharp edges: no SU(2), no GPU, no native constrained bases; distributed (MPI) build has no symmetrized blocks yet. → `/using-xdiag`
- **QuSpin** (Python + Cython kernels; Weinberg & Bukov; BSD-3) — its user-defined-basis machinery (`user_basis`, Numba precheck) is *the* way to handle constrained Hilbert spaces (PXP, quantum dimer, Rydberg) without dropping to raw NumPy; 1D symmetry blocks by keyword, general-basis maps for any lattice; dense, Lanczos, Krylov evolution, one-liner shift-invert; the FTLM reference implementation (example 21). Expert judgment: user friendly. Sharp edges: single node only (no MPI), memory ceiling D ~ 10⁷–10⁸, maintenance velocity slowed. → `/using-quspin`

### Feature matrix — capability × package

| Capability | XDiag | QuSpin |
|---|---|---|
| U(1) sectors (Sz / particle number) | ✓ | ✓ |
| Space-group irreps (momentum + point group) | ✓ generic, any lattice | 1D built-ins; general-basis maps |
| **Constrained basis (PXP-type)** | **✗** — full space + projector ops | **✓ `user_basis`** |
| Dense full spectrum | `matrix` + LAPACK | `eigh` |
| Lanczos low-lying | ✓ | ✓ (ARPACK) |
| Krylov time evolution | ✓ | ✓ |
| Shift-invert interior | ✗ | ✓ one-liner |
| FTLM / TPQ | imaginary-time primitives | example-21 FTLM |
| Distributed (MPI) | ✓ (no symmetrized blocks) | ✗ |
| GPU | ✗ | ✗ |

> **The one gotcha to surface (and the track's own fork):** a constrained Hilbert space decides the tool. XDiag has no constrained-basis block — a PXP target in XDiag means the full 2^N space with projector-dressed operators, ~three orders of magnitude larger at N = 32. QuSpin enumerates the constrained space directly. Check the enumerated dimension against the model card's exact count before trusting anything downstream.

### Surface to the user

> **Surface the software choice** as a short what/why table (interaction principles above): the recommended package for the chosen route, what it is and who maintains it, and 1–2 real alternatives with their setup state. Offer `Search web for official paper code / setup` unless forbidden or already verified. Be honest when the route means implementing a probe or estimator by hand (FTLM sums, a custom constrained basis) — that is a place the reproduction can silently diverge.

### Handoff

Invoke **/using-xdiag** or **/using-quspin**. The tool skill owns package parameter values (tolerances, iteration caps, dtype, thread count), code shape, and the measured rate in the time estimate. This card owns the route, the sector list, the work counts, and verification.

## Method setup — step 3

Each knob with its default and the judgment behind it. Package-specific expression (constructor keywords, block arguments) lives in the `/using-*` cards.

| Knob | Default | Principle, effect & scaling |
|---|---|---|
| **Symmetries to impose** | all U(1) charges (Sz, particle number) always; spatial symmetries (translation, parity, point group, spin flip) when the paper uses them or the observable requires them — inventory per `.knowledge/symmetry-cheatsheet.md` | U(1) is free — it filters enumeration without changing basis states. Each spatial symmetry divides D by ~N or \|G\| but adds representative/phase bookkeeping — **the place bugs enter**, surfaced by the Hermiticity check. Record every exact symmetry deliberately not used. Level statistics require *all* of them resolved |
| **Sector to diagonalize** | problem-driven | low-energy target → the expected ground-state sector; ETH/scars → the largest sector, or the sector the initial/reference state lives in; thermodynamics → all sectors, summed with multiplicities. Wrong sector = a correct answer to the wrong problem |
| **Boundary & cluster** | match the paper; PBC for momentum-resolved data and level statistics | problem-driven: 2D cluster choice fixes aspect ratio, allowed momenta, point group — it is part of the physics, not a numerical detail |
| **Solver knobs per route** | Lanczos tolerance ~1e-12, iterations until the residual beats the observable tolerance; reorthogonalization **off for the ground state, full/selective for excited states and spectra**; FTLM/TPQ: R = 20–100, M_L = 50–100, more R at low T; KPM: order M sets resolution ≈ bandwidth/M, Jackson kernel; interior: explicit window + filter degree or LU memory budget | ghosts (spurious eigenvalue copies) appear exactly when many eigenpairs are pulled without reorthogonalization; FTLM/TPQ error ∝ 1/√(R·D) — check FTLM ≈ TPQ; interior solves are fragile without an explicit budget |
| **SU(2)** | not a priority to exploit — use it as a check | block-diagonalizing with non-abelian SU(2) is high implementation effort and the cheap symmetries already cover most targets; compute S(S+1) = ⟨S²⟩ on returned states and check multiplet degeneracies instead |
| **Basis representation** | package basis; custom only for constrained spaces the package cannot express | state→index lookup is the tool's job (hash map usually fastest; Lin tables / sublattice coding at large N); the *method-level* choice is package basis vs constrained-basis machinery vs hand-rolled — decided in step 2 |

> **Confirm the setup with the user before running — one knob per turn, never batched (interaction principles above).** Lead with the two that decide the result: (1) **the sector list** — wrong or incomplete sectors silently change the problem (and make level statistics meaningless); (2) **the route** — dense vs sparse fixes both what you get and what it costs. Then boundary/cluster, then solver knobs.

### Cost & resource estimate

The single home of ED cost numbers. Wall time is **one measured rate × a firm work count**: this card supplies the count, the tool skill measures the rate (one timing probe). All counts are in D — compute D first:

- **Dimension bookkeeping:** full space d^N (2^N spin-½, 4^L Hubbard); fixed Sz: C(N, N↑); Hubbard fixed (N↑,N↓): C(L,N↑)·C(L,N↓); constrained spaces: exact combinatorial count from the model card; translation ÷ ~N; point group ÷ ~\|G\|.
- **Dense full ED:** memory 8·D² bytes (real; ×2 complex) for the matrix plus eigenvector/workspace of the same order; time ∝ D³. Anchors (2026 review): workstation D ≈ 6×10⁴ in seconds, ≈ 1.5×10⁵ in hours (256–512 GB); fat node + ELPA/ScaLAPACK D ≈ 5×10⁵–10⁶.
- **Lanczos:** memory 2–3 vectors × 8·D bytes (+ all Λ vectors if fully reorthogonalizing); work = Λ × matvec, matvec ≈ z·D (z = terms per site), Λ ≈ 50–200 for extremal eigenpairs. Anchors: workstation/GPU-node D ~ 10⁸–10⁹; distributed frontier D ~ 10¹⁰–10¹² (XDiag N ≈ 50 Heisenberg).
- **Dynamics:** (matvecs per Krylov step) × time steps. **FTLM/TPQ:** R × M_L matvecs per sector. **KPM:** M × R matvecs.
- Past D > 2×10⁹, 32-bit index arithmetic silently overflows — 64-bit indices end-to-end.

> **Surface the cost before any scale choice (reproduce-paper step 4).** Plain language: show D for their sectors, the work count for the route, and the single unknown (the matvec or dense-eigh rate, settled by one probe). D is set by the sector bookkeeping — symmetries are the cost lever, not threads.

## Details

Generic methodology; the derivations and numeric anchors live in `references/ed-methodology.md` — basis encoding and lookup (§Hilbert-space & basis construction), momentum/parity/spin-flip representatives and phases (§Symmetry adaptation), Lanczos recurrence, ghosts and reorthogonalization, Jacobi-Davidson (§Diagonalization), continued-fraction spectral estimator (§Observables), FTLM/TPQ estimators (§Finite temperature), exact validation anchors (§Validation / benchmarks). Paper/model facts live in `/reproduce-paper` and `.knowledge/models/`.

### Notation

- `N`: physical sites or orbitals; `d`: local dimension.
- `D`: dimension of the selected symmetry-reduced block — the scale variable.
- Sector: fixed quantum-number block (Sz / particle number, momentum k, parity p, spin flip z).
- `z`: nonzeros per row of H (≈ terms per site); Λ: Lanczos iterations; R, M_L: FTLM/TPQ random vectors and Krylov depth; M: KPM expansion order.
- Level-spacing ratio: r_n = min(s_n, s_{n−1}) / max(s_n, s_{n−1}); ⟨r⟩ ≈ 0.386 Poisson vs ≈ 0.5295 GOE — valid only inside one fully resolved sector.

### Pitfalls

- **Unresolved symmetries** — level statistics from mixed sectors are meaningless; degeneracies and zero-energy subspaces (PXP) must be handled before gap ratios.
- **Basis convention drift** — spin vs Pauli normalization, fermion ordering, site indexing must match `.knowledge/conventions.md` and the model card; a factor-of-2 in couplings is the classic wrong-first-energy.
- **Symmetry-phase bugs** — representative mapping and character phases in projected bases are the most common silent failure; non-Hermiticity is how they surface.
- **Dense overuse** — building H densely when only extremal states are needed wastes O(D²) memory; matrix-free Lanczos is the default beyond small blocks.
- **Lanczos ghosts** — repeated spurious eigenvalues when pulling many states without reorthogonalization.
- **Interior-state fragility** — shift-invert/filter targets need explicit budgets and residual checks.
- **Degeneracy handling** — near-degenerate eigenvectors are basis-dependent; compare invariant subspaces or projectors.

## Verification — implementation stage

### Intermediate (mid-run)

Print before diagonalizing, in this order:

1. **Block dimension vs combinatorics** — the first printout; **stop on mismatch**. For constrained bases, against the model card's exact count.
2. **Hermiticity error** — surfaces symmetry-projection and phase bugs before they cost a run.
3. **Memory vs estimate** — **stop if far above** the D-based estimate.
4. Healthy-run signals: stable per-iteration matvec time, monotone residual decay, expected degeneracy pattern.

### Final verification + expert criticism

**Opt-in** — proposed to the user when they question a result (reproduce-paper owns the gate), never run unrequested.

- **Benchmark menu** — exactly solvable results (2-site singlet, Bethe ansatz; values in `references/ed-methodology.md` §Validation and `.knowledge/limits.md`); free-particle / zero-coupling results; results from an independent method, or a dense/sparse cross-check on a smaller block. Why this is the sharp check: solver diagnostics only prove the matrix *as given* was solved — an external benchmark is what catches a wrong matrix (a run can converge cleanly on the wrong H).
- **Residual** ‖H·ψ − E·ψ‖ for every reported eigenpair; **symmetry expectation values** of all imposed quantum numbers on returned states.
- **Observable normalization** — the plotted quantity on the paper's exact scale convention (per-site vs total, spin-½ vs Pauli factors of 2, 1/N counts in structure factors); a constant-factor offset from the paper's curve is the fingerprint of a normalization mismatch, not physics.
- **SU(2) multiplet check** where applicable; **sum rules** for spectral functions and η→0 stability; **FTLM ≈ TPQ** within error bars for finite-T.
- **Level statistics** only within one fully resolved sector, degeneracies removed.

> **Criticize:** level statistics over mixed or partially resolved sectors; solver convergence read as correctness (only an external benchmark distinguishes a converged run from a converged run on the wrong matrix); excited states or spectra pulled without reorthogonalization (ghosts counted as physics); a constrained-basis dimension never checked against the exact count (constraint silently wrong); the zero-energy degenerate subspace left inside PXP gap ratios; thermodynamic-limit claims from one cluster with no size series; SU(2) "imposed" by assumption instead of checked via ⟨S²⟩.

## Citations

- `.knowledge/literature/ed/1101.3281_computational-studies-of-quantum-spin-systems.md` — Sandvik: spin basis, momentum/parity/spin-flip bases, Lanczos, finite-T sums; the exact-anchor tables.
- `.knowledge/literature/ed/10-1007-978-3-540-74686-7-18.md` — Weiße & Fehske: fermion/Hubbard basis, translation symmetry, Lanczos, Jacobi-Davidson.
- `.knowledge/literature/ed/2505.02901_xdiag-exact-diagonalization-for-quantum-many-body-systems.md` — XDiag: sublattice coding, Lin tables, spectral functions, TPQ/FTLM vocabulary.
- `.knowledge/literature/ed/1610.03042_quspin-a-python-package-for-dynamics-and-exact-diagonalisati.md` — QuSpin reference.
- Gap-filling estimators (continued fraction: Gagliano–Balseiro 1987, Dagotto RMP 1994; FTLM: Jaklič–Prelovšek 1994; TPQ: Sugiura–Shimizu 2012/2013) — supplied with full formulas in `references/ed-methodology.md`.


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

