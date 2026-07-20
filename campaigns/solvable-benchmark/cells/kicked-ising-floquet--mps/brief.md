# CELL BRIEF — kicked-ising-floquet × mps

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `kicked-ising-floquet` — oracle: `.knowledge/solvable/kicked-ising-floquet/oracle.py` (card: `.knowledge/solvable/kicked-ising-floquet/ORACLE.md`, embedded below)
- method: `mps` — spec: `skills/method-mps/SKILL.md` (embedded below)
- **Your method assignment is FIXED.** The campaign measures what `mps`
  itself can achieve on this model. That another method is cheaper, more
  accurate, or recommended by the card for this regime is expected and
  irrelevant — cross-method comparison is the matrix's job, not yours. You
  succeed by faithfully running `mps` to its limit, or by evidencing
  precisely where and how it fails (R4, R5).
- working dir: this repo checkout (campaign worktree). Cluster: hpc2, pre-configured —
  submit/monitor/fetch ONLY via `scripts/harness_slurm.sh` (reads the active profile;
  remote repo `/hpc2hdd/home/hzhou361/quantum.harness`, runs under
  `/hpc2hdd/home/hzhou361/harness-runs`). Partitions: default `i64m512u`;
  smoke tests on `debug` only if `campaigns/solvable-benchmark/bootstrap.json`
  says it exists.

## Deliverables — write into `campaigns/solvable-benchmark/cells/kicked-ising-floquet--mps/`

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

## Method card — skills/method-mps/SKILL.md

---
name: method-mps
description: Use when an MPS / matrix-product-state reproduction or calculation needs method-level route and tool selection — ground states, order parameters, correlations, gaps, dynamics, or finite-T of 1D and quasi-1D (narrow-cylinder) Hamiltonians, in either the finite-chain regime (DMRG, TEBD) or the infinite / uniform regime (VUMPS, IDMRG, iTEBD, TDVP). Covers picking the algorithm and routing to the tool.
---

# Method MPS

## Overview

A Matrix Product State (MPS) writes the wavefunction of a 1D (or narrow quasi-1D) quantum system as a chain of small tensors, one per site, linked by **bond** indices. The bond size — the **bond dimension D** (also written χ) — is the single accuracy knob: it caps how much entanglement the state can carry, so the method is *controlled* (systematically improvable by raising D).

- **What it does.** Represent the state compactly, then either **variationally minimize the energy** (sweeping, DMRG / VUMPS) or **evolve in imaginary time** (TEBD / TDVP) to reach the ground state; real-time evolution gives dynamics. Observables (energy, order parameters, correlations, gaps, entanglement) are read off the converged tensors.
- **Two regimes.** **Finite** — an open or periodic chain of fixed length L (DMRG, TEBD). **Infinite / uniform** — one small **unit cell** of tensors repeated forever, giving the thermodynamic limit *directly* with no finite-size extrapolation (VUMPS, IDMRG, iTEBD).
- **Target.** Ground-state energy per site, order parameters, correlation functions and the correlation length, the gap, entanglement entropy; with time evolution, dynamics and (via purification / METTS) finite temperature.
- **What's approximated.** Truncating the bonds to finite D discards the smallest entanglement. Exact for gapped 1D as D grows; for **gapless / critical** systems the finite D imposes an effective correlation length (finite-entanglement scaling), so D must be pushed and scaled.

**Infinite-regime ground states — VUMPS.** Among the infinite-MPS ground-state algorithms, **VUMPS** (Variational Uniform MPS) converges the variational gradient to machine precision — *even at criticality*, where IDMRG and iTEBD stall — which is exactly the comparison in FIG.7 of the VUMPS paper (arXiv:1701.07035).

> **When this card is invoked, before any choice, orient the user with this table (interaction principles below), filling the right column with *their* actual problem — Hamiltonian, geometry, target. If those aren't fixed yet, use the table to elicit them.**

| Ingredient | What it is | Your setup |
|---|---|---|
| Hamiltonian H | the 1D / quasi-1D model and its couplings | *(user's model + couplings)* |
| Geometry | finite chain (length L, OBC/PBC) **or** infinite/uniform (unit-cell length) | *(finite L or infinite; cylinder width if quasi-1D)* |
| Bond dimension D | the MPS link size — the accuracy knob | *(target D / D-series)* |
| Algorithm | DMRG · TEBD · VUMPS · IDMRG · iTEBD · TDVP | *(which, and why)* |
| Target | energy / order parameter / correlations / gap / dynamics / finite-T | *(which observable, which states)* |
| What's approximated | finite-D truncation (+ Trotter step for TEBD) | *(D-convergence / τ→0 plan)* |

> **Interaction principles — all user-facing surfacing in this card.** Plain language, no jargon: define every term, symbol, and axis before first use. No walls of words — a few sentences or one compact table per turn. One decision at a time, recommendation-first with one-line pros/cons. Precise and concise; let the user feel each choice, never a silent default.

## Sources

- **Methodology reference** (reproduction-grade algorithm, parameters, validation, gap analysis): `references/mps-methodology.md`
- Tool skills:
  - `/using-mpskit` — **MPSKit.jl** (Julia): infinite MPS (VUMPS, IDMRG, IDMRG2), finite DMRG, TDVP. The canonical route for uniform/infinite ground states in this harness.
  - `/using-tenpy` — **TeNPy** (Python): iTEBD (the algorithm MPSKit lacks), iDMRG, VUMPS, finite DMRG/TEBD, finite-T purification.
  - `/using-itensors` — **ITensorMPS.jl** (Julia): finite DMRG / TEBD; infinite via ITensorInfiniteMPS.
- Primary literature (rendered in `.knowledge/literature/mps-based-algorithm/`):
  - **1701.07035** — Zauner-Stauber, Fishman, Verstraete et al., PRB **97**, 045145 (2018) — VUMPS; the source for the infinite-regime Details, the gradient-norm stop criterion, and the FIG.7 benchmark.
- Foundational (pull with `/download-ref` if needed): White PRL 69 (1992) / PRB 48 (1993) — DMRG; Vidal PRL 91 (2003), 93 (2004) — TEBD; McCulloch arXiv:0804.2509 (2008) — IDMRG; Haegeman et al. PRL 107 (2011), PRB 94 (2016) — tangent space / TDVP; Schollwöck Ann. Phys. 326 (2011) — MPS review.

## Select method — step 1

### Suited for
- **Ground states** — energy per site, order parameters, correlation functions, gaps, entanglement — of **1D chains and narrow quasi-1D cylinders**. The workhorse for these.
- **Thermodynamic limit directly** (infinite/uniform regime): no finite-size extrapolation — VUMPS / IDMRG / iTEBD give the per-site energy of the infinite system; the correlation length comes from the transfer matrix; gapless vs gapped is diagnosed by finite-entanglement scaling in D.
- **Critical / gapless 1D** — feasible but D-hungry; VUMPS is the cleanest converger here.
- **Dynamics** (real-time TEBD / TDVP) and **finite temperature** (purification / METTS) — supported, but treat as beyond the basic ground-state reproduction unless the target figure is explicitly dynamics or thermodynamics.

### Worked examples

Anchor the user's problem to the nearest row and quote its scale as a concrete reference. The four FIG.7 panels of 1701.07035 are an infinite-MPS convergence-speed benchmark (wall time / iterations vs gradient norm) across the three infinite algorithms; *D* is the bond dimension, the cell is the repeated unit.

| Ref | Model | Problem type | Scale | Calculated |
|---|---|---|---|---|
| 1701.07035 FIG.7a | spin-1 XXZ, Δ=1 (Haldane, **gapped**) | infinite ground state, convergence speed | D=120, 1-site cell, no symmetry | e₀ (≈ −1.401484); VUMPS drives ‖B‖→~1e-12 |
| 1701.07035 FIG.7b | spin-½ XXZ, Δ=2 (**gapped** AFM) | infinite ground state | D=54, 2-site cell | e₀ (no closed form) |
| 1701.07035 FIG.7c | spin-½ XXZ, Δ=1 (isotropic Heisenberg, **critical**) | infinite ground state — the hard case | D=70, 1-site cell via sublattice rotation | e₀ = ¼ − ln2 ≈ −0.4431; **VUMPS reaches ‖B‖~1e-12 while IDMRG / iTEBD stall ~1e-4** |
| 1701.07035 FIG.7d | Hubbard chain | infinite ground state (fermionic) | 2-site cell | e₀ |
| classic | spin-½ Heisenberg / XXZ, finite chain | finite ground state, finite-size trend | DMRG, L up to ~100s, D~few×100 | E(L), order parameter, correlations → 1/L extrapolation |

### Route elsewhere — when MPS isn't the right tool

MPS fits **1D and narrow quasi-1D**. Route away when:

| Target | Better tool | Why |
|---|---|---|
| Genuinely 2D / wide systems | PEPS (`/method-peps`) | MPS bond dimension blows up exponentially with cylinder width |
| Classical stat-mech / finite-T tensor networks | LTRG (`/method-ltrg`) | different contraction; MPS isn't the natural object |
| Full spectrum / level statistics, small system | ED (`/method-ed`) | MPS gives low-lying states, not the whole spectrum |
| Large-scale unfrustrated 2D/3D ground states | QMC (`/method-qmc`) | sign-free QMC scales better when there's no sign problem |

> **When the user's goal falls outside 1D/quasi-1D:** recognize it before any setup; explain *what fits better and why* in a short what/why table; stay warm — guide, don't dismiss. (Interaction principles above.)

### Options & trade-offs

| Algorithm | Regime | Good at | Weak at | When to use |
|---|---|---|---|---|
| **DMRG** | finite | robust, mature ground states of gapped 1D / cylinders; order parameters & correlations | finite-size *and* finite-D error → needs extrapolation; slow/unstable for gapless | finite chains and cylinders; anything needing edge physics or 1/L trends |
| **VUMPS** | infinite | **variational uniform fixed point; fastest, cleanest convergence — gradient ‖B‖→machine precision even at criticality** | needs a translation-invariant setup; per-iteration effective eigensolves | the **default for infinite ground states**; the FIG.7 winner, especially critical |
| **IDMRG** | infinite | thermodynamic limit by growing + translating a DMRG cell; reuses DMRG machinery; MPO Hamiltonians | converges to the true uniform fixed point slower than VUMPS; can stall at criticality | infinite ground states when DMRG infrastructure is already in hand |
| **iTEBD** | infinite | simple; imaginary-time projection from a product state; thermodynamic limit | Trotter error (τ→0 needed); slow near criticality; awkward for long-range H | infinite, short-range, gapped; a preparation/evolution route |
| **TEBD (real-time) / TDVP** | finite & infinite | dynamics; TDVP handles long-range / MPO Hamiltonians | entanglement growth caps reachable time | dynamics targets (out of basic reproduction scope) |

### Routing — surface to the user

> **Present the choice as a table:** which algorithm, when to choose it, which fits their case. Make them feel the one consequence that decides it:
> - **Finite chain / cylinder, or edge physics / 1/L trends needed → DMRG.**
> - **Infinite / thermodynamic-limit ground state → VUMPS** (the default): it converges the tangent-space gradient to machine precision even at criticality, where IDMRG and iTEBD stagnate — the exact lesson of FIG.7. Pick IDMRG/iTEBD only to reproduce a paper that used them, or to *compare* convergence (as FIG.7 does).
> - **Dynamics → TEBD/TDVP** (flag as beyond basic ground-state scope).
> When reproducing, the deciding fact is usually *which algorithm the paper used* — confirm that first.

## Select software — step 2

### Routing rule
**If the chosen algorithm is available in MPSKit, use MPSKit; otherwise route to TeNPy or ITensorMPS.jl.** MPSKit is the harness's canonical Julia tensor-network stack and covers the whole infinite-MPS family except one — **iTEBD**, which forces a route to TeNPy.

### The packages

- **MPSKit.jl** (Julia; Verstraete-group / QuantumKitHub, maintained) — VUMPS, IDMRG, IDMRG2, GradientGrassmann, finite DMRG / DMRG2, TDVP. **No TEBD of any kind** (time evolution is TDVP / WII / TaylorCluster). Pairs with **MPSKitModels.jl** (ready Hamiltonians: `heisenberg_XXZ`, `heisenberg_XYZ`, Hubbard, …) and **TensorKit.jl** (tensors, abelian/non-abelian symmetries). → `/using-mpskit`.
- **TeNPy** (Python; Hauschild & Pollmann, maintained) — **iTEBD** (`TEBDEngine`), iDMRG, VUMPS, finite DMRG / TEBD, finite-T purification. The route whenever the target *is* iTEBD, or when a Python ecosystem is preferred. → `/using-tenpy`.
- **ITensorMPS.jl** (Julia; ITensor project) — finite DMRG / TEBD with the observer/sweeps interface; infinite via **ITensorInfiniteMPS.jl**. → `/using-itensors`.

### Feature matrix — algorithm × package

| Algorithm | MPSKit | TeNPy | ITensorMPS |
|---|---|---|---|
| finite DMRG | ✓ | ✓ | ✓ |
| finite TEBD | ✗ | ✓ | ✓ |
| **iTEBD** | **✗** | **✓** | (ITensorInfiniteMPS) |
| IDMRG | ✓ | ✓ | ITensorInfiniteMPS |
| **VUMPS** | **✓** | ✓ | — |
| TDVP | ✓ | ✓ | ✓ |

> **The one gotcha to surface:** MPSKit has **no TEBD** — a paper's iTEBD curve must come from TeNPy (this is exactly what FIG.7's iTEBD panel required). Everything else infinite (VUMPS, IDMRG) stays in MPSKit.

### Surface to the user

> **Surface the software choice** as a short what/why table (interaction principles above): the recommended package for the chosen algorithm (per the routing rule and feature matrix), what it is and who maintains it, and 1–2 real alternatives with their setup state. Offer `Search web for official paper code / setup` unless forbidden or already verified. Be honest that a custom convergence probe (per-iteration trajectory, gradient norm) may need a package iteration hook or a `Pkg.develop` clone — see reproduce-paper step 2.

### Handoff
Invoke **/using-mpskit** for infinite (VUMPS/IDMRG) or finite work in the Julia stack; **/using-tenpy** for iTEBD or the Python route; **/using-itensors** for ITensorMPS finite work. The tool skill owns bond dimension, sweeps, tolerance, unit-cell construction, symmetry setup, the convergence probe, and the time estimate. This card owns algorithm choice, the conceptual knobs, and verification.

## Method setup — step 3

Each knob with its default and a consolidated principle/effect (with scaling where it matters). Package-specific values (constructor keywords, env vars) live in the `/using-*` cards. *(Math unicode/plain.)*

| Knob | Default | Principle, effect & scaling |
|---|---|---|
| **Bond dimension D (χ)** | problem-dependent (FIG.7: 54–120; cylinders & critical want larger) | the single accuracy lever — caps the entanglement the state carries. Energy decreases monotonically and asymptotes as D grows; **gapless/critical** systems never fully converge at fixed D (finite-entanglement scaling: effective ξ ~ D^κ) so D must be scaled. Cost ~D³ per local update |
| **Unit cell** (infinite) | smallest cell compatible with the ground-state order | the repeated translation period. **Must be ≥ the period of the order**, or the ansatz literally cannot represent the state — a Néel / AFM ground state needs a **2-site** cell, a uniform / Haldane state a **1-site** cell. *Symmetry-breaking trick:* a sublattice rotation can fold an ordered 2-site state back to a 1-site cell — FIG.7c rotates every second spin (π about z), mapping critical XXZ to a 1-site problem |
| **Tolerance / stop criterion** | VUMPS/IDMRG: gradient norm ‖B‖ < 1e-10…1e-12; DMRG: ΔE/sweep + 2-site variance; iTEBD: energy plateau | the convergence target. **Tangent-space gradient norm ‖B‖** — the norm of the projected energy gradient, →0 at the variational optimum (paper Eq.34) — is the right stop signal for VUMPS/IDMRG; in MPSKit it is `calc_galerkin`, in TeNPy `tangent_projector_test`. DMRG uses energy change per sweep and the variance ⟨H²⟩−⟨H⟩². Too loose → biased energy; too tight → wasted sweeps |
| **Imaginary-time step τ** (iTEBD) | schedule 0.1 → 5e-4 in stages | Trotter error ~τ² (2nd order). Refine τ→0 in stages, running each to its energy plateau. **Pitfall:** a small τ alone makes per-step ΔE tiny *regardless of convergence* — never read that as converged; combine τ-refinement with enough total imaginary time |
| **Max iterations / sweeps** | VUMPS/IDMRG: ~100s; DMRG: ~10s of sweeps | a work cap; the stop criterion should fire first. Hitting the cap = not converged — raise it or D, don't report it |
| **Symmetry** | none, or U(1) Sz / particle number (SU(2) when available) | exploiting a conserved quantity block-diagonalizes the tensors → smaller, faster, and pins the sector. **The VUMPS paper deliberately uses no symmetry** to benchmark the bare algorithm; for production, U(1) Sz is a large speedup but fixes the sector — match the paper |
| **Initial state** | random, or a product state in the target sector | random explores but can land in a metastable state; a product state (Néel, dimer) in the right sector is more robust and pins the symmetry sector. Restart with a new seed if convergence stalls in a local minimum |

> **Confirm the setup with the user before running — one knob per turn, never batched (interaction principles above).**
>
> 1. **Orient once.** One plain hook — e.g. *"The bond dimension D is the dial: bigger D = more entanglement captured = closer to exact, at ~D³ cost. For an infinite system we also pick the repeating unit cell, which must be big enough to hold the magnetic order."* Then tie each knob to its role.
> 2. **Loop, one knob per turn.** Recommended option first, labeled "(Recommended)" only with a technical reason (the paper's value when reproducing), one-line why, then 1–2 alternatives with one-line pro/con.
> 3. **Ask one, STOP, wait.** Never batch; never accept a silent default.
> 4. **Lead with the two that decide the result:** (1) **bond dimension D** — the accuracy lever; too small reads as converged but is biased, fix is a D-series until the energy stops moving (and finite-entanglement scaling if gapless); (2) **unit cell** — too small cannot represent the order at all; match it to the ground-state period (or use the rotation trick). Then tolerance / stop criterion, then the rest.

### Cost & resource estimate

Wall time is **one measured rate × a fixed amount of work**: the per-iteration work is a firm count of D³ tensor operations; the unknown is the per-operation throughput (BLAS rate, threading), settled by one timing probe. Written in four quantities: **D** = bond dimension, **d** = physical (local) dimension, **L_cell** = unit-cell / chain length, **n_iter** = iterations or sweeps.

| Axis | Scaling |
|---|---|
| **Compute** | per iteration ∝ L_cell · d · D³ — dominated by the local effective eigensolve (VUMPS/DMRG) or SVD (iTEBD) on the D×D bonds; × n_iter. **Iterations differ by algorithm**: VUMPS reaches a given ‖B‖ in fewer iterations than IDMRG/iTEBD (the FIG.7 point), and critical systems need both more iterations and larger D |
| **Memory** | O(L_cell · d · D²) for the tensors + O(D² · χ_MPO) for the Hamiltonian environments — modest; compute, not memory, is usually the gate |
| **Wall time** | (L_cell · d · D³ · n_iter) ÷ throughput; throughput is the 1–2 order-of-magnitude unknown, settled by one short timing probe at the target D |

*FIG.7 illustration (D=54–120, d=2–3, 1–2-site cell, no symmetry): seconds to a few minutes on a laptop, single-thread. Larger D (cylinders, near-critical, 2D-as-cylinder) scales as D³ → route to a cluster (`/using-slurm`). Symmetry (U(1)) cuts the effective D substantially.*

> **Surface the cost before any scale choice (reproduce-paper step 4).** Plain language: wall time is *one measured rate × a firm D³ work count* — show the work for their D, name the single unknown (throughput, settled by one probe), and that **D is the dial that sets the cost**. **If the target figure is itself a wall-time benchmark** (like FIG.7), threading and warm-up handling are governed by reproduce-paper's *performance benchmark* rules — core/thread count is a confirmed knob, and JIT/setup/measurement time is excluded.

## Details

Generic methodology; paper/model facts live in `/reproduce-paper` and `.knowledge/models/`. Math is unicode/plain.

### Notation
- **MPS**: state as a chain of tensors A_i, each carrying a physical index (dimension d) and two bond indices (dimension D).
- **Bond dimension D (χ)**: the link size; the accuracy/entanglement cap.
- **Canonical form**: a gauge where tensors are left- or right-isometries; the *mixed* canonical form keeps a single center tensor — the object VUMPS optimizes.
- **Transfer matrix**: the D²×D² map built from a tensor and its conjugate; its second eigenvalue sets the correlation length.
- **Unit cell**: for an infinite MPS, the finite set of tensors repeated forever (length L_cell).
- **Tangent space**: the space of first-order variations of a uniform MPS at fixed D; the energy gradient lives here, and its norm is **‖B‖**.

### Infinite / uniform MPS — the regime VUMPS lives in

A uniform (translation-invariant) MPS repeats one unit cell of tensors infinitely, representing the **thermodynamic limit directly**. Working in the mixed canonical form, the state is fixed by a left isometry A_L, a right isometry A_R, a center tensor A_C, and a bond matrix C (Eq.29 convention of 1701.07035). Three algorithms find the ground state:

- **VUMPS.** The energy is stationary when the tangent-space gradient vanishes. VUMPS solves two coupled **effective eigenvalue problems** — for the center tensor A_C and the bond matrix C against the Hamiltonian environments — then re-gauges to a consistent (A_L, A_R, A_C, C). Iterating drives the **tangent-space gradient norm ‖B‖ → 0** (the variational optimum). Because it optimizes the uniform state *directly* (not a finite cell extrapolated outward), it converges fastest and cleanest, including at criticality. It exploits no symmetry by default. ‖B‖ — paper Eq.34, the projected gradient — is the convergence diagnostic, computed by `calc_galerkin` (MPSKit) or `tangent_projector_test` (TeNPy).
- **IDMRG.** Run two-site DMRG on a growing chain and translate the converged center cell outward; the bulk tensor approaches the uniform fixed point. Reuses all DMRG machinery and MPO Hamiltonians, but reaches a given ‖B‖ in *more* iterations than VUMPS and can stall near criticality.
- **iTEBD.** Apply imaginary-time Trotter gates e^{−τh} to the infinite MPS and re-canonicalize by SVD truncating back to D; imaginary time projects onto the ground state. Simple, but carries Trotter error (τ→0 needed) and converges slowly near criticality.

### Finite MPS — DMRG and TEBD
- **DMRG**: sweep site-to-site, locally minimizing the energy by solving an effective eigenproblem on one or two sites, truncating the updated bond to D. Robust for gapped finite chains and cylinders; carries both finite-size and finite-D error.
- **TEBD**: split H into bond gates, apply Trotterized e^{−τH} (imaginary time → ground state; real time → dynamics), truncate to D after each layer.
- **TDVP**: project the (real or imaginary) time evolution onto the tangent space of fixed-D MPS; handles long-range / MPO Hamiltonians where TEBD's gate decomposition is awkward.

### The convergence diagnostic ‖B‖
For the variational (tangent-space) methods the right convergence signal is **not** the energy change but the **norm of the projected energy gradient ‖B‖** (Eq.34). It is the size of the best tangent-space improvement to the current state; ‖B‖→0 ⇔ a true variational fixed point. Energy can look settled while ‖B‖ is still large (a near-plateau that is not yet stationary), so stop on ‖B‖, report the energy. MPSKit: `calc_galerkin(below, H, above, envs)` per site; TeNPy: `tangent_projector_test(env_data)`. A per-site RMS over the cell gives one scalar.

## Verification

### Intermediate (mid-run)
- **Gradient / variance falling.** ‖B‖ (VUMPS/IDMRG) or the 2-site variance (DMRG) decreases monotonically toward the tolerance; a stall above tolerance = not converged (raise D or iterations, check the unit cell).
- **Energy monotone & flattening.** Energy per site decreases and asymptotes. For **iTEBD**, watch a plateau at *each* τ stage — and do not mistake a tiny per-step ΔE at small τ for convergence (it shrinks with τ regardless).
- **Correlation length finite.** From the transfer matrix's second eigenvalue; it should be finite and grow with D (diverging-with-D is the critical signature).

### Final verification + expert criticism
- **D-convergence.** Energy vs D monotone and asymptoting; for **gapless/critical**, do finite-entanglement scaling in D rather than claiming a converged value at one D.
- **Cross-method / exact agreement.** VUMPS, IDMRG, iTEBD agree on the energy (FIG.7c: ¼−ln2 for critical Heisenberg; ≈−1.401484 for the spin-1 Haldane chain). Disagreement at the same D flags a setup error.
- **Symmetry sector correct.** Total Sz / particle number of the result matches the intended sector (see `.knowledge/symmetry-cheatsheet.md`).

> **Criticize:** unit cell too small for the order (can't represent Néel on a 1-site cell) → wrong state silently; D too small read as converged (no D-series) → biased energy; **iTEBD false convergence** (small τ → tiny ΔE regardless of truncation — must refine τ *and* run each stage to its plateau); reading the energy before ‖B‖ has converged; for a wall-time benchmark, leaving JIT/warm-up/setup time in the clock or comparing stacks at different thread counts (see reproduce-paper *performance benchmark* rules); claiming a critical-system value at fixed D without finite-entanglement scaling.

## Citations

Rendered under `.knowledge/literature/mps-based-algorithm/`:

- `1701.07035_*.md` — Zauner-Stauber, Fishman, Verstraete et al., PRB **97**, 045145 (2018) — VUMPS; the primary source for the infinite-regime Details, the ‖B‖ stop criterion (Eq.34), the Eq.29 canonical convention, and the FIG.7 benchmark.

Foundational (pull with `/download-ref` if needed): White PRL 69 (1992), PRB 48 (1993) — DMRG; Vidal PRL 91 (2003), 93 (2004) — TEBD; McCulloch arXiv:0804.2509 (2008) — IDMRG; Haegeman et al. PRL 107 (2011), PRB 94 (2016) — tangent space / TDVP; Schollwöck Ann. Phys. 326 (2011) — MPS review. Tool setup lives in `/using-mpskit`, `/using-tenpy`, `/using-itensors`.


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

