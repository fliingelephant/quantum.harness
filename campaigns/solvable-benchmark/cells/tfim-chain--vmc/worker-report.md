# tfim-chain × vmc worker report

`status_runtime = COMPLETED`: the NetKet/JAX RBM VMC ladder completed L=8, 16, 32, 64, and 128 for the periodic Pauli-chain Hamiltonian `H = -J Σ σᶻᵢσᶻᵢ₊₁ - h Σ σˣᵢ` at `J = h = 1`. Every accepted rung used three independent seeds and passed the declared variance-decrease, seed-spread, tail-drift, and R̂ checks.

At the largest rung, L=128, `e0_per_site = -1.2689788842233272 ± 0.00014350546100707598` versus the exact finite-size oracle `-1.2732715032297468`, giving `rel_err = 0.003371330462930409`. The VMC value remains above the exact ground energy as required by the variational principle; its mean variance/site was `0.017330822573888058`, seed spread `0.0002942887450436693`, and max `R_hat = 1.004701604521141`.

NetKet emitted `InsufficientSamplesForSRWarning` from L=32 onward because the parameter count exceeded 1024 samples, and recommended its minSR driver. The run retained the method card's explicit `nk.VMC(..., preconditioner=SR)` code shape; changing drivers would have violated R4. The warning explains the rising cost and residual error and is preserved in the fetched Slurm logs.

L=128 consumed `46.78666666666667` core·h. Scaling its 33152 parameters to 131840 at L=256 projects `186.0628056628057` core·h, above the per-run cap, so R3 forbade the next submission. Cumulative `sacct` use was `76.44` core·h across eight submissions, including the cancelled/failed duplicate jobs 10006300, 10006382, and 10006496; the 200 core·h fuse was not tripped.

The cell directory contains the runnable VMC, submission, monitoring, assembly, and plotting scripts; the isolated `uv.lock` and environment exports; fetched rung manifests and Slurm logs; the raw `result.json`; and the ladder plot. Remote cell storage was deleted only after local parse, accounting, and plot verification. No commit was made.
