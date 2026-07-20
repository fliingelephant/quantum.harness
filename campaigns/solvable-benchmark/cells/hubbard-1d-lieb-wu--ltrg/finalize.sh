#!/usr/bin/env bash
# Fetch MAIN+DEEP frontier results, reconstruct correct grids from progress logs,
# run the combined tau->0 / Dc->inf / T^2->e0 analysis, and plot u(beta).
set -euo pipefail
REPO=/Users/zhou/workflow/qh-cells/hubbard-1d-lieb-wu--ltrg
CELL=$REPO/campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--ltrg
cd "$REPO"

for run in frontier-U4-main frontier-U4-deep; do
  HARNESS_CLUSTER_PROFILE=hpc2 scripts/harness_slurm.sh fetch "$run" 2>&1 | tail -2
done

python3 "$CELL/parse_progress.py" results/frontier-U4-main/progress.log > "$CELL/grid-main.csv"
python3 "$CELL/parse_progress.py" results/frontier-U4-deep/progress.log > "$CELL/grid-deep.csv"
echo "grid-main rows: $(wc -l < "$CELL/grid-main.csv"), grid-deep rows: $(wc -l < "$CELL/grid-deep.csv")"

cd "$REPO/.knowledge/solvable"
uv run --with numpy --with scipy --with matplotlib python "$CELL/combine_frontier.py" \
  --main "$CELL/grid-main.csv" --deep "$CELL/grid-deep.csv" --plot "$CELL/frontier_u_vs_beta.png"
