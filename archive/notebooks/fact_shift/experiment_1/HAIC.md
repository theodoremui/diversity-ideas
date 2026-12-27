# Run Experiment 1 on Stanford HAIC

> **Archived guide.** The notebooks and launch scripts below are available at commit `87fb871`.

The eight-event pilot runs notebooks **01–06**. Slurm saves the executed notebooks and data on HAIC scratch. You can disconnect after submitting a job.

## 1. Upload once from your Mac

From the repository root, replace `your_sunetid` below. Connect to Stanford’s full-tunnel VPN if off campus. The private bundle includes the code, notebooks and nine newspaper extracts. HAIC downloads the model weights separately.

```bash
export SUNET=your_sunetid
export HOST="$SUNET@haic.stanford.edu"
uv run --frozen --group dev python -m scripts.experiment_1.package
scp data/corpus/experiment_1/haic-private.tar.gz "$HOST:/hai/scratch/$SUNET/"
ssh "$HOST"
```

## 2. Set up HAIC once

On the **login node**, replace `your_project_account` with your Slurm account. Request a compute node for installation.

```bash
export E1_ACCOUNT=your_project_account
cd "/hai/scratch/$USER"
mkdir -m 700 e1-haic
cd e1-haic
srun --account="$E1_ACCOUNT" -p hai-interactive --gres=gpu:1 --cpus-per-task=4 --mem=96G --time=02:00:00 --pty bash
```

Once the **compute shell** opens, run the following. Sign in with a Hugging Face account that has [Gemma access](https://huggingface.co/google/gemma-3-27b-it). Enter your read token at the prompt. The last command returns you to the login node.

```bash
cd "/hai/scratch/$USER/e1-haic"
tar -xzf ../haic-private.tar.gz
source scripts/experiment_1/env.sh
command -v uv || python3 -m pip install --user uv
bash scripts/experiment_1/setup.sh
HF_HUB_OFFLINE=0 .venv/bin/hf auth login
exit
```

## 3. Submit the pilot from the login node

Start here whenever you reconnect. Replace the account name.

```bash
cd "/hai/scratch/$USER/e1-haic"
export E1_ACCOUNT=your_project_account
source scripts/experiment_1/env.sh
SUBMIT=./scripts/experiment_1/submit.sh
```

**Submit one job at a time.** Each command returns a job ID. Use `sacct -j JOB_ID --format=JobID,State,ExitCode` to check its status. Wait for `COMPLETED` before starting the next job. If a job times out, repeat its command to resume from saved responses.

| Step | Command |
| --- | --- |
| Download the models once | `"$SUBMIT" fetch` |
| 01 · Screen articles | `"$SUBMIT" 01 --time=2-12:00:00` |

**01 pauses for source review.** If Slurm reports `FAILED` with exit code `3:0` and `$E1_LOGS/e1-01-JOB_ID.log` says `REVIEW PENDING`, complete the publication decisions in 01’s source review instructions (`01_sample_events.ipynb`). Keep the IDs and passages intact. Save the completed CSV at `$E1_PUBLICATIONS`.

```bash
cp -n "$E1_RUN_DIR/review_queue.csv" "$E1_PUBLICATIONS"
nano "$E1_PUBLICATIONS"
```

| Step | Command |
| --- | --- |
| 01 · Resume and save the event order | `"$SUBMIT" 01 --time=2-12:00:00` |
| 02 · Build eight pairs of briefs | `"$SUBMIT" 02` |
| 03 · Generate 1,024 editorials | `"$SUBMIT" 03` |
| 04 · Label arguments and run calibration | `"$SUBMIT" 04 --time=2-12:00:00` |
| 05 · Calculate the effects | `"$SUBMIT" 05` |
| 06 · Produce the pilot report | `"$SUBMIT" 06 --time=2-12:00:00` |

### Parallel results after 02

After 02 completes, the parallel launcher can run 03–06 in one allocation on one node. On an existing HAIC install, copy only the two new launchers from your Mac. Replace `your_sunetid` with your SUNet ID.

```bash
export SUNET=your_sunetid
scp scripts/experiment_1/{parallel.py,parallel.sh} \
  "$SUNET@haic.stanford.edu:/hai/scratch/$SUNET/e1-haic/scripts/experiment_1/"
```

On the login node, with the usual run directory and account set, submit the parallel job in place of separate 03–06 submissions.

```bash
sbatch --account="$E1_ACCOUNT" scripts/experiment_1/parallel.sh
```

The default requests four GPUs. If two can start sooner, pass `--gres=gpu:2 --cpus-per-task=8 --mem=192G` before the script path. Use the GPU type spelling shown by HAIC if you need a specific type. The launcher records its hash with the job metadata and reuses each response in the notebook cache. If it times out, resubmit the same command.

Watch for **Primary tables are ready** in the job log. At that point you can read `results.parquet`, `effects.parquet`, and `images/events.svg` while calibration and rescoring run. To release the GPUs at that point, add `--primary-only` after the script path when submitting the job. Submit again without that flag to finish the calibrated report using the saved calls. For the pilot decision, follow the README once 06 finishes.

## 4. Keep the results

The full pilot is in `/hai/scratch/$USER/e1-haic/data/corpus/experiment_1/pilot-01/`. Keep this folder intact, including `calls/` for restarts. Logs are in `$E1_LOGS`.

To save a private copy of the main results, run this **on your Mac** from the repository root. The model weights stay on HAIC.

```bash
export SUNET=your_sunetid
RUN="$SUNET@haic.stanford.edu:/hai/scratch/$SUNET/e1-haic/data/corpus/experiment_1/pilot-01"
umask 077
mkdir -p data/corpus/experiment_1/haic-results
scp -r "$RUN/notebooks" "$RUN/report.md" "$RUN/results.parquet" "$RUN/effects.parquet" \
  "$RUN/images" data/corpus/experiment_1/haic-results/
```

For the pilot decision, 64-event study and separate notebook 07, see [next steps in the README](README.md#pilot--0106).
