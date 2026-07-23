# symmref (combinatorial-reference) ansatz, COLD start, ascending ladder.
# If the Dicke reference removes the entropic pull, convergence is fast and
# N-independent even without warm-start/polarize. N=200 first = API smoke.
set -x
python lmg_vmc.py --N 200  --ansatz symmref --n_iter 150 --n_samples 4096 --n_chains 32 --lr 0.05 --lr_final 0.005 --diag_shift 0.01 --progress_every 25 --save_params p200.mpack --out conv_N200.json
python lmg_vmc.py --N 800  --ansatz symmref --n_iter 150 --n_samples 4096 --n_chains 32 --lr 0.05 --lr_final 0.005 --diag_shift 0.01 --chunk_size 2048 --progress_every 25 --save_params p800.mpack --out conv_N800.json
python lmg_vmc.py --N 1024 --ansatz symmref --n_iter 150 --n_samples 4096 --n_chains 32 --lr 0.05 --lr_final 0.005 --diag_shift 0.01 --chunk_size 1024 --progress_every 25 --save_params p1024.mpack --out conv_N1024.json
