# ising-2d-onsager × qcs worker report

Runtime status: **FAILED** at the L=4 budget-geometry hard wall. The QCS route was applicable and executed through its feasible limit; no alternate method or model reformulation was used.

## Setup and route

The target was the classical square-lattice Ising Boltzmann ensemble
H({s}) = −Σ⟨ij⟩ sᵢsⱼ on an L×L torus, with sᵢ = ±1, J = k_B = 1, and
T = T_c = 2.269185314213022. The headline comparison was internal energy per
site against the Onsager thermodynamic-limit value u(T_c) = −√2.

The QCS implementation used TensorCircuit-NG 1.8.0 with JAX 0.10.2 on CPU,
complex128 full statevectors, a matrix-free diagonal Pauli-Z energy, and a
translation-invariant periodic ZZ/RX circuit. Reverse-mode AD and a JIT-compiled
value-and-gradient kernel minimized the classical variational free energy
F_θ/N = ⟨H⟩_θ/N − T S(|ψ_θ|²)/N with L-BFGS-B. Compile time, warm kernel time,
optimizer time, and path-search time are separate in the fetched manifests.

## Ladder evidence

| L | Slurm job | Role | u/N | Relative error vs −√2 | CPU core·h | Outcome |
|---:|---:|---|---:|---:|---:|---|
| 2 | 10007892 | normalization diagnostic | −1.6970558787109313 | 0.19999971988899456 | 0.029444444444444443 | completed |
| 2 | 10007895 | accepted smoke | −1.6970561111980307 | 0.19999988428219906 | 0.008888888888888889 | completed |
| 3 | 10007897 | convergence diagnostic | −1.6112107518862007 | 0.13929804857940833 | 0.1988888888888889 | completed |
| 3 | 10007901 | accepted rung | −1.6112519104491214 | 0.13932715207835347 | 0.21666666666666667 | completed |
| 4 | 10007908 | partial hard-wall rung | −1.38306674138093 | 0.022024128335963407 | 17.675555555555555 | cancelled at depth 4, iteration 10 |

The thermodynamic-limit comparison includes genuine finite-size effects. Against
the exact finite torus, the accepted L=3 result differs by
5.528917962127622×10⁻⁶ per site. Its final depth shift was
2.42942994210793×10⁻⁶ in free energy per site and its three-seed spread was
2.4300212553285405×10⁻⁶. The L=2 AD/finite-difference gradient discrepancy was
1.2430766810865579×10⁻¹¹, and the Pauli-diagonal energy check agreed to
2.220446049250313×10⁻¹⁶.

The first L=2 smoke exposed unnormalized statevector roundoff in reported
thermodynamics. Explicit probability normalization removed the free-energy
bias; job 10007895 is the accepted smoke, while job 10007892 remains preserved
as diagnostic evidence. The first L=3 attempt did not satisfy depth/seed
stability, so the card-prescribed depth and optimizer refinement was applied in
job 10007901.

## Hard wall and accounting

At L=4 depth 4 iteration 10, `sstat` showed 17.095277778 accumulated core·h.
The remaining declared depths 4, 6, 8, and 10 imply a measured work factor of
7, projecting 119.666944444 core·h for the declared ladder. This exceeds R2's
100 core·h per-run cap, so the job was cancelled and classified as the R3
budget-geometry hard wall. Final `sacct` accounting was 63,632 CPU seconds,
7,954 wall seconds, and 25,331,076 KiB peak RSS. Across all runs the cell used
18.129444444444445 core·h; the 200 core·h cell fuse was not tripped.

Every submission was immediately queue-checked, observed running, tailed to its
first progress line, periodically checked with CPU accumulation, classified by
`sacct`, and fetched. Three structured deviations disclose the direct SSH
`scancel` required because the wrapper has no cancel command, the overlapping
L=4 monitor streams that produced 76 retained events, and the direct exact-path
remote cleanup required because the wrapper has no cleanup command.

## Artifacts and reproduction

The raw machine-readable record is `result.json`; `ladder.png` and `ladder.pdf`
show the energy ladder and budget wall. The cell-private Python environment is
pinned by `pyproject.toml`, `uv.lock`, and `requirements.lock.txt`.

From the repository root, submit a rung with:

```bash
campaigns/solvable-benchmark/cells/ising-2d-onsager--qcs/submit_rung.sh \
  <run-id> <L> <depths> <partition> <walltime> <cpus> <maxiter> \
  [warm-run-id]
```

All remote physics execution is performed by `scripts/harness_slurm.sh` through
that wrapper.
