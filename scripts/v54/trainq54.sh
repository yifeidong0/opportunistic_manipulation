#!/usr/bin/env bash
# Sequential Phase 5.4 GPU trainings (one GPU job at a time) + offline gate: JOBS="tag|data_tag|train54 flags (',' for spaces) ...".
# data_tag = a directory under results/phase_5_4/wm/data (symlinks to play / branch runs). Resumable (train54 resumes ckpt.pt; gate skips done rows).
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman_gpu; export PYTHONPATH=src OPLAY_DEVICE=cuda OMP_NUM_THREADS=4
MD=results/phase_5_4/wm/models
# optional: WAIT_UNIT=<systemd unit> (one GPU job at a time) and WAIT_DONE="<run dir> ..." (play / branch runs whose index.json must say COMPLETE)
if [ -n "${WAIT_UNIT:-}" ]; then while systemctl --user is-active --quiet "$WAIT_UNIT"; do sleep 20; done; fi
for w in ${WAIT_DONE:-}; do until [ -f $w/index.json ] && grep -q '"status": "COMPLETE"' $w/index.json; do sleep 30; done; done
for j in $JOBS; do
  IFS='|' read -r tag data flags <<< "$j"; fl="${flags//,/ }"
  if [ ! -f $MD/$tag/metrics.json ]; then echo "$(date +%H:%M:%S) train $tag on $data: $fl"; python scripts/v54/train54.py --roots results/phase_5_4/wm/data/$data --out $MD/$tag $fl || { echo "FAILED $tag"; continue; }; fi
  echo "$(date +%H:%M:%S) gate $tag"; python scripts/v54/gate54.py --eval-roots results/phase_5_4/runs/eval --set eval --models ens52:$MD/$tag:best; echo "$(date +%H:%M:%S) done $tag"
done
