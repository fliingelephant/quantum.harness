# ising-2d-onsager × qmc worker report

`status_runtime = COMPLETED`. The fixed model was sampled at the exact critical temperature T_c = 2.269185314213022 on square L×L tori with H = −Σ⟨ij⟩sᵢsⱼ, J = k_B = 1. The headline observable is the internal energy per site against Onsager's thermodynamic value u(T_c) = −√2 = −1.4142135623730951.

## Method and software

The target is a classical Boltzmann ensemble, so the QMC stack's canonical Carlo.jl `AbstractMC` Ising implementation was used: one sweep is L² uniformly random single-spin Metropolis proposals, with right/up bonds counted once in the energy estimator. This is the selected `using-sse` tool card's documented non-SSE classical route; the method-card boundary is preserved as a structured R4 deviation rather than hidden. Carlo.jl 0.3.4 supplied MPI chains, checkpointing, binning, autocorrelation estimates, and jackknife errors; StochasticSeriesExpansion.jl 0.1.2 was pinned and smoke-tested as the selected stack.

## Ladder evidence

| L | run | u/N | sigma | relative error vs −√2 | τ_E (saved bins) | actual core·h |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 10006924 | −1.5672959184 | 0.0076308679 | 0.108245 | 0.0000 | 0.022778 |
| 16 | 10006928 | −1.4549317853 | 0.0021373393 | 0.028792 | 0.0000 | 0.164444 |
| 64 | 10006931 | −1.4234113996 | 0.0022828921 | 0.006503 | 0.8416 | 0.208889 |
| 256 | 10006939 | −1.4164488614 | 0.0009512286 | 0.001580 | 2.7666 | 16.124444 |
| 256 refined | 10007129 | −1.4165226282 | 0.0003548000 | 0.001633 | 0.1764 | 24.213333 |

The first L=256 run did not satisfy the card's bin-decorrelation rule. Increasing the bin length from 6,400 to 25,600 sweeps and the measurement budget from 2.56×10⁶ to 1.024×10⁷ aggregate sweeps reduced τ_E below one saved bin and provided the accepted maximum-size estimate. All completed runs had average sign 1.

## Legal termination and accounting

Total `sacct` CPUTimeRaw was 147,356 core-seconds = 40.932222 core-hours, including the failed environment diagnostic. The largest run used 24.213333 core-hours; no single request exceeded 96 core-hours and the 200 core-hour fuse did not trip. Advancing L=256→1024 while preserving both L² sites per sweep and the L² critical-sampling budget projects 24.213333×256 = 6,198.613333 core-hours, so the next rung is forbidden by R2 and the ladder terminates legally under R3.

Job 10006890 failed before physics because sourced rung variables were not exported to MPI ranks; exporting the existing environment fixed the launch boundary without changing the algorithm or parameters. Monitoring records include every initial queue check, the `MaxJobsPerAccount` pending reason, PD→R transitions, fetched progress pulses, and terminal events. Direct read-only SSH was needed only where the wrapper lacks live CPU/process and CPUTimeRaw operations, recorded as deviations.

The remote 715 MB cell run directory was removed after fetch and verification. Reproduce submissions with `./submit_rung.sh <env-file> <partition> <walltime> <cpus>` from this directory; the final plot is `ladder.png`.
