# aklt-chain × mps — worker report

**Result — largest size = the THERMODYNAMIC LIMIT (L=∞), machine-exact.** The AKLT spin-1 ground state is an *exact* bond-dimension-2 valence-bond-solid MPS, so VUMPS on a 1-site uniform cell at D=2 reaches L=∞ directly and reproduces every oracle observable: e₀/site = −2/3 (rel_err 5.0e-16), ⟨SᶻSᶻ⟩₁ = −4/9 (3.7e-16), ⟨SᶻSᶻ⟩₂ = 4/27 (1.7e-15), string order = −4/9 (1.6e-15), plus bonus ξ = 1/ln3 = 0.9102 and the SPT fingerprint (Schmidt spectrum exactly {0.707, 0.707}).

**D is a cost knob, not an accuracy knob** (like toric-code--peps): the VUMPS D-series 2→8 leaves e₀ flat at −2/3 (rel_err ~1e-16) with exactly 2 non-zero Schmidt values at every D; finite DMRG gives E = −2(L−1)/3 *exactly* at L = 8, 32, 128, 512 (rel_err ≤2.5e-15, wall linear in L) — so the finite axis is unbounded and there is no accuracy frontier to push.

**Method/software:** MPSKit.jl 0.13.13 + MPSKitModels.jl 0.4.7 + TensorKit.jl 0.17.1 (Julia 1.11.6), per method-mps → using-mpskit. Hamiltonian built manually as h = S·S + ⅓(S·S)² to guarantee the oracle convention; correlators read from the D=2 transfer matrix, replicating the oracle math. Scripts: `aklt_mps.jl` (compute), `run_validate.sbatch`/`run_frontier.sbatch`, `assemble_result.py`, `plot_aklt.py`; figure `aklt_mps.png`.

**Compute:** two hpc2 `debug`-partition jobs, 4 cores each — bug-gate 10019821 (independent D=2 + L=8, all oracle observables machine-exact) then frontier 10019838 (D-series + L-ladder). **Total 0.50 core·h** of the 200 core·h budget (largest single run 0.25 core·h). Physics is sub-second; walls are one-time Julia JIT. Remote workdir deleted after fetch.
