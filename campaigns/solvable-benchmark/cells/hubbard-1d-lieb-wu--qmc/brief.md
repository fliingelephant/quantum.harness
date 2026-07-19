# CELL BRIEF — hubbard-1d-lieb-wu × qmc

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `hubbard-1d-lieb-wu` — oracle: `.knowledge/solvable/hubbard-1d-lieb-wu/oracle.py` (card: `.knowledge/solvable/hubbard-1d-lieb-wu/ORACLE.md`, embedded below)
- method: `qmc` — spec: `skills/method-qmc/SKILL.md` (embedded below)
- **Your method assignment is FIXED.** The campaign measures what `qmc`
  itself can achieve on this model. That another method is cheaper, more
  accurate, or recommended by the card for this regime is expected and
  irrelevant — cross-method comparison is the matrix's job, not yours. You
  succeed by faithfully running `qmc` to its limit, or by evidencing
  precisely where and how it fails (R4, R5).
- working dir: this repo checkout (campaign worktree). Cluster: hpc2, pre-configured —
  submit/monitor/fetch ONLY via `scripts/harness_slurm.sh` (reads the active profile;
  remote repo `/hpc2hdd/home/hzhou361/quantum.harness`, runs under
  `/hpc2hdd/home/hzhou361/harness-runs`). Partitions: default `i64m512u`;
  smoke tests on `debug` only if `campaigns/solvable-benchmark/bootstrap.json`
  says it exists.

## Deliverables — write into `campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--qmc/`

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

## Method card — skills/method-qmc/SKILL.md

---
name: method-qmc
description: Use when a quantum Monte Carlo (QMC) reproduction needs method-level route and tool selection — stochastic series expansion (SSE) for sign-free spin/boson finite-temperature targets, constrained-path / phaseless auxiliary-field QMC (CPMC/AFQMC) for fermionic Hubbard ground states, or fixed-node diffusion Monte Carlo (DMC) for plane-wave solids using Quantum ESPRESSO orbitals. Triggers include "QMC", "SSE", "stochastic series expansion", "finite-temperature susceptibility", "sign problem", "AFQMC", "CPMC", "constrained path", "Hubbard ground state by Monte Carlo", "DMC", "diffusion Monte Carlo", "QMCPACK", "Slater-Jastrow", "twist averaging", "fixed-node".
---

# Method QMC

QMC is the stochastic-sampling method class. This card owns method selection (step 1), software routing (step 2), and method-level setup (step 3, method side). Method internals are in `## Details`; software parameter *values* live in the tool skills; paper- and model-specific facts live in `/reproduce-paper` and `.knowledge/models/`.

Three routes:

- **SSE** — stochastic series expansion for sign-problem-free spin/bosonic lattices, finite-temperature curves (and ground states via large β).
- **CPMC/AFQMC** — constrained-path / phaseless auxiliary-field QMC for interacting fermions. The survey covers both the **zero-temperature** (ground-state projection) and **finite-temperature** (grand-canonical) forms; the harness route — the official CPMC-Lab package — implements the ground-state form for repulsive Hubbard-type models.
- **DMC** — real-space fixed-node diffusion Monte Carlo for plane-wave solids, using Quantum ESPRESSO orbitals for a Slater-Jastrow trial wavefunction with twist averaging. Handled as a self-contained pipeline in the **DMC route** section below (tool skills `/using-quantum-espresso` + `/using-qmcpack`).

## Sources

- **Methodology reference** (reproduction-grade algorithm, parameters, validation, gap analysis): `references/qmc-methodology.md`
- Track README: `tracks/qmc/README.md`
- Tool skills: `/using-sse` (SSE route), `/using-cpmc-lab` (CPMC/AFQMC route)
- Tool skills (DMC route): `/using-quantum-espresso` (QE orbital generation) and `/using-qmcpack` (Slater-Jastrow VMC/DMC)
- Survey (primary, AFQMC): Zhang, *Auxiliary-Field Quantum Monte Carlo at Zero- and Finite-Temperature* (2019) `.knowledge/literature/quantum-monte-carlo/zhang_2019_auxiliary-field-quantum-monte-carlo.md` — the methodology reference for the CPMC/AFQMC route.
- Reproduction target + CP algorithm details: Nguyen, Shi, Xu, Zhang, *CPMC-Lab* (2014) `.knowledge/literature/quantum-monte-carlo/1407.7967_cpmc-lab-a-matlab-package-for-constrained-path-monte-carlo-c.md`.
- SSE methodology: Sandvik, *Computational Studies of Quantum Spin Systems* (2010); QMC textbook: Becca & Sorella (2017).
- Software landscape (step 2): ipie (`github.com/JoonhoLee-Group/ipie`), QMCPACK AFQMC module, ALF, SmoQyDQMC.jl.

## Select method — step 1

### Suited for

- **CPMC/AFQMC:** ground states (and, in the grand-canonical form, finite temperature) of interacting many-fermion systems with two-body interactions — in any one-particle basis (lattice sites, plane waves, Gaussians), spanning correlated-electron models, cold Fermi gases, solids, and quantum chemistry. The constraint restores low-polynomial (~cube-of-size) scaling, exact only if the trial wavefunction is exact; production AFQMC routinely treats O(1000) electrons at accuracy comparable to CCSD(T) near equilibrium. **In this harness the only AFQMC tool is CPMC-Lab — single-band repulsive Hubbard ground state**; broader targets need a production code (route out).
- **SSE:** sign-problem-free spin and bosonic lattice models in a fixed basis — finite-temperature observables (susceptibility, magnetization, structure factor, stiffness, energy, Binder ratios), and ground states by taking β large.
- Sizes reached: CPMC-Lab demonstrates 1D chains up to 128 sites (65↑/63↓) and 2D up to 4×4 (5↑5↓, 7↑7↓), any filling; thermodynamic limit via a size series + twist averaging. SSE scales to ~10³ sign-free spins.

### Route elsewhere when

- Frustrated or fermionic model with an **uncontrolled** sign problem outside a supported package route → official code / web search / another track.
- Real-time dynamics, generic unconstrained determinant QMC, or continuous-time impurity QMC → out of scope for this card.
- A 1D / quasi-1D ground state → `/method-mps` (DMRG) is usually cheaper and near-exact.

### Options & trade-offs

| Route / method | Good at | Weak at | Typical size |
|---|---|---|---|
| SSE (this card) | sign-free spin/boson, finite-T, large sizes | fermions, frustration (sign problem) | 10²–10³ spins |
| CPMC/AFQMC (this card) | 2D fermion ground states, no area-law bias | constraint bias; non-commuting observables need back-propagation | 10s–100+ sites |
| DMRG (`/method-mps`) | 1D/quasi-1D ground states, near-exact | 2D area-law cost | wide cylinders |
| ED (`/method-ed`) | exact, any observable, the cross-check | exponential in size | ~tens of sites |
| free-projection QMC | unbiased | variance grows exponentially (sign problem) | small / short |

## Select software — step 2

### Tools — the route, the maintained SOTA, and a cross-check

- **SSE route:** StochasticSeriesExpansion.jl on Carlo.jl (Julia) — the harness default for sign-free spin/boson SSE.
- **CPMC/AFQMC — harness tool:** the official **CPMC-Lab** MATLAB package — pedagogical, frozen since 2014, single-band-Hubbard ground-state constrained-path. Easy to read and run, not production-scale. Tool specifics live in `/using-cpmc-lab`.
- **CPMC/AFQMC — maintained production SOTA (not in the harness; route out / install on demand):**
  - **ipie** (Apache-2.0; Python + C/C++; active through 2026; `github.com/JoonhoLee-Group/ipie`) — the leading phaseless AFQMC code: ground-state and finite-T, lattice **and** ab-initio (PySCF interface), single/multi-determinant and selected-CI trials, back-propagation, GPU + MPI. Best general-purpose choice once CPMC-Lab is outgrown.
  - **QMCPACK AFQMC module** (open / NCSA-style; C++; v4.2.0, 2026) — mature ph-AFQMC, ab-initio focused, NOMSD/PHMSD trials, back-propagated RDM observables, PySCF front end, leadership-HPC scale; GPU for single-determinant trials.
  - PAUXY is deprecated → use ipie.
- **Independent cross-check (different method, not constrained-path):** unconstrained finite-T determinant QMC — **ALF** (Fortran, lattice) or **SmoQyDQMC.jl** (Julia, very active) — numerically exact but sign-problem-limited; cross-validate, don't substitute.

### Features to confirm

- SSE: thermalization, sweeps, chains, bins, β/temperature grid, autocorrelation/binning diagnostics, MPI — owned by `/using-sse`.
- CPMC-Lab: signature, parameters, `.mat` outputs, install/run mechanics — all owned by `/using-cpmc-lab`.

### Options & trade-offs

| Tool | Maintained | Lang | CP / ph | T=0 / T>0 | Lattice / ab-initio | GPU | Use when |
|---|---|---|---|---|---|---|---|
| CPMC-Lab (harness) | frozen 2014 | MATLAB | constrained-path | T=0 | Hubbard | no | learning / small Hubbard ground states |
| ipie | yes (2026) | Python+C/C++ | phaseless (+ free-proj) | both | both | yes | production AFQMC, ab-initio, GPU |
| QMCPACK AFQMC | yes (2026) | C++ | phaseless | T=0 | mainly ab-initio | partial | ab-initio at HPC scale |
| ALF / SmoQyDQMC.jl | yes (2026) | Fortran / Julia | unconstrained DQMC | T>0 | lattice | no | finite-T lattice cross-check (sign-limited) |

The SSE route uses StochasticSeriesExpansion.jl / Carlo.jl (Julia; native, MPI-parallel).

### Efficiency & parallelism

Cost is ~O(N³) per propagation step (N = sites/basis) × walkers × steps, memory ~O(N²) per walker; AFQMC is *embarrassingly parallel* over walkers and over independent points (twists, sizes, Δτ). What each tool does with that:

| Tool | Parallelism | Reach |
|---|---|---|
| CPMC-Lab (harness) | single-core MATLAB — no MPI/GPU/threading; parallel only by farming independent runs as array jobs (`/using-slurm`) | ~100 sites locally (≈32 min @ 4×4 5↑5↓, ≈460 min @ 128×1) |
| ipie | MPI + GPU (batched propagation / force bias) | O(1000) electrons on GPU clusters |
| QMCPACK AFQMC | MPI + GPU (single-determinant trials) | leadership-HPC scale |
| ALF / SmoQyDQMC.jl | MPI, lattice DQMC | finite-T lattice; sign-limited |

### Handoff

- Invoke **`/using-sse`** once an SSE route is chosen — it owns thermalization, sweeps, chains, bins, the β grid, autocorrelation/binning diagnostics, MPI, and time estimate. The sign criterion stays in this card's *Verification*.
- Invoke **`/using-cpmc-lab`** once a CPMC/AFQMC route is chosen — it owns MATLAB setup, package install/discovery, the `CPMC_Lab` signature, `.mat` output extraction, and package-level timing.
- This card owns the method-level *why* (route choice, sign-problem control, Trotter/constraint bias); the tool skills own software parameter values; the model/paper skills own scientific values.

## Method setup — step 3 (method side)

Conceptual knobs and the tricks behind them — for each, the **intuition for choosing it** and how it moves the result; these have no one-size default, so the trick *is* the guidance. Concrete software values live in `/using-sse` and `/using-cpmc-lab`.

**CPMC/AFQMC** — method-level knobs (concrete CPMC-Lab parameter names, starting points, and convergence values live in `/using-cpmc-lab`):

| Knob (method-level) | Controls | Trick / how it affects results |
|---|---|---|
| Imaginary-time step | Trotter discretization | error ∝ step²; extrapolate step→0. The constraint also carries a small finite-step error |
| Population control | walker-weight stability | stops weight blow-up but biases the result when total weight is modified — a bias/variance trade; extrapolate or carry a weight-history correction |
| Importance sampling / force bias | sampling efficiency | shift the field distribution by the optimal force bias (∝ √step) to minimize weight fluctuation; for complex fields this is the phaseless force bias |
| Trial wavefunction + constraint | the CP / phaseless bias | set by trial quality; lower it via mean-field background subtraction, symmetry restoration, or multi-determinant / symmetry-projected trials |
| Boundary / twist averaging | finite-size error | PBC has large shell effects; twist-average (TABC) to reach the thermodynamic limit faster; keep size × #twists ≈ const |
| Estimator (mixed vs back-propagated) | observable accuracy | mixed is exact for the energy, biased for non-commuting observables → back-propagation for pure estimates |
| Constraint release / self-consistency | systematic bias removal | free-projection to gauge/remove CP bias, or feed the AFQMC density matrix back as a self-consistent constraint |

**SSE**: β = 1/T grid (a ground-state claim needs a β sweep, not one low-T point); thermalization sweeps (drop early bins); bin size (raise near criticality where autocorrelation grows); sweeps/chains (error bars); MPI chain count.

## DMC route (VMC/DMC for plane-wave solids)

Software-stack skill for using **QMCPACK DMC with Quantum ESPRESSO orbitals** to
study periodic solids. It owns the package-level run mechanics: generate
plane-wave orbitals with Quantum ESPRESSO, convert them with `pw2qmcpack.x`,
build QMCPACK XML inputs, optimize the Jastrow, run fixed-node DMC, and
summarize twist-averaged energies with defensible uncertainty and convergence
caveats.

### Operating principle

**Pseudopotential-consistent, twist-first, stage-gated.**

- **Pseudopotential-consistent** - use a norm-conserving QE UPF and the matching
  QMCPACK XML pseudopotential from the same source. Do not mix a convenient QE
  ultrasoft/PAW potential with a different QMC pseudopotential.
- **Twist-first** - choose the QMC supercell and twist grid before generating
  QE NSCF orbitals. A dense QE k grid is not a substitute for a QMC twist plan.
- **Stage-gated** - prove each stage with a tiny smoke before expanding: QE
  SCF/NSCF, `pw2qmcpack`, one QMCPACK twist, all twists, then production DMC.

### The workflow spine

Use this sequence unless the active project convention gives a validated reason
to deviate:

```text
choose structure, supercell, twist grid, and pseudopotential pair
pw.x scf                    # charge density
pw.x nscf                   # exact full twist grid, nosym/noinv
pw2qmcpack.x                # writes ESHDF under QE outdir
build QMCPACK XML           # Slater determinant + Jastrow + Hamiltonian
tiny VMC smoke              # one twist, short blocks
Jastrow optimization        # linear method loops
final VMC / SJ statistics   # fixed optimized Jastrow
DMC                         # fixed-node, timestep/warmup/replica plan
twist average and compare   # size-matched structures only
```

-> per-stage input files, exact invocation, and run-directory layout in using-qmcpack and using-quantum-espresso

Pipeline orchestration: run the QE-stage script `using-quantum-espresso/references/qmcpack-orbitals/run_qe_orbitals.template.sh` to generate the trial orbitals, then the QMCPACK-stage script `using-qmcpack/references/run_qmcpack_dmc.template.sh`.

### Method setup (judgment on the knobs)

#### Generate QE orbitals

-> QE SCF / NSCF / pw2qmcpack conversion mechanics passages in using-quantum-espresso (twist-first judgment is in Operating principle above)

#### Prepare QMCPACK XML (method judgment)

Required consistency checks:

- `twistnum` matches the per-file twist index.
- Electron group sizes match the valence electron count implied by the QMC
  pseudopotentials.
- Ionic positions and species match the QE structure.
- Jastrow coefficients marked `optimize="yes"` are only optimized during the
  intended optimization stage.

Run one short VMC smoke before any optimization or DMC. Treat parser failures,
missing HDF5, wrong electron counts, or pseudopotential mismatches as hard
workflow errors; do not paper over them by changing DMC parameters.

-> literal QMCPACK XML keywords, templates, and values in using-qmcpack

#### Optimize and run DMC (method judgment)

Use a short staged XML during development:

```text
tiny VMC preface
linear-method Jastrow optimization loops
final VMC with optimized Slater-Jastrow
short DMC smoke
```

For production:

- Reuse optimized Slater-Jastrow files only when the structure, ESHDF, twist
  grid, pseudopotential pair, and relevant XML conventions match.
- Keep timestep-bias checks explicit, usually at multiple `timestep` values.
- Run independent DMC replicas with different seeds when statistics matter.
- Define warmup/discard policy before summarizing scalar data.
- Record `blocks`, `steps`, `timestep`, `targetwalkers`, warmup, seed, and
  `twistnum` in a machine-readable timing or metadata file.

Project-specific defaults belong to the project workflow, not this generic
skill. For example, the post-HCP reference workflow uses fixed optimized DMC
replicas and a 50-block production discard after warmup for long 3000-block
runs; do not silently transfer that exact rule to unrelated systems without a
fresh scalar-data check.

-> literal DMC/VMC/optimization XML values and run mechanics in using-qmcpack

## Details

Stochastic sampling of a quantum partition function or ground-state projection.

This card is generic methodology. Paper-specific Hamiltonian choices, figure protocols, and target claims belong in `/reproduce-paper`; model facts belong in `.knowledge/models/`.

### Notation

- `β = 1/T`: inverse temperature.
- Sweep / Monte Carlo step: one update pass.
- Thermalization (equilibration): updates discarded before measurement.
- Bin: sweeps averaged into one saved statistical sample.
- Autocorrelation time: correlation scale that sets honest error bars.
- Sign (SSE): average Monte Carlo sign; should stay near 1.
- Mixed estimator (CPMC): ⟨Ψ_T|O|Φ⟩ / ⟨Ψ_T|Φ⟩ — exact for the energy, biased for observables that do not commute with H (need back-propagation).
- Constrained path (CPMC): random-walk paths kept on one side of the trial-WF node to tame the sign/phase problem; the resulting energy is non-variational and biased.
- Phaseless (AFQMC): the complex-auxiliary-field generalization of the constraint (force bias + cosine projection), for systems with a phase problem (Coulomb / ab-initio).

### Routes

- **SSE:** expand `Z = Tr e^{−βH}` as a power series and sample operator strings; measure finite-T observables in a fixed basis. Sign-freeness needs a bipartite / unfrustrated structure (e.g. a sublattice rotation).
- **CPMC/AFQMC:** Hubbard-Stratonovich the two-body interaction into auxiliary fields, then sample paths in over-complete Slater-determinant space — imaginary-time projection of a trial WF (ground state) or a grand-canonical path integral `det[I + B_L⋯B_1]` with fluctuating particle number (finite T). The sign/phase problem comes from the |Ψ₀⟩ ↔ −|Ψ₀⟩ symmetry: determinant space splits at the unknown node ⟨Ψ₀|φ⟩ = 0, and paths reaching it contribute only noise. An exact boundary condition (discard paths crossing the node) keeps the estimate exact; in practice the node is approximated by the trial WF — the **constraint** — removing the sign/phase decay at the cost of a bias. Real fields (short-range Hubbard) → sign problem → **CPMC**; complex fields (Coulomb / ab-initio) → phase problem → **phaseless AFQMC** (force bias). Ground-state energy via the mixed estimator.

## Verification — implementation stage

### Intermediate (mid-run)

- **CPMC:** the energy vs imaginary-time projection should flatten once equilibrated (read τ_eq off it); per-block energies should stabilize; growing free-projection fluctuations signal the sign problem.
- **SSE:** the average sign must stay near 1 — a decaying sign means the route is not controlled.

### Final verification + expert criticism

- Exact small-system cross-check: CPMC vs ED on the same Hamiltonian/boundary (the CPMC-Lab paper tabulates exact small-lattice energies; reproduction values live in `/reproduce-paper`).
- Imaginary-time-step → 0 extrapolation; population-control-bias check (vary walker count); block decorrelation.
- Twist averaging + energy/site vs 1/L² to the thermodynamic limit; benchmark vs Bethe-ansatz / ED where available.
- Constraint-bias control: free-projection / constraint release, a better or symmetry-projected trial, or a self-consistent constraint — the CP energy sitting *below* the exact value is expected, not a correctness guarantee.
- SSE: β convergence for any ground-state claim; finite-size scaling across several L; compare square-lattice Heisenberg to published reference values.
- **Criticize:** quoting the constrained-path energy as if it were variational (it is not); no Δτ→0 or `N_wlk` extrapolation; non-commuting observables read off the mixed estimator without back-propagation; a single-determinant trial with no symmetry restoration and no release/free-projection check on the constraint bias; PBC-only finite-size claims with no twist averaging.

## Citations

- `.knowledge/literature/quantum-monte-carlo/zhang_2019_auxiliary-field-quantum-monte-carlo.md` — Zhang, *AFQMC at Zero- and Finite-Temperature* (2019). Survey: §2 formalism (HS transformation, ground-state projection, §2.3 finite-T grand-canonical), §3 sign/phase problem, exact boundary condition, constrained-path & phaseless approximations.
- `.knowledge/literature/quantum-monte-carlo/1407.7967_cpmc-lab-a-matlab-package-for-constrained-path-monte-carlo-c.md` — Nguyen, Shi, Xu, Zhang, *CPMC-Lab* (2014). CPMC method, parameters, Table I exact energies, §V timing.
- `.knowledge/literature/quantum-monte-carlo/1101.3281_computational-studies-of-quantum-spin-systems.md` — Sandvik (2010). SSE methodology.
- `.knowledge/literature/quantum-monte-carlo/10-1017-9781316417041.md` — Becca & Sorella (2017).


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

