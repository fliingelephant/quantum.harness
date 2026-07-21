# aklt-chain--vmc — worker report

COMPLETED. Frontier L=16: e0/site = -0.62227 vs oracle -2/3, rel_err 6.66e-2 (variational gap; R_hat 1.04), slurm 10021802 — RBMMultiVal(alpha=2) NQS + minSR in NetKet 3.22.3, exchange sampler in Sz=0; converged reference L=8 rel_err 3.30e-2 (slurm 10020647). Bug gate: NetKet H matched oracle E0 and gap to 1e-13 by ED.
The ~3e-2 -> ~6.7e-2 growth of the per-site gap from L=8 to L=16 at fixed width is the measured RBM limit for the Haldane-phase sign structure (energy converges far better than szsz correlators, also recorded).
Compute: 23.70 core-h slurm (6 jobs: 10020451, 10020583, 10020593, 10020647, 10021196, 10021802 — incl. two cancelled-after-running L=8 debugging runs; all via harness_slurm.sh, debug partition — only reachable slot; non-debug saturated ~2 days all session) + ~9.5 core-h-equivalent local recipe-tuning probes (recorded process deviation). L=24 not attempted: needs > 30-min wall, none reachable.
Artifacts: result.json, run.log, aklt_vmc.py + job_*.sh, front_L16r.json / front_L16.json / cal_L8_lr0.02.json, slurm-logs/.
