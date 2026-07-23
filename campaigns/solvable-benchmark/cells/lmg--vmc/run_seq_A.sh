# Job A: fused-operator validation + rate probes (16 cpus, <=1h).
# 1) N=200 fused with op_gate (expect-equality vs generic Ising on identical
#    samples) + full convergence -> compare to banked generic N=200.
# 2) N=1024 fused with op_gate + full convergence -> loop closure vs banked
#    generic N=1024 (rel_err 5.0e-7) and the oracle.
# 3) Rate probes N=2048/4096/8192 (5 iters) -> fit per-step scaling for the
#    frontier size choice.
set -x
python lmg_vmc.py --N 200  --ansatz symmref --op fused --op_gate --n_iter 150 --n_samples 4096 --n_chains 32 --lr 0.05 --lr_final 0.005 --diag_shift 0.01 --progress_every 25 --out fA_N200.json
python lmg_vmc.py --N 1024 --ansatz symmref --op fused --op_gate --n_iter 150 --n_samples 4096 --n_chains 32 --lr 0.05 --lr_final 0.005 --diag_shift 0.01 --progress_every 25 --save_params pf1024.mpack --out fA_N1024.json
python lmg_vmc.py --N 2048 --ansatz symmref --op fused --n_iter 5 --n_samples 4096 --n_chains 32 --lr 0.02 --progress_every 1 --n_samples_final 4096 --out probe_N2048.json
python lmg_vmc.py --N 4096 --ansatz symmref --op fused --n_iter 5 --n_samples 4096 --n_chains 32 --lr 0.02 --progress_every 1 --n_samples_final 4096 --out probe_N4096.json
python lmg_vmc.py --N 8192 --ansatz symmref --op fused --n_iter 5 --n_samples 4096 --n_chains 32 --lr 0.02 --progress_every 1 --n_samples_final 4096 --out probe_N8192.json
