#!/usr/bin/env bash
#SBATCH --job-name=e1
#SBATCH --partition=hai
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --time=1-00:00:00
#SBATCH --output=data/corpus/experiment_1/logs/%x-%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Use sbatch from the repository root}"
source scripts/experiment_1/env.sh
export E1_STEP="${1:?Supply a notebook number or launcher step}"
task="$SLURM_JOB_ID"
if [[ -n "${SLURM_ARRAY_TASK_ID:-}" ]]; then
    task="${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID}"
fi
export E1_PROGRESS_FILE="$E1_LOGS/calls-$task.jsonl"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-4}"
echo "Job $SLURM_JOB_ID on $(hostname), run $E1_RUN_DIR, step $*"
if [[ "${1:-}" == fetch ]]; then
    export HF_HUB_OFFLINE=0
fi
exec .venv/bin/python -u -m src.fact_shift.runs.cluster_runner "$@"
