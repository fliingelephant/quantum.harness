# Worker report — tfim-chain × ED

Largest completed rung: L=32, E₀/L=-1.2737510154435057; exact finite-L oracle=-1.2737510154435072; relative error=1.220e-15. The ladder terminated legally because the measured L=34 projection is 109.92 core·h, above R2's 100 core·h ceiling.

## Setup

- Hamiltonian: H = −Σᵢ σᶻᵢσᶻᵢ₊₁ − Σᵢ σˣᵢ, J=h=1, PBC, Pauli convention.
- Route: XDiag.jl matrix-free Lanczos in the translation k=0 block. Sz is not conserved; internal Z₂ spin-flip parity was deliberately not block-diagonalized.
- Solver: precision=1e-16, max_iterations=1000, random_seed=42, backend=auto, 16 production threads.
- Environment: isolated cell Project.toml + Manifest.toml, XDiag v0.5.0.

## Evidence

| L | D | E₀/L | oracle | relative error | sacct core·h |
|---:|---:|---:|---:|---:|---:|
| 8 | 36 | -1.2814577238707527 | -1.2814577238707532 | 3.466e-16 | 0.005556 |
| 20 | 52488 | -1.2745494843182374 | -1.2745494843182374 | 0.000e+00 | 0.137778 |
| 24 | 699252 | -1.2741490248898757 | -1.2741490248898761 | 3.485e-16 | 0.168889 |
| 28 | 9587580 | -1.2739076456160763 | -1.2739076456160767 | 3.486e-16 | 1.102222 |
| 30 | 35792568 | -1.2738215072864922 | -1.2738215072864931 | 6.973e-16 | 4.617778 |
| 32 | 134219796 | -1.2737510154435057 | -1.2737510154435072 | 1.220e-15 | 23.008889 |


Every completed rung matched its exact translation-block dimension and had matrix-free Hermiticity error ≤2.95e-17. The optional reconstructed-vector residual is retained in each fetched manifest; the binding campaign observable is the oracle-checked energy.

Five smoke/remedy submissions failed before producing accepted manifests (syntax, installed API signature, Julia loop scope, then two worker-added residual gates); every allocation is retained in `result.json` and the total actual charge is 29.294444 core·h. Two structured deviations document the read-only accounting workaround and XDiag v0.5 keyword signature.

Artifacts: `result.json`, `run.log`, `ladder.png`, `tfim_ed.jl`, `tfim-chain--ed_run.sh`, and the isolated `Project.toml`/`Manifest.toml`.

Runnable command inside the cell environment:

```bash
JULIA_NUM_THREADS=16 OMP_NUM_THREADS=16 julia --project=. tfim_ed.jl 32 observables.tsv
```
