# CELL BRIEF — hubbard-1d-lieb-wu × ltrg

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `hubbard-1d-lieb-wu` — oracle: `.knowledge/solvable/hubbard-1d-lieb-wu/oracle.py` (card: `.knowledge/solvable/hubbard-1d-lieb-wu/ORACLE.md`, embedded below)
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

## Deliverables — write into `campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--ltrg/`

`brief.md` is already there (this file). You produce: `choices.json`,
`result.json`, `worker-report.md`, `run.log`, all scripts, and a ladder plot.
Do NOT `git commit` — the orchestrator audits then commits. Schemas below are
binding; every number machine-parsable; `result.json.runs[]` must carry
timeline / pending_reason / monitor_events per R14.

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
   `skills/using-*/SKILL.md` from the repo; record every discretionary choice
   in `choices.json` with a card citation (file:line).
3. Implement the runnable script(s) following the card's code shape. Smoke-test
   the smallest instance first. Compare against `oracle.py` output — run it
   locally (`cd .knowledge/solvable && uv run python hubbard-1d-lieb-wu/oracle.py --help`).
4. Size ladder per R3: climb; each single run ≤ 100 core·h (R2); monitor per
   R14; stop only on budget geometry or evidenced hard wall; then write
   deliverables and stop.

## Campaign rules (binding, verbatim)

- **R2 budget** — one run ≤ 100 core·h: reject any submission whose
  cores × walltime request could exceed it; verify actuals via
  `sacct` `CPUTimeRaw`. Cell fuse: cumulative core·h (all runs + retries) ≥ 200
  → halt cell, record state. Smoke tests target the free `debug` partition if
  bootstrap confirmed it, else minimal i64m512u jobs.
- **R3 ladder** — climb until the next rung's projection exceeds 100 core·h or
  a hard wall: crash, OOM, or failure of the card's own convergence criteria
  after applying the card's own remedies. "Converged, stopping early" and any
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
- **R13 audit** — before accepting a cell: every `choices.json` entry cites a
  resolvable card file:line; scripts match the card's code shape; deviations
  complete; `result.json` parses and cross-checks against `sacct`. Fail → one
  redo with the audit findings appended to the brief → else `FAILED(audit)`.
- **R14 monitoring (worker-owned, per submission)** — never fire-and-forget.
  After every `sbatch` the worker must: (1) immediately check the queue
  (`harness_slurm.sh status <jobid>`) and classify any pending reason
  (Resources/Priority/PartitionTimeLimit/…); (2) confirm the PD→R transition
  within a settle window scaled to queue depth, re-checking periodically while
  pending; (3) once running, tail the job log over ssh until the first
  progress line appears (all generated scripts flush: `PYTHONUNBUFFERED`,
  `flush(stdout)`, progress every K steps per the card's `progress_every`
  guidance); (4) keep periodic checks through the run — interval scaled to
  expected runtime, ~10–50 checks total; (5) on stall (no new output over a
  full check interval AND no CPU accumulation per `sstat`/`sacct`), investigate
  over ssh, then either cancel-and-retry once as an infra failure (deviation
  entry) or record it as hard-wall evidence. Every queue event, transition,
  and stall lands in the run's `monitor_events`. Waiting blindly for job
  completion is an audit failure.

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


## Oracle card — .knowledge/solvable/hubbard-1d-lieb-wu/ORACLE.md

# 1D Hubbard chain (Lieb–Wu) — exact-solution oracle

Technique: T3 (Bethe ansatz / Yang–Baxter) · Tier: B (integrable) · Script: S

## Hamiltonian & conventions

$$ H = -t \sum_{i=1}^{N}\sum_{\sigma=\uparrow,\downarrow}\left( c^\dagger_{i\sigma} c_{i+1\,\sigma} + \text{h.c.} \right) + U \sum_{i=1}^{N} n_{i\uparrow} n_{i\downarrow}, \qquad \text{PBC} $$

Conventions: `t = 1` hopping (energy unit), `U > 0` on-site repulsion, half filling (`⟨n_i⟩ = 1`, `N_↑ = N_↓ = N/2`), nearest-neighbour bonds counted once. All quantities are thermodynamic-limit (`N → ∞`) unless a finite `N`/`L` is stated. See `.knowledge/conventions.md`.

Physics card: `.knowledge/models/hubbard/MODEL.md`. That card uses the **same** `H = -t Σ(c†c+h.c.) + U Σ n↑n↓` form and quotes the identical `U/t=4` benchmark `E/N ≈ -0.5737 t` and the same large-`U` mapping `E/N → 4 ln 2 · (-t²/U)`; both are reproduced here to `1e-8`. No convention translation is needed. The strong-coupling reduction hands off to the sibling card `susy-t-j` / `models/t-j` (`J = 4t²/U`).

## Solvability statement

T3 (Bethe ansatz): the one-dimensional Hubbard model is integrable by the nested Bethe ansatz — Lieb & Wu (1968) reduced the eigenvalue problem to a coupled set of equations for charge momenta `k_j` and spin rapidities `λ_α` [@LiebWu1968]. At half filling the ground-state charge distribution fills the whole Brillouin zone and the spin rapidities condense onto the real line; the coupled equations decouple by Fourier transform into a **single closed-form integral** for the energy per site,

$$ e_0(U) = -4\int_0^\infty d\omega\,\frac{J_0(\omega)\,J_1(\omega)}{\omega\,(1 + e^{\omega U/2})}, $$

with `J_0, J_1` Bessel functions (`t=1`). The Mott charge gap is a second Bessel integral (below). **Absence of a Mott transition:** the charge gap is nonzero for **every** `U > 0` — the metal exists only at `U = 0`, and the insulator opens immediately [@LiebWu1968; @Ovchinnikov1970]. **Not exact in closed form (Tier B, not A):** away from half filling, and for the full excitation spectrum / finite-`T` thermodynamics / correlation functions, one must solve the Lieb–Wu / thermodynamic-Bethe-ansatz equations state-by-state — integrable but not single closed forms; out of this card's scope.

## The Lieb–Wu story

The Hubbard interaction is not diagonal in the free-fermion basis, so unlike the spin chains (`heisenberg-xxx`, `xxz-chain`) the ansatz is **nested**: an outer Bethe ansatz in the charge sector (momenta `k_j`, one per electron) sits over an inner ansatz in the spin sector (rapidities `λ_α`, one per down-spin). Consistency under two-body scattering plus periodicity gives the **Lieb–Wu equations**, coupling `{k_j}` and `{λ_α}` through `\arctan` kernels. At half filling the ground state is the "all-real" solution: every `k_j` real and every `λ_α` real, with no `k`-`Λ` strings (bound complexes, which raise the energy). Taking `N → ∞` turns the sums into integrals over root densities that solve linear integral equations with Bessel-function kernels — and the energy integral collapses to the closed form above. The same machinery yields the charge (Mott) gap

$$ \Delta(U) = U - 4 + 8\int_0^\infty d\omega\,\frac{J_1(\omega)}{\omega\,(1 + e^{\omega U/2})}, $$

the difference between the energies to add and to remove one electron [@Ovchinnikov1970]. Two limits pin it: as `U → ∞` the integral vanishes and `Δ → U - 4` (the atomic gap minus the two bandwidths); as `U → 0⁺` it closes as the essential singularity `Δ ≈ (8/π)\sqrt{U}\,e^{-2\pi/U}` — nonzero for any `U > 0` but exponentially small, which is why the transition is "absent". In the strong-coupling limit charge freezes and the spins map to a Heisenberg antiferromagnet with `J = 4t²/U`; the energy per site `e_0 → -4\ln 2/U` is the Heisenberg value including the `-¼ n_i n_j` density term (see `susy-t-j`).

## Exact results

- Ground-state energy per site (half filling): `e_0(U) = -4∫_0^∞ dω\, J_0(ω)J_1(ω)/(ω(1+e^{ωU/2}))` [@LiebWu1968]
- Free-fermion point: `e_0(0) = -4/π ≈ -1.2732395` (two half-filled tight-binding bands) [@LiebWu1968]
- Mott charge gap: `Δ(U) = U - 4 + 8∫_0^∞ dω\, J_1(ω)/(ω(1+e^{ωU/2}))`; `Δ > 0 ∀ U>0`, `Δ(U→∞) → U-4`, `Δ(U→0⁺) → 0` (essential singularity) [@Ovchinnikov1970]
- Strong-coupling asymptote: `e_0(U) → -4\ln 2/U` (`J = 4t²/U` Heisenberg limit) [@LiebWu1968]
- `e_0(U)` is monotone increasing in `U` (repulsion raises the energy); the ground state is a spin singlet, gapless in the spin sector, gapped in the charge sector.

## Oracle script

`python oracle.py --U 4.0` → prints `e0_thermodynamic` (Lieb–Wu integral), `mott_gap` (`Δ(U)`), `e0_strong_coupling_asymptote` (`-4 ln2/U`), `e0_ed_per_site_L6` (finite-size ED cross-check). Importable: `compute(U=4.0)`; `e0(U)`, `e0_quad(U)`, `mott_gap(U)`, `hubbard_ed_energy(L, U)`.

The Lieb–Wu integrand decays only as `1/ω²` and oscillates as `\cos 2ω` at `U=0` (the `e^{ωU/2}` damping is absent), so a plain `quad` to `∞` loses accuracy there. `e0()` integrates over whole `\cos 2ω`-periods — per-period cancellation gives a `1/N²` partial-sum tail — and Richardson-extrapolates; this reaches `e_0(0) = -4/π` to `1e-13`. For `U > 0` the exponential tail makes a direct `quad` machine-exact, which the self-test uses as the independent second strategy (they agree to `1e-8`).

Self-test anchors: (1) **ground truth** — the two-species Jordan–Wigner ED at `U=0`, `L=6`, `N_↑=N_↓=3` equals the exact free-fermion energy `-8` (two half-filled PBC rings, `2×(-2-1-1)`) to `1e-10`; (2) `e0(0) = -4/π` to `1e-8` (period-segmented + Richardson); (3) the two quadrature strategies agree to `1e-8` for `U ∈ {1,4,8}`; (4) `e0(U)` monotone increasing; (5) strong-coupling ratio `e0(64)/(-4 ln2/64) → 1` within `5%`; (6) gap pins — `Δ(1) < 0.01`, `Δ(0.5) < 1e-3`, `Δ(64)/(64-4) → 1` within `2%`, `Δ` monotone increasing; (7) **ED bracket** — the `L=6` half-filled energy per site at `U=4` lies within a documented band below the thermodynamic `e_0(4)` (see below).

## The spinful Jordan–Wigner ED (ground truth, and its finite-size sign)

The `U=0` validation is a hard `1e-10` assert built on a specific construction: the spinful chain is a `2L`-site spinless Jordan–Wigner chain ordered `(0↑…(L-1)↑, 0↓…(L-1)↓)`. Each spin lives in its own length-`L` block, so intra-species hops telescope to the standard nearest-neighbour form and the number operators are string-free (the `U`-term is a plain product). The subtlety is the boundary bond: for the **odd** particle number `N_↑=3` the Jordan–Wigner ring reproduces exactly **periodic** free fermions — verified because the `(3,3)` sector energy at `U=0` is `-8` to machine precision, matching `2×` the sum of the three lowest single-particle energies of a 6-site tight-binding ring (`-2, -1, -1`).

At `U=4` the same ED gives `e_0^{L=6}/L = -0.611451`, which sits **below** the thermodynamic `e_0(4) = -0.573729` by `0.0377` (`≈ 6.6%`): the closed-shell 6-site ring over-binds. The self-test asserts a documented band `e_0(4) - 0.06 < e_0^{L=6}/L < e_0(4) + 0.005` (finite `L`, so no exact agreement is expected — this is a bracketing sanity check, not a benchmark). The sign — ED **below** the thermodynamic value — is the physically expected finite-size effect for a half-filled PBC ring.

## Benchmarks

`e_0 ≡ E/N` at half filling, thermodynamic limit, `t = 1`.

| Quantity | Params | Exact value | Source |
|---|---|---|---|
| `e0_thermodynamic` | `U=0` (free) | `-4/π ≈ -1.2732395` | [@LiebWu1968] |
| `e0_thermodynamic` | `U=4` | `-0.5737294` | [@LiebWu1968] |
| `e0_thermodynamic` | `U=8` | `-0.3275305` | [@LiebWu1968] |
| `mott_gap` | `U=4` | `1.2867270` | [@Ovchinnikov1970] |
| `mott_gap` | `U=8` | `4.6795171` | [@Ovchinnikov1970] |
| `e0_strong_coupling_asymptote` | `U→∞` | `-4 ln2/U` (ratio `e0/asymptote → 1`) | [@LiebWu1968] |

## Verification recipes

- To check a DMRG/ED/QMC ground-state energy at half filling: compare `e0(U)` from `oracle.py --U <U>` (exact thermodynamic value), tolerance set by the run's finite-size gap. Finite PBC energies sit **below** `e0(U)` and rise toward it as `L → ∞`; extrapolate in `1/L²`.
- To check a measured charge (Mott) gap: compare against `mott_gap(U)`. Anchor any Hubbard-chain code at `U=0` (`e0 = -4/π`) and in the strong-coupling limit (`e0 · U/(-4 ln2) → 1`, and the model should reduce to Heisenberg with `J = 4t²/U`).
- Cheap sanity checks: `e0(U)` must be monotone increasing in `U`; the charge gap must be positive for every `U > 0` (no Mott transition) and grow like `U - 4` at large `U`.

## Key reference

[@LiebWu1968] — Lieb & Wu, "Absence of Mott Transition in an Exact Solution of the Short-Range, One-Band Model in One Dimension", Phys. Rev. Lett. **20**, 1445 (1968): the nested-Bethe-ansatz solution giving the half-filling ground-state energy integral and establishing that the charge gap opens for every `U > 0`. The explicit Mott-gap integral is Ovchinnikov [@Ovchinnikov1970]. Rendered: bib stub — no PDF reachable (2026-07-14).

