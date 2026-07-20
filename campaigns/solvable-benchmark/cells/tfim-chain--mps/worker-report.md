# tfim-chain × mps worker report

## Outcome

`status_runtime = COMPLETED`. Infinite-chain VUMPS reached D=256 with e₀ = −1.2732395447304239 per site, versus the exact −4/π = −1.2732395447351628: relative error 3.721904474225011×10⁻¹². The final tangent-space gradient was ‖B‖ = 9.789623971068625×10⁻¹¹, below the declared 10⁻¹⁰ stop threshold.

The next rung is not admissible: D=256 used 34.39333333333333 core·h by Slurm `CPUTimeRAW`, and D³ scaling projects D=512 to 275.14666666666665 core·h. Total cell use, including the timeout and retries, was 57.337777777777774 core·h; the 200 core·h fuse did not trip.

## Setup

- Hamiltonian: H = −J Σᵢ σᶻᵢσᶻᵢ₊₁ − h Σᵢ σˣᵢ with J=h=1 and Pauli operators.
- Geometry: infinite uniform chain, one-site unit cell.
- Method: VUMPS in MPSKit.jl 0.13.13, no symmetry, deterministic random initialization.
- Accuracy control: D = 4, 8, 16, 32, 64, 128, 256; accept only when ‖B‖≤10⁻¹⁰.
- Observable: thermodynamic-limit ground-state energy per site, paired with the exact oracle at every completed rung.

## Ladder evidence

| D | e₀ per site | Relative oracle error | Final ‖B‖ | Physics wall (s) |
|---:|---:|---:|---:|---:|
| 4 | −1.2731927062998056 | 3.6786821105902147e-5 | 7.731118026758596e-11 | 88.8130271 |
| 8 | −1.2732369270177242 | 2.0559504685629e-6 | 9.876610611311889e-11 | 92.2020969 |
| 16 | −1.273239387339865 | 1.236179777284901e-7 | 9.385494784449267e-11 | 95.0084519 |
| 32 | −1.2732395349825552 | 7.659680105528772e-9 | 8.601745623873275e-11 | 106.976907 |
| 64 | −1.273239543996268 | 5.803265585332176e-10 | 8.594308323454036e-11 | 192.252771 |
| 128 | −1.273239544675658 | 4.673499636536706e-11 | 9.589139884469098e-11 | 1188.33351 |
| 256 | −1.2732395447304239 | 3.721904474225011e-12 | 9.789623971068625e-11 | 30851.5568 |

Energy improves monotonically with D and agrees with the exact oracle at the largest rung. Because the chain is critical, this establishes the reported energy ladder; it does not imply that every long-distance observable is converged at fixed D.

## Run history and deviations

- D=8 attempt 1 converged scientifically, then failed a post-physics git probe because the rsynced checkout has no `.git`; the corrected repeat was identical.
- D=256 attempt 1 timed out after 18008 s with ‖B‖ above tolerance. The card-prescribed new-seed retry converged in 131 iterations.
- Retry submission 10007331 consumed 0 CPU seconds and failed because the runner was absent from the ship set; shipping that file and resubmitting left the physics unchanged.
- The required wrapper exposes status/fetch but not `sstat`; flushed inner-residual output was used to distinguish active inner solves from stalls. Early default Slurm logs were relocated from the remote checkout root into `raw/slurm-logs/`.
- Remote cell storage was removed after fetch and verification; `raw/cleanup.json` records completion.

## Reproduce

From this directory, with Julia 1.11 and the fetched manifest:

```bash
julia --project=. -e 'using Pkg; Pkg.instantiate()'
julia --project=. tfim_mps.jl --D 256 --output rung.json
```

Raw progress, exact scheduler accounting, package manifests, and cleanup evidence are under `raw/`. The machine-readable campaign record is `result.json`; the visual ladder is `ladder.png` / `ladder.pdf`.
