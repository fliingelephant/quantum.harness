# CELL BRIEF — ising-2d-onsager × ltrg

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `ising-2d-onsager` — oracle: `.knowledge/solvable/ising-2d-onsager/oracle.py` (card: `.knowledge/solvable/ising-2d-onsager/ORACLE.md`, embedded below)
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

## Deliverables — write into `campaigns/solvable-benchmark/cells/ising-2d-onsager--ltrg/`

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
   locally (`cd .knowledge/solvable && uv run python ising-2d-onsager/oracle.py --help`).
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


## Oracle card — .knowledge/solvable/ising-2d-onsager/ORACLE.md

# 2D square-lattice Ising model (Onsager) — exact-solution oracle

Technique: T2 (2D classical / transfer matrix) · Tier: A (closed-form, exact) · Script: S

## Hamiltonian & conventions

$$ H(\{s\}) = -J \sum_{\langle ij\rangle} s_i s_j, \qquad s_i = \pm 1, \quad \text{square lattice, PBC (torus)} $$

This is a **classical statistical model** — the first in the catalog — so the setup is a Boltzmann ensemble, not an operator spectrum:

- Configurations: each site carries a classical spin $s_i \in \{+1, -1\}$; a configuration is one assignment $\{s\}$ of all $mn$ spins. There are $2^{mn}$ of them.
- Partition function: $Z = \sum_{\{s\}} e^{-\beta H(\{s\})}$, the sum running over all configurations.
- Units: $J = 1$ (ferromagnetic Ising coupling), $k_B = 1$, so $\beta = 1/T$ and $K \equiv \beta J = 1/T$ is the dimensionless coupling. The sum $\langle ij\rangle$ is over nearest-neighbour bonds, each counted once.
- Free energy per site $f = -T (\ln Z)/N$; internal energy per site $u = -\partial_\beta (\ln Z)/N = f - T\,\partial_T f$; spontaneous magnetization $m = \lim_{h\to 0^+}\langle s_i\rangle$.

See `.knowledge/conventions.md` for the shared sign/units conventions. There is no model-zoo card for the classical 2D Ising model; the closest physics card is the quantum `transverse-field-ising` (`.knowledge/models/transverse-field-ising/MODEL.md`), linked by the transfer-matrix mapping described under Solvability.

## Solvability statement

T2 (2D classical / transfer matrix): the model is solved by diagonalizing the row-to-row transfer matrix. Onsager (1944) obtained the thermodynamic-limit free energy; Kaufman (1949) recast the transfer matrix as a product of anticommuting spinor rotations, giving the **exact partition function of any finite $m\times n$ torus** as a sum of four products over Bogoliubov angles $\gamma_r$. Exactly known and implemented here: the critical temperature, the thermodynamic-limit free energy (double integral), internal energy (elliptic-$K$ closed form), the spontaneous magnetization **for $T<T_c$** (Yang 1952), and the finite-torus $\ln Z$ (Kaufman). **Not exact:** nothing — everything about this model is exact. Some exact quantities are simply not implemented in `oracle.py` (out of this card's scope): the two-spin correlation functions $\langle s_0 s_r\rangle$ (exactly known as Toeplitz determinants — the diagonal correlator is a closed Toeplitz form) and the finite-torus magnetization. The magnetization formula below is a genuine closed form **valid only in the ordered phase $T<T_c$**; it does not describe $T\ge T_c$ (where $m=0$ identically) and is not an approximation to anything above $T_c$.

## Exact results

- Critical temperature (Kramers–Wannier self-dual point $\sinh 2K_c = 1$): $T_c = \dfrac{2J}{\ln(1+\sqrt 2)} \approx 2.269185$ [@Onsager1944]
- Free energy per site (thermodynamic limit): $-\beta f = \dfrac{\ln Z}{N} = \ln 2 + \dfrac{1}{8\pi^2}\displaystyle\int_0^{2\pi}\!\!\int_0^{2\pi} \ln\!\big[\cosh^2 2K - \sinh 2K(\cos\theta_1 + \cos\theta_2)\big]\,d\theta_1 d\theta_2$ [@Onsager1944]
- Internal energy per site: $u = -J\coth 2K\left[1 + \dfrac{2}{\pi}(2\tanh^2 2K - 1)\,\mathbf{K}(\kappa)\right]$, $\kappa = \dfrac{2\sinh 2K}{\cosh^2 2K}$, $\mathbf{K}$ the complete elliptic integral of the first kind. At $T_c$ the prefactor $2\tanh^2 2K_c - 1 = 0$ cancels the log-divergent $\mathbf{K}(1)$, giving the exact value $u(T_c) = -\sqrt 2\,J$ [@Onsager1944]
- Spontaneous magnetization (**$T<T_c$ only**): $m(T) = \left(1 - \sinh^{-4}(2J/T)\right)^{1/8}$; $m = 0$ for $T\ge T_c$. Critical exponent $\beta = 1/8$ [@Onsager1944]
- Finite $m\times n$ torus (Kaufman): $Z = \tfrac12 (2\sinh 2K)^{mn/2}(Z_1+Z_2+Z_3+Z_4)$ with $Z_1,Z_2 = \prod_{r=0}^{n-1} 2\{\cosh,\sinh\}(\tfrac m2 \gamma_{2r+1})$ and $Z_3,Z_4 = \prod_{r=0}^{n-1} 2\{\cosh,\sinh\}(\tfrac m2\gamma_{2r})$, where $\cosh\gamma_\ell = \cosh 2K\coth 2K - \cos(\pi\ell/n)$ and the $\ell=0$ branch takes the signed $\gamma_0 = 2K + \ln\tanh K$ [@Kaufman1949]

## Quantum connection

The 2D classical Ising model maps to the 1D quantum transverse-field Ising chain: the row-to-row transfer matrix $\hat T$ is, in the anisotropic (Hamiltonian) limit, $\hat T \approx e^{-\tau H_{\rm TFIM}}$, so a $(1{+}1)$-dimensional path integral of the quantum chain reproduces the 2D classical partition function. The classical inverse temperature $\beta$ and the quantum transverse field $\Gamma$ trade places under this Wick rotation, and the free-fermion (Jordan–Wigner) diagonalization of the quantum chain is precisely Kaufman's spinor analysis of the transfer matrix (see the `tfim-chain` card and `.knowledge/models/transverse-field-ising/MODEL.md`). The self-duality that fixes $T_c$ is Kramers–Wannier duality: it maps the high-$T$ and low-$T$ expansions onto each other with $\sinh 2K \leftrightarrow 1/\sinh 2K$, so the critical point is the fixed point $\sinh 2K_c = 1$, i.e. $T_c = 2J/\ln(1+\sqrt 2)$ — an exact determination of $T_c$ that needs no solution of the model, only its duality.

## Oracle script

`python oracle.py --T 2.0 --L 4` → prints `tc`, `free_energy`, `magnetization`, `internal_energy`, `logZ_finite` (natural log of the exact $L\times L$-torus partition function at $\beta=1/T$). Importable: `compute(T=2.0, L=4)`; individual functions `tc()`, `free_energy(T)`, `internal_energy(T)`, `magnetization(T)`, `partition_function_finite(m, n, beta)` (returns $\ln Z$, log-space to avoid overflow).

Self-test anchors: (1) `tc()` matches the closed form to `1e-12`; (2) **ground truth** — `partition_function_finite` equals brute-force enumeration over all $2^{mn}$ configurations for $(m,n)\in\{(3,3),(4,4)\}$ at $\beta\in\{0.2, 0.4406868, 1.0\}$ plus the asymmetric torus $(3,4)$ at $\beta=0.4406868$ (exercising the $m/n$ role assignment), relative tol `1e-10` (log-space); (3) `internal_energy(Tc) == -√2` to `1e-10`; (4) free-energy consistency — the numerical $T$-derivative of `free_energy` reproduces `internal_energy` at `T=3.0` via $u = f - T\,\partial_T f$ within `1e-6` (independent path: double integral vs elliptic closed form); plus the magnetization regime guard ($m=0$ at $1.01\,T_c$, $m(2.0)=0.9113$).

## Benchmarks

| Quantity | Params | Exact value | Source |
|---|---|---|---|
| `tc` | $J=1$ | $2/\ln(1+\sqrt2) \approx 2.2691853$ | [@Onsager1944] |
| `internal_energy` | $T=T_c$ | $-\sqrt2 \approx -1.4142136$ (per site, $J=1$) | [@Onsager1944] |
| `magnetization` | $T=2$, $J=1$ | $(1-\sinh^{-4}1)^{1/8} = 0.9113194$ | [@Onsager1944] |

## Verification recipes

- To check a classical Monte Carlo run (Metropolis / Wolff) of the 2D Ising model: compare its measured internal energy per site $u(T)$ against `internal_energy(T)` and its magnetization $|m|(T)$ against `magnetization(T)` (the latter only for $T<T_c$, and only in the large-$L$ / low-autocorrelation limit), tolerance set by the MC error bars.
- To check a finite $L\times L$ code (exact transfer matrix, tensor network, or small-lattice enumeration): compare $\ln Z$ against `oracle.py --T <T> --L <L>` field `logZ_finite`, tolerance `1e-8` (exact).
- To check a claimed $T_c$ from a finite-size-scaling crossing: compare against `tc()`.

## Key reference

[@Onsager1944] — Onsager's exact solution of the 2D Ising model, the source of $T_c$, the free energy, the internal energy, and (via the same transfer-matrix machinery, completed by [@Kaufman1949]) the finite-torus partition function. Rendered: bib stub — no PDF reachable (2026-07-14).

