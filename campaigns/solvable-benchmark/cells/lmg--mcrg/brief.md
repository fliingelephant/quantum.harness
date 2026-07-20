# CELL BRIEF — lmg × mcrg

You are a campaign worker. Complete THIS ONE CELL end-to-end autonomously, then
stop. Never ask a human anything (rule R8 below carries the standing
authorization that overrides any interaction gate a skill card mandates).

## Cell

- model: `lmg` — oracle: `.knowledge/solvable/lmg/oracle.py` (card: `.knowledge/solvable/lmg/ORACLE.md`, embedded below)
- method: `mcrg` — spec: `skills/method-mcrg/SKILL.md` (embedded below)
- **Your method assignment is FIXED.** The campaign measures what `mcrg`
  itself can achieve on this model. That another method is cheaper, more
  accurate, or recommended by the card for this regime is expected and
  irrelevant — cross-method comparison is the matrix's job, not yours. You
  succeed by faithfully running `mcrg` to its limit, or by evidencing
  precisely where and how it fails (R4, R5).
- working dir: this repo checkout (campaign worktree). Cluster: hpc2, pre-configured —
  submit/monitor/fetch ONLY via `scripts/harness_slurm.sh` (reads the active profile;
  remote repo `/hpc2hdd/home/hzhou361/quantum.harness`, runs under
  `/hpc2hdd/home/hzhou361/harness-runs`). Partitions: default `i64m512u`;
  smoke tests on `debug` only if `campaigns/solvable-benchmark/bootstrap.json`
  says it exists.

## Deliverables — write into `campaigns/solvable-benchmark/cells/lmg--mcrg/`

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

## Method card — skills/method-mcrg/SKILL.md

---
name: method-mcrg
description: Use when a Monte Carlo Renormalization Group reproduction or calculation needs method-level route and tool selection — real-space block-spin RG on lattice spin models, extracting renormalized coupling constants and critical exponents from the eigenvalues of the RG Jacobian. Covers Swendsen's classic MCRG and the variational (bias-potential) MCRG that removes critical slowing down.
---

# Method MCRG

## Overview

MCRG computes the critical behavior of a classical spin model by repeatedly **coarsening the lattice and tracking how the model's interactions change.**

- **What it does.** The spins obey a Hamiltonian H — a set of interaction strengths (*coupling constants* K: nearest-neighbor, next-nearest, four-spin, …). Group the spins into blocks (e.g. 3×3), replace each block by one coarse spin via a fixed rule (usually majority vote); the coarse spins then obey an **effective Hamiltonian H′ with new couplings K′**. Repeating traces a flow K → K′ → K″ … in coupling space.
- **Target.** The renormalized couplings K′, and the **critical exponents** — read from how strongly K′ responds to a small change in K near the flow's stationary point.
- **What's approximated.** H′ exactly contains *infinitely many* couplings (blocking always generates new longer-range, multi-spin terms). The method **keeps a finite short-range set and discards the rest** — valid because dropped terms are short-range-small or irrelevant to the critical behavior. The number of couplings kept is the main accuracy knob.
- **General features.** Dimension-agnostic (block in any d; only the cost grows with d); applies to any classical spin model where you can sample configurations (and quantum models mapped to classical); needs only Monte-Carlo-sampled configurations; no sign problem.

**Two variants.** *Swendsen MCRG* reads exponents from Monte-Carlo-measured correlation functions without building H′ (truncation uncontrolled). *Variational MCRG* (this card's focus) builds the best H′ within the kept couplings by convex optimization — removing critical slowing down and making the truncation error estimable.

> **When this card is invoked, before any choice, orient the user with this table (interaction principles below), filling the right column with *their* actual problem — their Hamiltonian, lattice, and setup. If those aren't fixed yet, use the table to elicit them; if the user has no specific problem in mind, fall back to 2D Ising (square, nearest-neighbor) as the illustration.**

| Ingredient | What it is | Your setup |
|---|---|---|
| Starting Hamiltonian H | the spin model's interaction strengths (couplings K) | *(user's model + couplings; default 2D Ising H = −K Σ⟨ij⟩ sᵢsⱼ)* |
| Coarse-graining | group spins into blocks, one coarse spin per block by a fixed rule | *(block size + rule; default 3×3 majority, b=3)* |
| Effective Hamiltonian H′ | the new couplings K′ the coarse spins obey | *(generated couplings to keep)* |
| Target | renormalized couplings + critical exponents | *(which exponents / couplings wanted)* |
| What's approximated | infinite generated couplings → keep a finite short-range set | *(how many couplings kept)* |
| Variant | Swendsen or Variational MCRG | *(which, and why)* |

> **Interaction principles — all user-facing surfacing in this card.** Plain language, no jargon: define every term, symbol, and axis before first use. No walls of words — a few sentences or one compact table per turn. One decision at a time, recommendation-first with one-line pros/cons. Precise and concise; let the user feel each choice, never a silent default.

## Sources

- **Methodology reference** (reproduction-grade algorithm, parameters, validation, gap analysis): `references/mcrg-methodology.md`
- Tool skill: `/using-jax` — the algorithm is implemented from scratch on JAX (see Step 2).
- Primary literature (rendered in `.knowledge/literature/monte-carlo-renormalization-group/`):
  - **1707.08683** — Wu & Car, PRL 119, 220602 (2017) — variational MCRG, 2D Ising.
  - **1903.08231** — Wu & Car, PRE 100, 022138 (2019) — critical-manifold tangent space + curvature.
  - **1810.09579** — Wu & Car, arXiv:1810.09579 (2018) — MCRG for quenched disorder.

## Select method — step 1

### Suited for
- Extracting **critical exponents** (thermal, magnetic, correction-to-scaling — from the eigenvalues of the **RG Jacobian** ∂K′/∂K, the matrix of how each renormalized coupling K′ responds to each bare coupling K, via y = ln λ / ln b) and **renormalized coupling constants** of lattice models at/near a critical fixed point. Spin-flip symmetry splits the couplings (and the Jacobian) into **even** (symmetric under flipping all spins → thermal) and **odd** (antisymmetric → magnetic) sectors.
- Real-space and configuration-based: works directly from Monte-Carlo-sampled configurations (the variational variant samples inside a bias-potential optimization).
- **Variational variant** when critical slowing down blocks large systems, or when you want the truncation error estimated.
- Validated mainly in **2D and 3D**; the formalism is dimension-general.

### Worked examples

All from the variational MCRG lineage; rendered papers in `.knowledge/literature/monte-carlo-renormalization-group/`. **Use this with the user: anchor their problem to the nearest row and quote its scale as a concrete reference point** — *walkers* are the independent Monte-Carlo chains run in parallel (e.g. "closest to 2D Ising critical exponents — they reached L=300 with 16 walkers").

| Ref | Model | Problem type | Scale | Calculated |
|---|---|---|---|---|
| 1707.08683 | 2D Ising, square | critical exponents | b=3 (3×3 majority); L=45–300; 13 even (7 two-spin + 6 four-spin) + 5 odd couplings; ~10⁶ sweeps; 16 walkers | even/odd Jacobian eigenvalues → thermal & magnetic exponents; renormalized couplings |
| 1903.08231 | 2D Ising, square | critical-manifold tangent space + curvature | b=2; L=256; n=4–5; 16×3×10⁶ sweeps | tangent-space normal vectors + curvature of the critical manifold |
| 1903.08231 | 3D Ising, cubic | tangent space | b=2; L=64; n=3; 16×3×10⁵ sweeps | tangent space in 8-coupling space |
| 1903.08231 | 2D anisotropic Ising | tangent space (marginal operator: RG eigenvalue 1, neither grows nor shrinks) | b=2; 4 couplings | tangent space with the marginal operator |
| 1903.08231 | 2D tricritical Ising (Blume–Capel) | tangent space, co-dim 2 | b=2; L=256; n=5; 5–6 couplings | tangent space confirming co-dimension 2 |
| 1810.09579 | 2D dilute Ising | disorder critical exponent | b=2; L=128(+256); Metropolis+Wolff; 3 couplings | leading even eigenvalue → disorder critical exponent |
| 1810.09579 | 2D & 3D RFIM | disorder RG flow | b=2; L=64(+128) 2D | RG flow to the disorder fixed point |
| 1810.09579 | random TFIM chain | disorder RG flow (quantum→2D) | m=8 Trotter, β=16, 128×128; b=2 | RG flow to a strong-disorder fixed point |

References: the rendered files under `.knowledge/literature/monte-carlo-renormalization-group/` (see Sources) — each carries its source URL in the frontmatter.

### Route elsewhere — when MCRG isn't the right tool

MCRG fits only when the target is **critical-point data** (exponents or renormalized couplings), or a quantum model mapped to classical.

> **When the user's goal falls outside this:** recognize it before any setup; explain *what fits better and why* in a short table (what / why); stay warm — guide, don't dismiss. (Interaction principles above.)

### Options & trade-offs

| Variant | Good at | Weak at | When to use |
|---|---|---|---|
| **Variational MCRG** | no critical slowing down → large L near T_c; truncation error estimable; couplings + exponents from one convex optimization | extra bias-potential optimization to implement and tune | large systems near criticality, or when you want truncation control |
| **Swendsen MCRG** | simple, minimal code; textbook | critical slowing down at large L; truncation uncontrolled | small/moderate L; a quick exponent estimate; baseline/validation |

### Routing — surface to the user

> **When routing, present the choice to the user as a table:** which variant, when to choose it, and which fits their case (why from Options & trade-offs above). Make the user feel the one consequence that actually decides it: **critical slowing down** — on a large lattice near the critical point, Swendsen's sampling crawls and may never converge, while the variational bias keeps it fast — or, when reproducing, which variant the paper used.

## Select software — step 2

### No canonical open-source code
There is **no canonical open-source code repository** for MCRG — the variational method's original code was never released, and no maintained package implements it. **Implement from scratch.** The algorithm lives in `## Details`; the primitives that express it live in `/using-jax`.

### Route — Python + JAX
The compute is a custom classical Monte Carlo (Metropolis/Wolff) sampling multiple walkers over many sweeps, plus stochastic optimization of the bias potential and a small Jacobian eigensolve. The two JAX features that matter:

- **`vmap`** — run the multiple walkers together in one vectorized pass.
- **`jit`** — compile the Metropolis/Wolff sweep so sampling is fast.

(Autodiff is *not* the reason for JAX — the optimization gradients are Monte Carlo estimators, not differentiated.)

### Surface to the user

> **Surface the software choice to the user** as a short what/why table (interaction principles above): (1) there's no off-the-shelf MCRG tool, so this is a **from-scratch build** — be honest about the cost (more code to write, and it must be validated against known/exact answers); (2) the route is **JAX**, because the work is sampling many walkers over many sweeps, which `vmap` + `jit` make fast — plain Python would crawl at large L. Even with no competing option, let the user feel *why* this is the deliberate choice, not an accident.

### Handoff
Invoke **/using-jax** once the route is fixed — it owns JAX CPU/GPU setup, jit/vmap/PRNG mechanics, and runtime troubleshooting. This card owns the algorithm (`## Details`), the operator basis, and the convergence plan.

## Method setup — step 3

Each knob with its default and a consolidated principle/effect (with scaling where it matters). Defaults are the paper's 2D-Ising values — parenthesized where model/paper-specific; the principle transfers to other models. K_c = the critical coupling, where the exponents are defined. Software-side values (JAX device, JIT boundary) live in `/using-jax`. *(Math unicode/plain.)*

| Knob | Default | Principle, effect & scaling |
|---|---|---|
| **Block size & rule** | 3×3 majority rule, b=3 (Ising) | compose several small-b steps to a net rescaling b^n rather than one big block — fewer steps at fixed b^n means less accumulated truncation + finite-size error; the rule must respect the model's symmetry (majority for Ising; decimation proliferates couplings and fails) |
| **Operator basis & truncation** | 13 even (pruned from 26) + 5 odd chosen directly (Ising even/odd sectors) | start from a generous symmetry-allowed set, prune operators with small variational coefficient (\|coupling\| < 0.001), enlarge until the leading eigenvalues stop moving; the dominant accuracy lever — too few biases the exponents; optimization cost grows ~linearly in the number of coefficients; the residual p_V vs target gauges the truncation error |
| **Target distribution p_t** | uniform | choose p_t with analytic averages; uniform makes block spins uncorrelated → removes critical slowing down; p_t = the model's own block distribution recovers Swendsen; for continuous/unbounded variables a Gaussian p_t is the convenient target choice |
| **Coarsening steps** | 5 per run + 1 preliminary (this paper) | enough steps to read the coupling flow; near a known K_c one step gives the Jacobian; each step compounds truncation + finite-size error; at K_c the couplings stay constant (the convergence signature) |
| **Sampling budget** | trajectory 3000→1240 steps, 20 sweeps/step, 16 walkers (this paper) | keep sweeps/step small — the trajectory averages per-step noise out; statistical error on the biased averages ~ 1/√samples and averaging over the walkers (the independent Monte-Carlo chains run in parallel) cuts variance ~ 1/(number of walkers), so lengthen the trajectory or add walkers to tighten the exponents |
| **Locating K_c** | K_c ≈ 0.436 (2D Ising, b=3; exact 0.4407) | bracket by the coupling flow direction — couplings grow above K_c, shrink below; a tighter bracket → more accurate exponents and lets one small-b step give the Jacobian; near K_c the optimization is noise-sensitive |
| **Optimizer** | averaged SGD (Bach–Moulines), µ = 5×10⁻⁵→5×10⁻⁶ (L-dependent) | build the bias from the running mean J̄, not instantaneous J; shrink µ as L grows for stability; reset the running mean at 10%/20% to drop its lag; averaged SGD converges ~ O(1/steps); stop at the J̄ plateau |
| **Spin update** | single-spin Metropolis | local Metropolis on σ under weight e^{−(H+V(τ(σ)))}; rely on the bias (not cluster moves) to kill the correlation time, which otherwise diverges as τ ~ ξ^z near T_c |

> **Confirm the setup with the user before running — one knob per turn, never batched (interaction principles above).** Run this loop:
>
> 1. **Orient once.** Open with a one-sentence plain hook — e.g. *"Add a gentle push (bias) on the blocked spins so they look random and are fast to sample; the push you need turns out to be the renormalized model itself — so one fit gives both fast sampling and the answer."* Then tie each knob to its role: the bias potential V flattening block spins toward a uniform target (target distribution), the optimization of V (optimizer + sampling budget), the finite operator set kept (operator basis & truncation), the block map (block size & rule), the fixed point where the exponents live (locating K_c) — so the user feels the algorithm and the setup together. Keep the KL / convex-Ω[V] / partial-trace detail (Details → The idea) as your own backing, not a user line.
> 2. **Then loop, one knob per turn.** Send ONE message: the recommended option first, labeled "(Recommended)" when there's a technical reason (the paper's value when reproducing), with a one-line why, then 1–2 real alternatives each with a one-line pro/con from the Default and Principle columns.
> 3. **Ask one question, then STOP and wait for the answer before the next knob.** Never batch; never accept a silent default.
> 4. **Walk the knobs leading with the two that decide the result:** (1) **operator basis & truncation** — the accuracy lever; too few interactions bias the exponents, fix is to enlarge until the leading eigenvalues stop moving; (2) **block size & rule** — a larger block needs fewer steps but costs more, and the rule must respect the model's symmetry (majority works; decimation fails). Then the rest.

### Cost & resource estimate

Wall time is **one measured rate × a fixed amount of work**: the work (flip count) is *exact*, only the updater throughput is unknown; memory is negligible, so compute is the binding resource. Model-generic scaling, written in four quantities: **L** = lattice linear size, **d** = spatial dimension, **n_w** = number of walkers (the independent Monte-Carlo chains run in parallel), **n_op** = number of operators in the basis (the kept couplings).

| Axis | Scaling |
|---|---|
| **Compute (FLOPs)** | ∝ (total sweeps) × Lᵈ × n_w flips; per flip O(1) for ΔH + occasional O(operator support — how many spins an operator spans, its footprint) for ΔV when a block vote tips; plus one n_op-operator lattice pass and an n_op×n_op covariance (Hessian) per step |
| **Memory** | O(Lᵈ·n_w) spins + O(n_op²) Hessian — small, rarely the constraint |
| **Throughput** | `vmap` over walkers is clean; the bias couples fine spins across each operator's block neighborhood, **breaking the simple checkerboard** (the usual trick of updating each interleaved sublattice in parallel) → within-lattice vectorization capped. The dominant 1–2 order-of-magnitude unknown; settle it with one jit timing probe |
| **Wall time** | flips ÷ updater rate, × number of optimizations (locate K_c bracket + the coarsening iterations the Jacobian needs) |

*2D Ising illustration (b=3, n_op≈18, n_w=16): at the paper's budget the flip count runs ~3×10¹⁰ (L=45) to ~7×10¹¹ (L=300) — small L laptop-feasible (minutes–hours CPU, ~10× faster GPU), the largest L wants a GPU/cluster (`/using-slurm`).*

> **Surface the cost to the user before any scale choice (reproduce-paper step 4).** Plain language: the wall time is *one measured rate × a fixed amount of work* — show the firm flip count for their lattice, name the single unknown (how fast the bias-coupled updater runs, which one short timing probe settles), and the per-size reality (small lattices on a laptop; the largest on a GPU/cluster). Let the user feel that **large-L compute is the only real gate** and that picking L sets the cost — never quote a single wall-time number before the probe.

## Details

Generic methodology; paper/model facts live in `/reproduce-paper` and `.knowledge/models/`. Math is unicode/plain.

### The idea

Near a critical point the coarse-grained (block-spin) distribution has a diverging correlation length, so sampling it directly suffers critical slowing down — the obstacle for standard MCRG. VMCRG sidesteps this: add a **bias potential V on the block spins** that forces their distribution to a simple **target p_t** (usually uniform → block spins uncorrelated → fast to sample).

The bias is found by minimizing a convex functional Ω[V] which — up to a V-independent constant — is the Kullback–Leibler divergence KL(p_t ‖ p_V) between the target and the biased block-spin distribution p_V. Minimizing it drives p_V → p_t.

The payoff is an identity: at the optimum, V_min = −H′ − log p_t + const, so for uniform p_t the **flattening bias is exactly minus the renormalized Hamiltonian**, H′ = −V_min. One convex optimization delivers both a fast, decorrelated sampler *and* the renormalized couplings K′_α = −J_min,α. (Reason: H′ is by definition −log of the block-spin distribution — an effective free energy — so a bias that cancels it to leave p_t must equal −H′ − log p_t.)

Two pieces make it practical:
- **Sampling without ever forming H′.** The biased average ⟨·⟩_V is sampled by ordinary Monte Carlo on the *fine* spins σ with weight e^{−H(σ)}·e^{−V(τ(σ))}; tracing out σ happens automatically, so the intractable partial trace defining H′ is never computed.
- **Exponents from the linearized map.** Differentiating the optimum condition w.r.t. the couplings gives the RG Jacobian ∂K′/∂K at K_c; its eigenvalues give the exponents (λ = b^y), split by spin-flip symmetry into even (thermal) and odd (magnetic).

Swendsen's classic MCRG is the **zero-bias corner**: take the target to be the model's own physical block distribution → V_min = 0 → Swendsen's formulae. A uniform target is the deliberate distortion that kills critical slowing down at no cost; the residual KL(p_t ‖ p_V) under a truncated basis is a built-in truncation-error monitor.

### Notation
- σ: fine spins; σ′ = τ(σ): block spins via block map τ; b: rescaling factor.
- H = Σ_α K_α S_α: Hamiltonian (operators S_α, couplings K_α); H′, K′_α: renormalized.
- V = Σ_α J_α S_α(σ′): bias potential; p_t: target; p_V ∝ e^{−(H′+V)}: biased block-spin distribution.
- Ω[V]: convex functional; ⟨·⟩_V: biased-ensemble average; ⟨·⟩_pt: target average; K_c: critical coupling.

### Algorithm

1. **Block transformation & exact effective Hamiltonian.** Choose σ′ = τ(σ) (e.g. 3×3 majority, b=3). The block-spin distribution is the constrained partial trace p(σ′) = (1/Z) Σ_σ δ(τ(σ),σ′) e^{−H(σ)} = e^{−H′(σ′)}/Z′ (2), Z′=Z, so H′(σ′) = −log Σ_σ δ(τ(σ),σ′) e^{−H(σ)} (4). H′ generically grows all symmetry-allowed operators (even products only, zero-field Ising); Eq 4 is intractable and never evaluated.

2. **Variational functional.** Ω[V] = log(Σ_σ′ e^{−[H′+V]} / Σ_σ′ e^{−H′}) + Σ_σ′ p_t V (5). Convex (first term is a log-partition); unique minimizer (up to a constant) gives H′ = −V_min − log p_t + const (6) and p_{V_min} = p_t (7).

3. **Parametrize, gradient, Hessian.** V_J = Σ_α J_α S_α(σ′) (8) → Ω convex in J. Gradient ∂Ω/∂J_α = −⟨S_α⟩_V + ⟨S_α⟩_pt (9) — target minus biased average; zero at the optimum (⇔ p_V = p_t). Hessian ⟨S_α S_β⟩_V − ⟨S_α⟩_V⟨S_β⟩_V (10) — connected covariance, PSD (convexity).

4. **The sampling crux.** Since V depends on σ only through σ′=τ(σ), e^{−V} pulls inside the trace: e^{−(H′+V)} = Σ_σ δ(τ(σ),σ′) e^{−H(σ)} e^{−V(τ(σ))}. So the biased block distribution is the marginal of the fine-spin distribution P(σ) ∝ e^{−H(σ)} e^{−V(τ(σ))}. **In practice:** run Metropolis on the *fine* spins σ with weight e^{−H}e^{−V(τ(σ))}; for any coarse operator, compute σ′=τ(σ) per sample and average. H′ and the partial trace are never formed. ⟨·⟩_pt is analytic for simple p_t (uniform → independent fair coins).

5. **Optimize.** Minimize Ω(J) by averaged SGD (Bach–Moulines): keep a running mean J̄ₙ = (1/n) Σ_i J^[i] and build the bias from it; update J^[n+1] = J^[n] − µ[Ω′(J̄) + Ω″(J̄)(J^[n] − J̄)] from noisy gradient (9)/Hessian (10), with multiple walkers cutting variance. Sweeps/step are small (noise averages out); reset the running mean at 10% and 20% of the trajectory to remove its lag; µ shrinks with L (5×10⁻⁵ → 5×10⁻⁶). Take J̄ at the plateau as J_min.

6. **Renormalized couplings & truncation.** With uniform p_t, K′_α = −J_min,α (11–12) — *mind the minus.* Drop operators with small |J_min,α| (variational truncation); gauge quality by the residual departure of p_{V_min} from p_t.

7. **Jacobian & exponents.** The optimum condition (9)=0 defines K′ implicitly as a function of K. Perturb K_β→K_β+δK_β; K′ responds by δK′. Linearizing (13→15) gives A_βγ = Σ_α (∂K′_α/∂K_β) B_αγ (15), with biased-ensemble connected correlations
   - A_βγ = ⟨S_β(σ) S_γ(σ′)⟩_V − ⟨S_β(σ)⟩_V⟨S_γ(σ′)⟩_V (16) — **fine** operator S_β(σ) vs **coarse** S_γ(σ′) (response to the bare coupling);
   - B_αγ = ⟨S_α(σ′) S_γ(σ′)⟩_V − ⟨S_α(σ′)⟩_V⟨S_γ(σ′)⟩_V (17) — two **coarse** operators (response to the renormalized coupling).

   Solve the linear system (15) for the Jacobian ∂K′/∂K (invert B); diagonalize. Eigenvalues give exponents via λ = b^y. Spin-flip symmetry block-diagonalizes the Jacobian into **even** (thermal → ν) and **odd** (magnetic) sectors — build A, B block-diagonally in parity. Setting the target to the unbiased block distribution makes V_min=0 and collapses (16–17) to **Swendsen's** formulae.

8. **Locate K_c and evaluate there.** Bracket K_c by the flow direction of the couplings across iterations (grow → ordered, shrink → disordered); at K_c they stay constant (paper: window 0.4355–0.4365, b=3; fixed at 0.436). Evaluate the Jacobian at K_c — e.g. couplings after iteration 1 = K_α, after iteration 2 = K′_α; an accurate K_c lets a single coarsening step suffice.

## Verification

### Intermediate (mid-run)
- **Optimization converged.** The running-average J̄ curves flatten to a plateau — read it *after* the periodic running-average resets (those are deliberate, non-physical jumps, not coupling flow). A J̄ still drifting at the trajectory's end = not converged. Per-step gradient/Hessian noise is expected.
- **Critical slowing down removed.** Block-averaged standard error vs block size (Flyvbjerg–Petersen) plateaus at small block size in the biased ensemble — far later in the unbiased one. A biased curve that plateaus slowly, or whose plateau grows with system size, means the bias isn't decorrelating → eigenvalues won't converge.
- **Bias adequate (truncation monitor).** The biased block-spin distribution approaches the target — equivalently ⟨S_α⟩_V → ⟨S_α⟩_pt operator by operator (gradient → 0). A persistent gap → the operator basis is too truncated.
- **Coupling flow.** Monotonic drift away from K_c (grow above, shrink below), constant at K_c. Near K_c the direction is noise-sensitive — don't over-read a single close pair.

### Final verification + expert criticism
- **Benchmark.** The leading even (thermal) and odd (magnetic) Jacobian eigenvalues reproduce the model's known exponents via λ = b^y, *simultaneously*. A few-percent residual at fixed basis is truncation, not finite size, so it need not shrink with system size.
- **Fixed point & bracketing.** Renormalized couplings stay constant across iterations at K_c (drift → off the fixed point → biased exponents); the bracketing window — flow reversing across K_c — is consistent across sizes.
- **Convergence & cross-checks.** Enlarge the operator basis until the leading eigenvalues stop moving; cross-check biased vs unbiased (consistent up to a small truncation offset; the unbiased fails to converge at large size). Error bars from block averaging and the spread over walkers.

> **Criticize:** eigenvalues read at an un-converged K_c (couplings still drifting); too-small basis with no eigenvalue-convergence test; reading instantaneous instead of running-average coefficients, or stopping before the plateau; single-lattice finite-size bias (the L and L/b lattices carry different errors — use two lattices to cancel); sign error K′ = −J_min; mistaking the running-average resets for coupling flow; mistaking noise-driven flow inversion near K_c for a K_c shift; trusting an unbiased eigenvalue at large size; conflating the truncation-error-free tangent space with the truncation-sensitive exponents.

## Citations

Rendered under `.knowledge/literature/monte-carlo-renormalization-group/`:

- `1707.08683_variational-approach-to-monte-carlo-renormalization-group.md` + `1707.08683_SM_supplementary-material.md` — Wu & Car, PRL 119, 220602 (2017) — variational MCRG; the primary source for Details, Step 3, and Verification (with its Supplementary Material).
- `1903.08231_determination-of-the-critical-manifold-tangent-space-and-cur.md` — Wu & Car, PRE 100, 022138 (2019) — critical-manifold tangent space + curvature.
- `1810.09579_monte-carlo-renormalization-group-for-systems-with-quenched.md` — Wu & Car, arXiv:1810.09579 (2018) — MCRG for quenched disorder.
- Foundational classic MCRG (not yet in `.knowledge`; pull with `/download-ref`): Swendsen, PRL 42, 859 (1979) and PRL 52, 1165 (1984).
- JAX setup, primitives, and runtime live in `/using-jax`.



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

