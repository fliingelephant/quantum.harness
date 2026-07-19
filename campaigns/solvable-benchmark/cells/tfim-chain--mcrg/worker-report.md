# tfim-chain × mcrg worker report

`status_runtime = COMPLETED`: the MCRG ladder terminated legally at the next-rung budget boundary. The audited redo preserved GPU jobs 10006399/10006554, explicitly selected the card-legal JAX CPU platform, and completed L=9 smoke job 10006686 on 64-core `i64m512u` in 41 s (`CPUTimeRaw = 2624 s`).

The smoke measured 181973.42810294268 flips/s after a 1.7561792749911547 s compile. Its deliberately short 12-step trajectory was not converged (`gradient_per_site = 0.7334036827087402`), so the resulting e0 = -1.5610796213150024 ± 0.04637715220451355 versus exact -1.2797267740319187 (`rel_err = 0.21985384145449338`) is raw smoke evidence, not a production estimate.

The smallest production rung, L=18, needs at least 26521 scripted sweeps = 6599273472 flips. At the measured CPU rate this projects to 36265.03902683407 s and 644.7118049214946 requested core·h on 64 CPUs, exceeding the 100 core·h cap before any card-prescribed extension toward 3000 optimizer steps. R3 therefore forbade submission. Actual cumulative `sacct` use across all three jobs was 3.6977777777777776 core·h; the 200 core·h fuse was not tripped.

Artifacts include the runnable JAX MCRG code, CPU/GPU environment locks, fetched smoke manifest and Slurm log, raw record JSON, and ladder plot. The exact remote run directory was deleted after fetch verification; no commit was made.
