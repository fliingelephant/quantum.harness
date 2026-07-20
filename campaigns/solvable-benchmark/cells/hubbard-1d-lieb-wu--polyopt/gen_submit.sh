#!/usr/bin/env bash
# gen_submit.sh — generate a per-run sbatch from hubbard-run.sbatch with the given
# parameters baked in (sbatch --export=ALL can't carry them from a non-interactive
# submit), ship it to the remote cell dir, and submit via harness_slurm.sh.
#
# Usage: gen_submit.sh RUN L U ORDER CPUS WALL PARTITION [ORACLE_E0] [ORACLE_ED] [CS] [TS] [REFINE]
set -euo pipefail
RUN=$1 L=$2 U=$3 ORDER=$4 CPUS=$5 WALL=$6 PART=$7
E0=${8:-NaN} ED=${9:-NaN} CS=${10:-MF} TS=${11:-MMD} REF=${12:-0}

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
REMOTE=/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--polyopt
GENDIR="${HARNESS_GENDIR:-/private/tmp/claude-501/-Users-zhou-workflow-quantum-harness/3f8b9194-3c39-4d33-8b0b-1ed39992f6c0/scratchpad/gen}"
TMP="$GENDIR/${RUN}.sbatch"
mkdir -p "$GENDIR"

sed -E \
  -e "s|\{HUBBARD_RUN:-[^}]*\}|{HUBBARD_RUN:-${RUN}}|" \
  -e "s|\{HUBBARD_L:-[^}]*\}|{HUBBARD_L:-${L}}|" \
  -e "s|\{HUBBARD_U:-[^}]*\}|{HUBBARD_U:-${U}}|" \
  -e "s|\{HUBBARD_ORDER:-[^}]*\}|{HUBBARD_ORDER:-${ORDER}}|" \
  -e "s|\{HUBBARD_REFINEMENTS:-[^}]*\}|{HUBBARD_REFINEMENTS:-${REF}}|" \
  -e "s|\{HUBBARD_CS:-[^}]*\}|{HUBBARD_CS:-${CS}}|" \
  -e "s|\{HUBBARD_TS:-[^}]*\}|{HUBBARD_TS:-${TS}}|" \
  -e "s|\{HUBBARD_ORACLE_E0:-[^}]*\}|{HUBBARD_ORACLE_E0:-${E0}}|" \
  -e "s|\{HUBBARD_ORACLE_ED:-[^}]*\}|{HUBBARD_ORACLE_ED:-${ED}}|" \
  "$HERE/hubbard-run.sbatch" > "$TMP"

rsync -az "$HERE/hubbard_polyopt.jl" "$TMP" "hpc2:$REMOTE/"
export HARNESS_PROFILE_FILE="$REPO/skills/using-slurm/profiles/hpc2.toml"
( cd "$REPO" && bash scripts/harness_slurm.sh submit \
  --script "$REMOTE/${RUN}.sbatch" --partition "$PART" --time "$WALL" --cpus "$CPUS" )
