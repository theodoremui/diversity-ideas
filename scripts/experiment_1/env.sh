# Source from the repository root in Bash. Nothing downloads or submits here.
if [[ ! -f src/fact_shift/runs/run_provenance.py || ! -f uv.lock ]]; then
    echo 'Run source scripts/experiment_1/env.sh at the repository root.' >&2
    return 1
fi
umask 077
export E1_ROOT="$PWD"
export E1_BASE="$E1_ROOT/data/corpus/experiment_1"
export E1_MODE="${E1_MODE:-pilot}"
export E1_RUN_DIR="${E1_RUN_DIR:-$E1_BASE/$E1_MODE-01}"
if [[ "$E1_MODE" == pilot ]]; then
    export E1_PUBLICATIONS="${E1_PUBLICATIONS:-$E1_RUN_DIR/publications.csv}"
fi
export E1_SEED="${E1_SEED:-2027}"
export E1_RESIDENT_MODELS="${E1_RESIDENT_MODELS:-1}"
export E1_LOGS="$E1_BASE/logs"
export HF_HOME="${E1_HF_HOME:-$E1_BASE/cache/huggingface}"
export HF_HUB_CACHE="${E1_HF_CACHE:-$HF_HOME/hub}"
export HF_TOKEN_PATH="${E1_TOKEN_PATH:-$HOME/.cache/huggingface/token}"
export UV_CACHE_DIR="$E1_BASE/cache/uv"
export UV_PYTHON_INSTALL_DIR="$E1_BASE/cache/python"
export MPLCONFIGDIR="$E1_BASE/cache/matplotlib"
export MPLBACKEND=Agg PYTHONNOUSERSITE=1 TOKENIZERS_PARALLELISM=false JUPYTER_PLATFORM_DIRS=1
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_XET=1
export PATH="$E1_ROOT/.venv/bin:$HOME/.local/bin:$PATH"
mkdir -p "$E1_LOGS" "$MPLCONFIGDIR"
