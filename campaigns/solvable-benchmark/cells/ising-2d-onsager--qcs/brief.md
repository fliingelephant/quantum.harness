# CELL BRIEF — ising-2d-onsager × qcs

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `ising-2d-onsager` — oracle: `.knowledge/solvable/ising-2d-onsager/oracle.py` (card: `.knowledge/solvable/ising-2d-onsager/ORACLE.md`, embedded below)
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

## Deliverables — write into `campaigns/solvable-benchmark/cells/ising-2d-onsager--qcs/`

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

