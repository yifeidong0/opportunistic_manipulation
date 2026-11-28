#!/usr/bin/env bash
# Phase 3.11b GPU chain (ONE guarded unit on the GPU env; resumable: a finished model is skipped). For each ladder level in order: train the
# tick model on its nested play subset (scripts/v311b/train311s.py), then append its closed-loop jobs (jobs/q311b_eval.txt) and offline-metric
# jobs (jobs/q311b_off.txt) and make sure both CPU queues are running.
#   scripts/guard/launch.sh g311b_chain 12G --env opman_gpu -- bash scripts/v311b/chain311b.sh
set -u
export PYTHONPATH=src OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.6
ensure_queues() {
  systemctl --user is-active --quiet bdex-q311b_eval || scripts/guard/launch.sh q311b_eval 1G -- python scripts/guard/queue.py jobs/q311b_eval.txt --parallel 11 --global-prefix p311b --min-free-gb 5
  systemctl --user is-active --quiet bdex-q311b_off || scripts/guard/launch.sh q311b_off 1G -- python scripts/guard/queue.py jobs/q311b_off.txt --parallel 11 --global-prefix p311b --min-free-gb 5
}
python scripts/v311b/mkoff311b.py x100 results/phase_3_8/models/l1_38b_all
python scripts/v311b/mkoff311b.py hist38b results/phase_3_8/models/l1_38b
python scripts/v311b/mkjobs311b.py ours_x100
ensure_queues
for L in "x0p01 0.0001" "x1 0.01" "x10 0.1" "x0p1 0.001" "x2 0.02" "x0p5 0.005"; do
  set -- $L; T=$1; F=$2; M=results/phase_3_11b/models/l1_$T
  if ! grep -q '"finished": true' $M/train_state.json 2>/dev/null; then
    echo "$(date +%H:%M:%S) train $T frac $F"; python scripts/v311b/train311s.py --frac $F --out $M || { echo "train $T FAILED"; continue; }
  fi
  echo "$(date +%H:%M:%S) trained $T"
  python scripts/v311b/mkoff311b.py $T $M; python scripts/v311b/mkjobs311b.py ours_$T; ensure_queues
done
echo "$(date +%H:%M:%S) chain done"
