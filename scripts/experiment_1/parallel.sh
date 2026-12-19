#!/usr/bin/env bash
#SBATCH --job-name=e1-parallel
#SBATCH --partition=hai
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=384G
#SBATCH --gres=gpu:4
#SBATCH --time=2-12:00:00
#SBATCH --output=data/archive/experiment_1/logs/%x-%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submit from the repository root}"
source scripts/experiment_1/env.sh
export E1_STEP=parallel
export OMP_NUM_THREADS=4
exec .venv/bin/python -u -m scripts.experiment_1.parallel "$@"
