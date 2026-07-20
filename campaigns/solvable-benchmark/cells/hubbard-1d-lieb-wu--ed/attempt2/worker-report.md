# Worker report — hubbard-1d-lieb-wu × ED

`status_runtime: COMPLETED`. Matrix-free XDiag Lanczos reached **L=18**, fixed `N_up=N_down=9`, block dimension `2363904400`, with `E0/L=-0.5759016662968233` versus the thermodynamic Lieb-Wu value `-0.5737293678984545` (`rel_err=0.003786277154202124`).

## Setup and route

The run used `t=1`, `U=4`, periodic boundaries, half filling, and one ground-state eigenpair in the fixed spin-resolved particle-number sector. Translation and parity were deliberately unresolved, as preserved by the audit redo scope. XDiag v0.5.0 ran matrix-free `eig0` with `precision=1e-12`, `max_iterations=1000`, and `random_seed=42`.

## Ladder evidence

| L | D | E0/L | rel. error vs thermodynamic oracle | sacct core-h |
|---:|---:|---:|---:|---:|
| 6 | 400 | -0.6114510298121066 | 0.0657481803 | 0.0188888889 |
| 10 | 63504 | -0.5834322635769236 | 0.0169119732 | 0.04 |
| 12 | 853776 | -0.5766961302010226 | 0.00517101349 | 0.08 |
| 14 | 11778624 | -0.5777392217040199 | 0.00698910328 | 0.426666667 |
| 16 | 165636900 | -0.5759019357483320 | 0.0037867468 | 4.96 |
| 18 | 2363904400 | -0.5759016662968233 | 0.00378627715 | 75.3733333 |


The L=6 retry gives `E0/L=-0.6114510298121066`, matching the oracle's exact finite-L value to absolute error `5.484501741648273e-14`. Every completed rung matched its combinatorial block dimension; Hermiticity errors were below `1.2e-16`.

The first L=6 allocation failed at the installed-package boundary before diagonalization because XDiag v0.5.0 rejected the documented Electron `backend` argument. The three-argument Electron constructor was then used unchanged for every successful rung. The earlier Context7 outage and one false post-completion stall event are retained as structured deviations.

## Legal ladder endpoint

The measured L=18 run used `75.3733333333333` core-h. With `D18=2363904400`, `D20=34134779536`, and the method card's matvec work `z*D`, its measured `16959` s wall time projects L=20 to `272097.733333333` s on 16 cores, or `1209.32325925926` core-h. This exceeds the 100 core-h single-run cap, so L=20 was not submitted.

Total physics allocation use, including the failed smoke, was `81.01` core-h from `sacct CPUTimeRaw`; the 200 core-h fuse did not trip. All seven physics submissions were immediately status-checked, tailed to progress, and monitored through queue exit. The isolated Julia manifest was fetched and the exact remote cell environment was removed after verification.

Artifacts: `hubbard_ed.jl` is the runnable calculation; `hubbard-1d-lieb-wu--ed_run.sh` owns the isolated environment and flushed heartbeat; `result.json`, `accounting.tsv`, `monitor-events.jsonl`, and `run.log` carry the raw record; `ladder.png` plots energy and cost geometry.
