#!/usr/bin/env bash
# Phase 5.4 ensemble training + offline gate (Phase 5.2 recipe: Ens52 w512 x 5, depth 3, pose weight 2, 6,000 steps, route descriptor).
#   TAG=<model tag> RUNS="<run dir> ..." bash scripts/v54/wm54.sh      (GPU env opman_gpu; resumable: train52 resumes ckpt.pt, gate skips done rows)
set -eu; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman_gpu
export PYTHONPATH=src OPLAY_DEVICE=cuda OMP_NUM_THREADS=4
D=results/phase_5_4/wm/data/$TAG; MD=results/phase_5_4/wm/models; mkdir -p $D $MD
for r in $RUNS; do ln -sfn "$(realpath $r)" "$D/$(basename $r)"; done
EXTRA=${EXTRA:-}
if [ ! -f $MD/$TAG/best.pt ] || [ ! -f $MD/$TAG/metrics.json ]; then
  echo "$(date +%H:%M:%S) train $TAG on $RUNS"; python scripts/v52/train52.py --roots $D --out $MD/$TAG --h 512 --depth 3 $EXTRA
fi
for e in results/phase_5_4/runs/eval/Balanced54_s9 results/phase_5_4/runs/eval/Uniform54_s9; do until [ -f $e/index.json ] && grep -q '"status": "COMPLETE"' $e/index.json; do sleep 30; done; done   # the sealed set is frozen on first use: never from a partial collection
echo "$(date +%H:%M:%S) gate $TAG"; python scripts/v54/gate54.py --eval-roots results/phase_5_4/runs/eval --set eval --models ens52:$MD/$TAG:best ${BASELINES:+--baselines}
echo "$(date +%H:%M:%S) done $TAG"
