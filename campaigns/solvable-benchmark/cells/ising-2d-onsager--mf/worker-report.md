# ising-2d-onsager x mf worker report

`status_runtime = COMPLETED`. At the largest completed rung, `L = 32768` (1073741824 explicit site fields), the T = 2 Weiss SCF gives internal energy per site `-1.833627909473506` against Onsager's `-1.7455645753125533` (relative error `0.05044977161339588`). Its magnetization is `0.9575040247448642` against `0.911319377877496` (relative error `0.050678881617698464`).

The calculation used H = -J sum_<ij> s_i s_j on a square torus, s_i = +/-1, J = k_B = 1, and T = 2. The assigned route was a direct real-space Curie-Weiss loop in Julia 1.11.6. Linear mixing was alpha = 0.3; convergence required both order residual below 1e-8 and free-energy change below 1e-10. Paramagnetic, positive/negative ferromagnetic, Neel, and stripe seeds were scanned at every rung, and the lowest converged free energy was retained.

At the largest rung all five seeds converged. The two ferromagnetic solutions are symmetry-degenerate and minimize the mean-field free energy. The selected residual is `2.783947405937681e-09` and its final free-energy change is `3.2944313943517045e-11`. Linearizing the same SCF equation gives `T_c^MF = 4` versus the exact `2.269185314213022`, the card's expected overestimate of ordering.

The completed ladder was `L = 8, 1024, 8192, 32768`. The largest run used `50.595555555555556` core-hours and `11384` wall-seconds. Doubling to `L = 65536` projects to `202.38222222222223` core-hours, so R3 terminates the ladder before submission. Total cell use was `54.06333333333333` core-hours; the cell fuse did not trip.

After all outputs and the cell-isolated Julia manifest were fetched and checked, cleanup job `10007907` removed `/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--mf` as required by R12.

Runnable entry point from this checkout, with Julia 1.11:

```bash
JULIA_NUM_THREADS=16 julia --project=campaigns/solvable-benchmark/cells/ising-2d-onsager--mf campaigns/solvable-benchmark/cells/ising-2d-onsager--mf/ising_mf.jl 8 /tmp/ising-mf-L8.json
```
