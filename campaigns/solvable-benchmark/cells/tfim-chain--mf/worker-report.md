# tfim-chain × mf worker report

`status_runtime = COMPLETED`. At the largest completed rung, `L = 1073741824`,
the zero-temperature Weiss SCF result is `e0_per_site = -1.2499999990674644`
against the exact finite-size value `-1.2732395447351628`, giving relative error
`0.018252296485601425`. The selected product state has
`mean_abs_mz = 0.866025404926724`.

The calculation used the oracle convention
`H = -J sum_i sigma_z(i) sigma_z(i+1) - h sum_i sigma_x(i)` with Pauli operators,
PBC, and `J = h = 1`. The assigned route was a direct real-space Weiss
mean-field loop in Julia 1.11.6. Linear mixing was `alpha = 0.3`; convergence
required both order residual below `1e-8` and energy change below `1e-10`.
Paramagnetic, positive/negative ferromagnetic, and Neel seeds were scanned at
every rung, and the lowest converged energy was retained.

At the largest rung all four seeds converged. The two ferromagnetic solutions
were symmetry-degenerate at `e0_per_site = -1.2499999990674644`; the
paramagnetic and collapsed Neel solutions both had `e0_per_site = -1`. The
selected seed finished with order residual `3.4268533566361725e-9` and energy
change `6.183076273202914e-11`. Its energy remains above the exact ground-state
energy, satisfying the method card's variational upper-bound check. The nonzero
mean-field order at the exact one-dimensional critical point reflects the
card's stated overestimate of order, not an SCF failure.

The successful ladder was `L = 8`, `1048576`, `67108864`, and `1073741824`.
The largest run used `243040` CPU-seconds (`67.5111111111111` core-hours),
`15190` wall-seconds, and `18001592K` peak RSS. Doubling to `L = 2147483648`
projects to `135.0222222222222` core-hours, so R3 terminates the ladder before
submission. Total cell use, including the failed smoke attempt, was
`71.89666666666666` core-hours; the cell fuse did not trip.

One retry is recorded: job `10006388` completed SCF but failed while lowering a
timestamp-format expression during JSON serialization
(`slurm-10006388_1.out:40`). The serialization was corrected and the full
method-identical `L = 8` smoke run succeeded as job `10006397`.

Runnable entry point from this checkout, with Julia 1.11:

```bash
JULIA_NUM_THREADS=16 julia --project=campaigns/solvable-benchmark/cells/tfim-chain--mf campaigns/solvable-benchmark/cells/tfim-chain--mf/tfim_mf.jl 8 /tmp/tfim-mf-L8.json
```
