# ising-2d-onsager × ltrg worker report

Runtime status: `COMPLETED`. Baseline single-layer LTRG was applied to the exact symmetric row-transfer network of the square-lattice classical Ising model at T_c = 2.269185314213022, with H = −J Σ_⟨ij⟩ s_i s_j, J = k_B = 1, and thermodynamic-limit boundary contraction.

At the largest validated rung, D_c = 1024:

- u(T_c) = −1.4142103615634172 versus −√2 = −1.4142135623730951; relative error 2.263314228581754e−6.
- f(T_c) = −2.1096510128729866 versus −2.1096511446082067; relative error 6.244407773413447e−8.
- ln Z/N = 0.9296953402876380 versus 0.9296953983416099; relative error 6.244407787276001e−8.

The audit anomaly was an internal-energy extraction failure, not a transfer-contraction failure. With the original h = 5e−4 side points, the 8-row residual check stopped the ordered side at row 619 on a pre-asymptotic plateau. Extending that same baseline contraction made the residual rise again near rows 1200–1600 before settling; forcing both side points to 8192 rows changed u from −1.4114228270245555 to −1.4142103615634172. The final LTRG value differs from the exact centered-difference value at the same h by only 9.459055760885349e−8 in absolute u; the remaining error against −√2 is dominated by the known finite-h critical-point stencil bias.

The retained validated ladder is D_c = 4, 8, 16, 32, 64, 128, 256, 512, 1024, all with h = 5e−4 and an 8192-row side-point floor. D_c = 512 and 1024 are bit-identical because the 1e−12 SVD cutoff saturates the effective rank below maxdim; their side-point residuals finish at 8.88e−16 and 3.00e−15, and their maximum discarded weights remain below 1e−12. `ladder.png` shows the corrected accuracy ladder, estimator/row diagnosis, and budget geometry.

Across the preserved first attempt, four diagnostic runs, and corrected ladder, 23 Slurm submissions consumed 17.987222222222222 actual core-hours. The largest single actual charge was 4.351111111111111 core-hours; the 200 core-hour fuse was not tripped. Every submission carries queue transition, live progress or CPU-pulse checks, fetched output, and sacct `CPUTimeRaw` evidence in `result.json` and `run.log`.

The accepted D_c = 2048 projection remains 320.28444444444443 core-hours from the last active-cap D_c = 256 rung under the method card's O(D_c³) cost law, above the 100 core-hour single-run cap. This is the legal ladder stop.

Artifacts include `result.json`, `choices.json`, `run.log`, `ladder.png`, `ladder.pdf`, the parameter-scan plan/manifests/CSV/plot, the isolated `Project.toml` and `Manifest.toml`, oracle evidence, and every runnable/monitoring/assembly script in this directory.

R12 cleanup removed the fetched-and-verified 274M remote directory `/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--ltrg`; absence was confirmed at 2026-07-19T23:08:08Z. Local fetched evidence remains available.

Re-run the largest rung from the repository root:

```bash
campaigns/solvable-benchmark/cells/ising-2d-onsager--ltrg/submit_rung.sh ising-2d-onsager--ltrg-redo-validated-Dc1024 1024 8192 i64m512u 04:00:00 4 90 240 5e-4 8192
```
