#!/usr/bin/env bash
# Run once inside a Slurm allocation, with the repository on shared scratch.
set -euo pipefail
: "${SLURM_JOB_ID:?Start a HAIC interactive allocation before installing packages}"
source scripts/experiment_1/env.sh
if ! command -v uv >/dev/null; then
    echo 'Install uv as described in HAIC.md, then rerun this script.' >&2
    exit 1
fi
export UV_PYTHON=3.12
uv sync --frozen --group dev
uv pip install --python .venv/bin/python --requirement scripts/experiment_1/haic.txt
uv pip check --python .venv/bin/python
.venv/bin/python -m ipykernel install --sys-prefix --name=e1-haic --display-name='Experiment 1 (HAIC)'
.venv/bin/python -m src.fact_shift.runs.cluster_runner data
