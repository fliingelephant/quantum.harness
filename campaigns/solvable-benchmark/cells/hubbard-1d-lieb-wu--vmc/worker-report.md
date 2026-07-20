# Hubbard 1D Lieb–Wu × VMC worker report

`status_runtime = FAILED`: the RBM VMC ladder passed its declared convergence gates at L=6 and L=12, then hit a reproducible convergence hard wall at L=24 after the NetKet card's SR-stability and sampler-decorrelation remedies.

## Fixed setup

- Hamiltonian: `H = −t Σᵢσ(c†ᵢσ cᵢ₊₁σ + h.c.) + U Σᵢ nᵢ↑nᵢ↓`, with `t=1`, `U=4`.
- Periodic chain, half filling, `N↑=N↓=L/2`.
- Headline observable: energy per site against the Lieb–Wu thermodynamic oracle `e₀ = −0.5737293678984545`.
- Method: complex RBM (`α=2`) VMC, particle-conserving `MetropolisFermionHop`, SGD plus stochastic reconfiguration, three independent seeds.
- Software: NetKet 3.22.3, JAX 0.11.0, CPU backend with 64-bit precision in a cell-owned uv environment.

## Ladder evidence

| L | Slurm job | VMC energy/site ± combined SE | Relative error vs L→∞ | Convergence facts |
|---:|---:|---:|---:|---|
| 6 | 10009004 | −0.6088753144 ± 0.0007233826 | 0.0612587545 | passed; max drift 0.00519848, max R̂ 1.00252 |
| 12 | 10009018 | −0.5710000418 ± 0.0005112885 | 0.0047571665 | passed; max drift 0.00126729, max R̂ 1.00278 |
| 24 | 10009125 | −0.5362526340 ± 0.0022465950 | 0.0653212752 | failed; max drift 0.0198010, max R̂ 1.12803 |
| 24, remedied | 10011696 | −0.5141857004 ± 0.0113543271 | 0.1037835447 | failed; seed spread 0.0263656, max drift 0.0264135, max R̂ 1.21521 |

The L=6 thermodynamic comparison includes a known finite-size shift. Against the finite-L=6 ED ground-state value `−0.6114510298`, the VMC relative error is `0.0042124639`, and its energy remains above the exact finite-system ground state as required variationally.

The L=24 remedy increased the SR diagonal shift from 0.01 to 0.1, doubled the chains to 32, doubled the Markov sweep to `4L`, and doubled per-chain burn-in to 32. Variance decreased from initialization for every seed, but the aggregate failed three predeclared gates: seed spread `<0.02`, tail drift `<0.01`, and R̂ `<1.1`. Under R3 this evidenced hard wall terminates the ladder before L=48.

## Accounting and monitoring

- Five submissions including one cancelled resource-request correction.
- Total `CPUTimeRaw = 92032 s = 25.5644444444 core·h`.
- Largest actual run: `14.1066666667 core·h`; largest request: `24.0 core·h`; fuse not tripped.
- Every submission records its queue state, pending reason, `PD→R` transition, progress tails, timeline, and final scheduler facts in `result.json` and `monitor-events.jsonl`.
- Remote cell environment and fetched result directories were deleted after verification; the shared uv cache was left intact.

## Reproduction artifacts

The cluster entrypoint is `hubbard-1d-lieb-wu--vmc-run.sh`; the physics program is `hubbard_vmc.py`; exact environments are pinned in `pyproject.toml`, `uv.lock`, and `requirements.txt`. A rung is shipped with:

```bash
./submit_rung.sh <run-id> <partition> <walltime> <cpus>
```

The ladder figure uses circles for passed gates and crosses for failed convergence. Error bars are the combined standard error from final Monte Carlo estimates and between-seed dispersion.

## Extension (size-first bisection, concluded)

The salvaged extension rungs are verified and recorded: **L=18 (job 10015355) passed all four gates** (`e/site = −0.5455176 ± 0.0023890`, rel. err `0.04917` vs the thermodynamic Lieb–Wu oracle, spread 0.00605, drift 0.00623, R̂ 1.0455), while L=20 (job 10015474) failed spread and R̂ — both driven by one stuck seed (1234, τ ≈ 9.9). Because a single seed-fragile draw is weak frontier evidence, one independent three-seed confirmation (job 10015822, seeds 4567/5678/6789, 3.74 core·h) reran the exact remedied protocol: it failed again, this time on tail drift (0.01759 > 0.01) with spread and R̂ passing — two independent L=20 failures through different gates make the wall robust, so no L=22 attempt. Final bracket: **largest passing L = 18, smallest failing L = 20** (width 2). Cumulative spend 39.12 core·h; both remote roots cleaned after fetch; `status_runtime` remains FAILED per directive (the L=24 wall stands; the extension sharpens where it is).
