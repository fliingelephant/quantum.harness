#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 10 || $# -gt 12 ]]; then
    echo "usage: $0 RUN_ID L STEPS SWEEPS_PER_STEP MEASUREMENT_SWEEPS MU PARTITION WALLTIME CPUS SEED [cpu|gpu] [walkers]" >&2
    exit 2
fi

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${CELL_DIR}/../../../.." && pwd)"
RUN_ID="$1"
L="$2"
STEPS="$3"
SWEEPS_PER_STEP="$4"
MEASUREMENT_SWEEPS="$5"
MU="$6"
PARTITION="$7"
WALLTIME="$8"
CPUS="$9"
SEED="${10}"
PLATFORM="${11:-cpu}"
WALKERS="${12:-16}"
REMOTE_REPO="hpc2:/hpc2hdd/home/hzhou361/quantum.harness"
ENV_FILE="${CELL_DIR}/env-${RUN_ID}.env"

python3 - "${ENV_FILE}" "${RUN_ID}" "${L}" "${STEPS}" "${SWEEPS_PER_STEP}" "${MEASUREMENT_SWEEPS}" "${MU}" "${SEED}" "${PLATFORM}" "${WALKERS}" <<'PY'
import pathlib
import sys

path, run_id, size, steps, sweeps, measurement, mu, seed, platform, walkers = sys.argv[1:]
progress = max(1, int(steps) // 30)
measure_progress = max(1, int(measurement) // 25)
content = f'''RUN_ID={run_id!r}
L={int(size)}
WALKERS={int(walkers)}
STEPS={int(steps)}
SWEEPS_PER_STEP={int(sweeps)}
MEASUREMENT_SWEEPS={int(measurement)}
MU={float(mu):.12g}
KC=0.436
SEED={int(seed)}
PROGRESS_EVERY={progress}
MEASURE_PROGRESS_EVERY={measure_progress}
JAX_PLATFORM={'cuda' if platform == 'gpu' else 'cpu'}
UV_EXTRA={'cuda12' if platform == 'gpu' else 'none'}
'''
pathlib.Path(path).write_text(content)
PY

rsync -az "${CELL_DIR}/vmcrg.py" "${REMOTE_REPO}/scripts/ising-2d-onsager--mcrg_vmcrg.py"
rsync -az "${CELL_DIR}/pyproject.toml" "${REMOTE_REPO}/scripts/ising-2d-onsager--mcrg_pyproject.toml"
rsync -az "${CELL_DIR}/ising-2d-onsager--mcrg_run.sbatch" "${REMOTE_REPO}/scripts/ising-2d-onsager--mcrg_run.sbatch"
REMOTE_ENV="/hpc2hdd/home/hzhou361/quantum.harness/scripts/ising-2d-onsager--mcrg_env-${RUN_ID}.env"
rsync -az "${ENV_FILE}" "hpc2:${REMOTE_ENV}"
ssh hpc2 "mkdir -p /hpc2hdd/home/hzhou361/quantum.harness/results/${RUN_ID}"

cd "${REPO_ROOT}"
SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
if [[ "${PLATFORM}" == "gpu" ]]; then
    GRES=" --gres=gpu:1"
else
    GRES=""
fi
OUTPUT="$(scripts/harness_slurm.sh submit \
    --script scripts/ising-2d-onsager--mcrg_run.sbatch \
    --partition "${PARTITION}" --time "${WALLTIME}" --cpus "${CPUS}" \
    --extra "--job-name=${RUN_ID} --output=results/${RUN_ID}/slurm-%j.out${GRES}")"
printf '%s\n' "${OUTPUT}"
JOB_ID="$(printf '%s\n' "${OUTPUT}" | awk '/^job_id:/{print $2}')"
test -n "${JOB_ID}"
scripts/harness_slurm.sh status "${JOB_ID}"
python3 - "${CELL_DIR}" "${RUN_ID}" "${L}" "${JOB_ID}" "${PARTITION}" "${WALLTIME}" "${CPUS}" "${SUBMITTED}" <<'PY'
import json
import pathlib
import sys

cell_dir, run_id, size, job, partition, walltime, cpus, submitted = sys.argv[1:]
payload = {
    "run_id": run_id, "size": int(size), "slurm_job": int(job),
    "partition": partition, "walltime_request": walltime,
    "cpus": int(cpus), "submitted": submitted,
}
(pathlib.Path(cell_dir) / f"submission-{job}.json").write_text(json.dumps(payload, indent=2) + "\n")
PY
