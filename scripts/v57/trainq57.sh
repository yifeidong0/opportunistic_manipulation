#!/usr/bin/env bash
# Phase 5.7 minimal-recipe models (PLAN_57 item 1), one at a time on the GPU; skips finished tags.   bash scripts/v57/trainq57.sh
set -u; cd "$(dirname "$0")/../.."
export PYTHONPATH=src OPLAY_DEVICE=cuda
for spec in "F05 --frac 0.05" "F10 --frac 0.10" "F25 --frac 0.25" "F50 --frac 0.50" \
            "S_teacher --sources old,T1flip" "S_old --sources old" "S_seek --sources edge,refine" \
            "M1 --members 1" "Hs --h 128 --depth 2" "Hl --h 1024 --depth 4"; do
  set -- $spec; tag=$1; shift
  [ -f results/phase_5_7/models/$tag/metrics.json ] && continue
  while [ $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) -gt 80 ] || [ $(awk '/^anon /{print int($2/1e9)}' /sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice/memory.stat) -ge 8 ]; do sleep 20; done   # GPU temperature and slice anonymous memory (oomd kill 04:30)
  python scripts/v57/train57.py --tag $tag "$@" || echo "$(date +%H:%M:%S) FAILED $tag"
done
echo "$(date +%H:%M:%S) TRAINQ57_DONE"
