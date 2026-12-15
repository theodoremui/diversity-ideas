#!/usr/bin/env bash
# Usage: scripts/experiment_1/submit.sh 03 [extra sbatch options]
set -euo pipefail
source scripts/experiment_1/env.sh
: "${E1_ACCOUNT:?Set E1_ACCOUNT to your HAIC Slurm project account}"
step="${1:?Specify a notebook number or a step in HAIC.md}"
shift
options=(--account="$E1_ACCOUNT" --job-name="e1-$step")
case "$step" in
    data|fetch|verify|preview|05|decide|00) gpu=no ;;
    01|02|03|04|06|07|screen|smoke) gpu=yes ;;
    *) echo "Unrecognized step: $step" >&2; exit 2 ;;
esac
if [[ "$E1_MODE" == practice || "${E1_CACHE_ONLY:-0}" == 1 || ( "$step" == 01 && "$E1_MODE" == study ) ]]; then
    gpu=no
fi
memory=16G
resources=""
if [[ "$gpu" == yes ]]; then
    resources=gpu:1
    memory=96G
fi
for flag in "$@"; do
    case "$flag" in
        --mem=*|--mem) memory="" ;;
        --gres=*|--gres) resources="" ;;
        --array=*|--array) options+=(--output="$E1_LOGS/%x-%A_%a.log") ;;
    esac
done
if [[ -n "$resources" ]]; then options+=(--gres="$resources"); fi
if [[ -n "$memory" ]]; then options+=(--mem="$memory"); fi
# Extra flags such as --time, --array and --dependency are arguments to sbatch.
exec sbatch "${options[@]}" "$@" scripts/experiment_1/job.sh "$step"
