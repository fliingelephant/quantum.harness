# CELL BRIEF — toric-code × qcs

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `toric-code` — oracle: `.knowledge/solvable/toric-code/oracle.py` (card: `.knowledge/solvable/toric-code/ORACLE.md`, embedded below)
- method: `qcs` — spec: `skills/method-qcs/SKILL.md` (embedded below)
- **Your method assignment is FIXED.** The campaign measures what `qcs`
  itself can achieve on this model. That another method is cheaper, more
  accurate, or recommended by the card for this regime is expected and
  irrelevant — cross-method comparison is the matrix's job, not yours. You
  succeed by faithfully running `qcs` to its limit, or by evidencing
  precisely where and how it fails (R4, R5).
- working dir: this repo checkout (campaign worktree). Cluster: hpc2, pre-configured —
  submit/monitor/fetch ONLY via `scripts/harness_slurm.sh` (reads the active profile;
  remote repo `/hpc2hdd/home/hzhou361/quantum.harness`, runs under
  `/hpc2hdd/home/hzhou361/harness-runs`). Partitions: default `i64m512u`;
  smoke tests on `debug` only if `campaigns/solvable-benchmark/bootstrap.json`
  says it exists.

## Deliverables — write into `campaigns/solvable-benchmark/cells/toric-code--qcs/`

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
   `cd .knowledge/solvable && uv run python toric-code/oracle.py --help`) — this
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

## Method card — skills/method-qcs/SKILL.md

---
name: method-qcs
description: Use when a quantum circuit simulation, VQE, TensorCircuit-NG, JAX backend, contraction path, statevector, MPS circuit, gradient, or circuit-performance reproduction needs method-level route and tool selection.
---

# Method QCS

Quantum circuit simulation is the differentiable-circuit and performance track. Use it to choose representation and software stack before tuning backend settings.

## Sources

- **Methodology reference** (reproduction-grade algorithm, parameters, validation, gap analysis): `references/qcs-methodology.md`
- Track README: `tracks/qcs/README.md`
- Interview notes: `docs/qcs/interview.html`
- Review notes: `docs/qcs/review.html`
- Challenge brief: `docs/qcs/backup.md`
- Tool skills: `/using-tensorcircuit-ng`, `/using-jax`

## Route

1. Choose representation first: tensor-network contraction, full statevector, or MPS circuit. This determines memory and whether the result is exact or approximate.
2. Recommend `/using-tensorcircuit-ng` for large/deep differentiable VQE, energy+gradient profiling, contraction tuning, batching, scan/checkpointing, and the QCS track benchmark.
3. Invoke `/using-jax` for backend, CPU/GPU, precision, device, and compile/warm-runtime setup.
4. If the paper requires Qiskit, PennyLane, Yao, cuQuantum, or quimb specifically, offer official code / web search or a new tool skill instead of silently forcing TensorCircuit-NG.
5. Keep compile time, path-search time, warm runtime, and optimizer-loop time separate in any proposal or report.

## Tool Handoff

Invoke `/using-tensorcircuit-ng` after the route is chosen. `/using-tensorcircuit-ng` owns representation-specific parameters, contraction/path settings, observable format, gradients, validation, and time estimate. Invoke `/using-jax` for backend setup.

## Details

Classical simulation of quantum circuits, including variational circuit optimization (VQE) and general circuit contraction. In this harness, the default route uses TensorCircuit-NG on a JAX backend with automatic differentiation, JIT compilation, and tensor-network contraction controls. It is not a hardware-execution workflow.

This card is generic methodology. Paper-specific benchmarks, hardware layouts, and figure protocols belong in `/reproduce-paper` protocols or run specs, not here.

### Scope

Use this card for:

- Parameterized circuit ansatz construction.
- Hamiltonian expectation values from dense, sparse, Pauli-sum, or MPO-like representations.
- Reverse-mode gradients through circuit contractions.
- JIT-compiled value-and-gradient kernels.
- Runtime, compile-time, and peak-memory profiling of differentiable VQE steps.
- Contraction-path, slicing, batching, scan, checkpointing, and precision studies.

Do not use this card for:

- Hardware execution, cloud submission, readout mitigation, or QPU calibration.
- QAOA or generic quantum algorithms unless they are treated as VQE-like variational energy minimization.
- TensorCircuit-NG paper-specific benchmark reproduction.
- General quantum-circuit simulation without a variational energy / differentiable objective.

### Notation

- `theta`: variational parameters.
- Ansatz: parameterized circuit preparing `|psi(theta)>`.
- `H`: Hamiltonian represented as Pauli terms, sparse matrix, dense matrix, or tensor-network operator.
- Forward pass: compute `E(theta)`.
- Backward pass: compute `grad_theta E(theta)` by reverse-mode AD.
- JIT compile time: first traced/compiled execution cost.
- Steady runtime: execution time after compilation/cache warmup.
- Peak memory: maximum device or host memory during forward/backward execution.
- Contractor: tensor-network contraction path and execution strategy.

### Pitfalls

- **Dense Hamiltonian blowup**: prefer sparse, Pauli-sum, or MPO-like representations when a dense matrix would dominate memory. The representation choice is part of the method, not only a runtime tweak.

### Verification

- **Small-system ED check**: compare VQE energy to ED for the same Hamiltonian and boundary condition.
- **Gradient check**: finite-difference a small parameter subset and compare with AD gradients.
- **Energy bound**: VQE energy should not fall below the exact ground-state energy for a Hermitian Hamiltonian.
- **Seed/depth stability**: run multiple seeds and a depth sweep before claiming ansatz convergence.

### Citations

- `.knowledge/literature/quantum-circuit-simulation/tensorcircuit-tensorcircuit-ng.md` - official TensorCircuit-NG repository and documentation entry.
- `.knowledge/literature/quantum-circuit-simulation/2602.14167_tensorcircuit-ng-a-universal-composable-and-scalable-platfor.md` - TensorCircuit-NG software reference.
- `.knowledge/literature/quantum-circuit-simulation/2205.10091_tensorcircuit-a-quantum-software-framework-for-the-nisq-era.md` - TensorCircuit software and differentiable-circuit reference.
- `.knowledge/literature/quantum-circuit-simulation/2002.01935_hyper-optimized-tensor-network-contraction.md` - cotengra contraction-path reference.


## Oracle card — .knowledge/solvable/toric-code/ORACLE.md

# Toric code — exact-solution oracle

Technique: T4 (commuting-projector / stabilizer) · Tier: A (closed-form, exact) · Script: S

## Hamiltonian & conventions

$$ H = -\sum_v A_v \;-\; \sum_p B_p, \qquad A_v=\prod_{i\in v}\sigma^x_i,\quad B_p=\prod_{i\in p}\sigma^z_i $$

on an `L×L` square-lattice **torus** (PBC×PBC). Spin-1/2 qubits live on the **edges** (`n = 2L²` qubits); the star `A_v` is the product of `σ^x` over the four edges meeting at vertex `v`, the plaquette `B_p` the product of `σ^z` over the four edges bounding face `p`. Any two stabilizers share `0` or `2` edges, so all `A_v`, `B_p` mutually commute; coupling set to the energy unit (`J = 1`). Edges are indexed `(site, direction)` — `edge_index(x,y,d) = 2(yL+x)+d`, `d = 0` horizontal / `d = 1` vertical — so at `L = 2` each vertex still touches four **distinct** edges (no degenerate stars). See `.knowledge/conventions.md`.

Physics card: `.knowledge/models/toric-code/MODEL.md`. That card writes the **identical** Hamiltonian with the same Pauli convention, qubits-on-edges layout, and torus geometry. **Conventions match**; no translation needed. This oracle card adds the explicit `(site,direction)` edge indexing and the finite-`L` stabilizer-rank computation the model card leaves implicit.

## Solvability statement

T4: the toric code is a **commuting-projector stabilizer Hamiltonian**. The ground space is the simultaneous `+1` eigenspace of every `A_v` and `B_p`, and the **entire spectrum** is enumerated by counting violated stabilizers: `E = -N_s + 2\,(\#\text{violated})`, where `N_s = 2L²` is the number of stabilizer terms. Everything reported — the torus ground-state degeneracy `gsd` and the excitation gap `gap_pair` — is **exact** for every `L`; there is no approximation anywhere. **Not exact:** nothing about this model is approximate. Exact content deliberately **out of this card's scope** (all still exact from the same stabilizer structure, just not implemented in `oracle.py`): the anyon braiding data, the topological entanglement entropy `γ = ln 2`, the Wilson/'t Hooft loop logical operators and their algebra, and planar-boundary code distances. The `gsd` is obtained from an exact GF(2) rank (`_lib.gf2.stabilizer_gsd_log2`, which also asserts pairwise commutation), not from a numerical eigensolver.

## Exact results

- **Full spectrum**: `E = -N_s + 2\,(\#\text{violated stabilizers})`, `N_s = 2L²` [@Kitaev2003]
- **Ground-state degeneracy**: `GSD = 2^{2g}` on a genus-`g` surface; on the torus (`g = 1`) `GSD = 4`, size-independent. By generator counting `\log_2 GSD = n - \mathrm{rank}` with `n = 2L²` qubits and `2L²` stabilizers whose rank is `2L² - 2` — the two dependencies `\prod_v A_v = \prod_p B_p = \mathbb{1}` — giving `\log_2 GSD = 2` [@Kitaev2003]
- **Excitation gap** (`J = 1`): the cheapest excitation is a **pair** of like anyons. A single `A_v` (or `B_p`) cannot be violated in isolation because `\prod_v A_v = \mathbb{1}` forces the number of violated stars (and of violated plaquettes) to be **even**; creating the minimal pair violates two stabilizers, `ΔE = 2·2 = 4`. So `gap_pair = 4` on the torus [@Kitaev2003]
- **Anyon content**: `1, e` (violated `A_v`), `m` (violated `B_p`), `ε = e×m`; `e` and `m` are mutual semions (braiding phase `−1`) [@Kitaev2003]

## Oracle script

`python oracle.py --L 3` → prints `gsd`, `gap_pair`, `n_qubits`. Importable: `compute(L=3)`; helpers `edge_index`, `star_edges`, `plaquette_edges`, `stabilizer_rows(L)` (binary symplectic `(x|z)` rows), `_ed_hamiltonian(L)` (sparse `-ΣA-ΣB` for small-`L` ED).
Self-test anchors: (1) `gsd == 4` and `n_qubits == 2L²` for `L ∈ {2,3,4}` (size-independent torus degeneracy, from the GF(2) rank); (2) ED cross-check at `L = 2` (8 qubits, dim 256) — `ed.ground_states == 4` and `ed.gap == 4.0` to `1e-10`, confirming both the four-fold ground space and the pair gap directly from `-ΣA_v-ΣB_p`.

## Benchmarks

| Quantity | Params | Exact value | Source |
|---|---|---|---|
| `gsd` | torus, any `L` | `4` (`= 2^{2g}`, `g=1`) | [@Kitaev2003] |
| `gap_pair` | torus, `J = 1` | `4` (minimal anyon pair, `ΔE = 4`) | [@Kitaev2003] |
| `n_qubits` | `L×L` torus | `2L²` | — |

## Verification recipes

- To check an ED / DMRG run on the `L×L` toric code: compare `gsd` from `oracle.py --L <L>` (exact integer `4` on the torus) and confirm the lowest gap equals `4` at `J = 1` (a single anyon is forbidden by the product constraint — the first excited state is a two-anyon pair).
- To validate a topological-order toolkit: use `GSD = 4` on the torus and `γ = ln 2` (TEE, from the model card) as the canonical Z₂ anchors.

## Key reference

[@Kitaev2003] — Kitaev, "Fault-tolerant quantum computation by anyons", Ann. Phys. **303**, 2 (2003): the founding paper introducing the toric code, the stabilizer/commuting-projector construction, topological degeneracy `2^{2g}` on surfaces, the Abelian `e`/`m` anyons and their mutual `−1` braiding, and fault-tolerant computation by braiding — the exact structure whose GSD and gap this card reproduces. Rendered: ./quant-ph-9707021_fault-tolerant-quantum-computation-by-anyons.md.

