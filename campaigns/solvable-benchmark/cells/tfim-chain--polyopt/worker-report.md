# Worker report — tfim-chain × polyopt

Largest completed rung: L=32768, numerical SDP lower bound E_lb/L=-1.9999999978050771; exact finite-L oracle E₀/L=-1.2732395452228022; relative gap=5.707963e-01. Runtime event: COMPLETED.

## Setup

- Hamiltonian: H = −Σᵢ σᶻᵢσᶻᵢ₊₁ − Σᵢ σˣᵢ, J=h=1, PBC, Pauli operators.
- Route: NCTSSoS moment-SOHS dual, Pauli algebra, correlative MF sparsity, term MMD sparsity, and two refinement passes.
- Ladder: d=2 and d=3 at L=4, then d=3 on doubled even sizes; one serial CPU per production job.
- Solver: Clarabel 0.11.1, max_iter=500, feasibility and gap tolerances 1e-8. These are floating-point SDP bounds, not rationally rounded certificates.
- Environment: Julia 1.12.6 with a cell-local Project.toml, Manifest.toml, depot, and juliaup channel.

## Evidence

| job | L | d | refinements | E_lb/L | oracle E₀/L | relative gap | sacct core·h |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10006490 | 4 | 2 | 0 | -1.999999976630995 | -1.3065629648763768 | 5.307337e-01 | 0.027778 |
| 10006513 | 4 | 2 | 2 | -1.999999976630995 | -1.3065629648763768 | 5.307337e-01 | 0.027222 |
| 10006516 | 4 | 3 | 2 | -1.9999999977368057 | -1.3065629648763768 | 5.307337e-01 | 0.027222 |
| 10006550 | 8 | 3 | 2 | -1.9999999977417076 | -1.2814577238707532 | 5.607226e-01 | 0.017778 |
| 10006560 | 16 | 3 | 2 | -1.9999999977887215 | -1.275287154672291 | 5.682742e-01 | 0.013611 |
| 10006562 | 32 | 3 | 2 | -1.999999997797391 | -1.2737510154435072 | 5.701656e-01 | 0.013333 |
| 10006565 | 64 | 3 | 2 | -1.9999999977943124 | -1.2733673854519645 | 5.706386e-01 | 0.013611 |
| 10006572 | 128 | 3 | 2 | -1.99999999779648 | -1.2732715032297468 | 5.707569e-01 | 0.013611 |
| 10006575 | 256 | 3 | 2 | -1.9999999977994141 | -1.2732475342535265 | 5.707865e-01 | 0.013889 |
| 10006577 | 512 | 3 | 2 | -1.9999999978041321 | -1.2732415421081735 | 5.707939e-01 | 0.014444 |
| 10006580 | 1024 | 3 | 2 | -1.9999999978029996 | -1.2732400440780043 | 5.707957e-01 | 0.015278 |
| 10006582 | 2048 | 3 | 2 | -1.9999999978040905 | -1.2732396695708474 | 5.707962e-01 | 0.017500 |
| 10006604 | 4096 | 3 | 2 | -1.9999999978045033 | -1.2732395759440824 | 5.707963e-01 | 0.024167 |
| 10006622 | 8192 | 3 | 2 | -1.999999997804504 | -1.2732395525373925 | 5.707963e-01 | 0.044722 |
| 10006630 | 16384 | 3 | 2 | -1.9999999978050242 | -1.27323954668572 | 5.707963e-01 | 0.116111 |
| 10006660 | 32768 | 3 | 2 | -1.9999999978050771 | -1.2732395452228022 | 5.707963e-01 | 0.379722 |


Every accepted manifest reported OPTIMAL / SOLVED with primal and dual feasible points. The pre-solve probe retained a maximum 3×3 PSD block throughout the production ladder; the near-constant bound around −2 per site therefore records a very loose but scalable local sparse relaxation, not a dense-SDP failure. The d=2→d=3 change at L=4 is about 2.1×10⁻⁸ in the wrong monotonic direction, at the configured residual scale, so no digits at that level are interpreted physically.

Termination evidence: `The ladder reached another legal R3 terminal condition recorded in run.log.`

All 4 recovered setup/postprocessing failures remain in `result.json`; total actual allocation over every submission is 1.255555556 core·h and the largest single actual allocation is 0.379722222 core·h. Structured deviations record the API pin, cell-local Julia upgrade, read-only SSH monitoring evidence, and first-job log-path correction.

Artifacts include `result.json`, `run.log`, `monitor-events.jsonl`, `ladder.png`, `ladder.pdf`, `tfim_polyopt.jl`, `tfim-chain--polyopt-run.sh`, the Slurm orchestration scripts, per-job evidence under `runs/`, and the isolated environment under `env/`.

Runnable cluster entrypoint (submission remains through `scripts/harness_slurm.sh`):

```bash
bash submit_cell_job.sh tfim-chain--polyopt-L16-d3-r2 16 3 i64m512u 00:10:00 1 2
```
