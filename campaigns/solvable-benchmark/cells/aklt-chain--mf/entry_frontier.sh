#!/usr/bin/env bash
#SBATCH --job-name=aklt-mf-front
#SBATCH --output=/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mf/slurm-%j.out
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mf
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
WALL_S_TOTAL=10800          # matches sbatch --time=3:00:00
MEM_GB=${MEM_GB:-370}          # matches sbatch --mem
NCAP=30000000000            # hard frontier cap 3e10 sites
T0=$SECONDS
echo "host=$(hostname) alloc_cpus=${SLURM_CPUS_PER_TASK:-?} start=$(date -Is)"
PY=.venv/bin/python

echo "=== sanity rung: L=1e6 inplace must give -1/3 before the big allocation ==="
srun --unbuffered $PY -u aklt_mf_frontier.py --L 1000000 --threads 16 \
    --chunk 250000 --mode inplace --maxit 5 --out sanity_L1e6.json
$PY - <<'EOF'
import json
d = json.load(open("sanity_L1e6.json"))
assert abs(d["e_per_site"] + 1.0/3.0) < 1e-12, d["e_per_site"]
assert d["scf_residual_max_change"] < 1e-9
print("sanity rung OK: e0 = -1/3, SCF residual", d["scf_residual_max_change"], flush=True)
EOF

echo "=== calibration rung on THIS node: L=1e9 inplace (bandwidth canary) ==="
srun --unbuffered $PY -u aklt_mf_frontier.py --L 1000000000 --threads 16 \
    --chunk 2000000 --mode inplace --maxit 5 --out rung_L1e9.json

# self-size the frontier from the measured on-node per-site cost:
#   N = min( 0.72 * wall_remaining / per_site , (MEM_GB-40GB workspace)*1e9/24 , NCAP )
ELAPSED=$SECONDS
FRONTIER_L=$($PY - "$ELAPSED" "$WALL_S_TOTAL" "$MEM_GB" "$NCAP" <<'EOF'
import json, sys
elapsed, wall, memgb, ncap = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
d = json.load(open("rung_L1e9.json"))
assert abs(d["e_per_site"] + 1.0/3.0) < 1e-12
per_site = d["wall_s"] / d["L"]
t_rem = wall - elapsed - 180                    # 3-min shutdown margin
n_wall = int(0.72 * t_rem / per_site)
n_mem = int((memgb - 40) * 1e9 / 24)
n = min(n_wall, n_mem, ncap)
n = max(n - n % 200_000_000, 2_000_000_000)     # round to 2e8, floor 2e9
print(n)
print(f"sizing: rung_wall={d['wall_s']:.1f}s per_site={per_site:.3e}s "
      f"t_rem={t_rem}s n_wall={n_wall:.3e} n_mem={n_mem:.3e} -> N={n:.3e}",
      file=sys.stderr)
EOF
)
echo "self-sized FRONTIER_L=$FRONTIER_L"

echo "=== FRONTIER: L=$FRONTIER_L inplace (24 B/site), Neel seed, 16 threads ==="
srun --unbuffered $PY -u aklt_mf_frontier.py --L "$FRONTIER_L" --threads 16 \
    --chunk 2000000 --mode inplace --maxit 8 --progress-every 1 \
    --out result_frontier.json
echo "end=$(date -Is)"
