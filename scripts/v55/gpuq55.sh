#!/usr/bin/env bash
# Phase 5.5 sequential GPU queue (one GPU job at a time). JOBS="kind|out|args(',' for spaces) ..."; kind = dp (traindp55.py) | wm (train55.py).
# Resumable: each trainer resumes from <out>/ckpt.pt; a finished job (metrics.json present) is skipped. Optional WAIT_UNIT=<systemd unit>.
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman_gpu; export PYTHONPATH=src OPLAY_DEVICE=cuda OMP_NUM_THREADS=4
if [ -n "${WAIT_UNIT:-}" ]; then while systemctl --user is-active --quiet "$WAIT_UNIT"; do sleep 20; done; fi
for j in $JOBS; do
  IFS='|' read -r kind out args <<< "$j"; fl="${args//,/ }"
  if [ -f $out/metrics.json ]; then echo "$(date +%H:%M:%S) skip $out (done)"; continue; fi
  echo "$(date +%H:%M:%S) start $kind $out: $fl"
  if [ "$kind" == "dp" ]; then python scripts/v55/traindp55.py --out $out $fl || echo "$(date +%H:%M:%S) FAILED $out"; else python scripts/v55/train55.py --out $out $fl || echo "$(date +%H:%M:%S) FAILED $out"; fi
  echo "$(date +%H:%M:%S) end $out"
done
echo "$(date +%H:%M:%S) GPUQ_DONE"
