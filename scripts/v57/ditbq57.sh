#!/usr/bin/env bash
# Phase 5.7: DiT outcome model, 20 000-step run (rule declared by the DiT build before any held-out result: continue to 20k if the diffusion loss
# still falls by > 3 % — it fell 12 % between steps 2-3k and 5-6k). Waits for the minimal-recipe training queue; resumable (checkpoints).
set -u; cd "$(dirname "$0")/../.."
until grep -q TRAINQ57_DONE results/logs/p57_trainq.log 2>/dev/null; do sleep 60; done
F=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
until [ $(awk '/^anon /{print int($2/1e9)}' $F/memory.stat) -lt 9 ]; do sleep 30; done
[ -f results/phase_5_7/models/DIT_b/model.pt ] && [ -f results/phase_5_7/models/DIT_b/metrics.json ] || {
  bash scripts/guard/launch.sh p57_dit_train_b 7G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v57/traindit57.py train --tag DIT_b --steps 20000
  bash scripts/guard/launch.sh p57_dit_eval_b 4G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v57/traindit57.py eval --tag DIT_b; }
echo "$(date +%H:%M:%S) DITBQ57_DONE"
