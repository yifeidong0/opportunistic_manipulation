#!/usr/bin/env bash
# Phase 5.6: run scripts/v56/onpoleval56.py once the job slice's anonymous memory is < 8 GB and the GPU < 80 C (it loads the 90k base pool).
set -u; cd "$(dirname "$0")/../.."
f=/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/bdex.slice
until [ $(awk '/^anon /{print int($2/1e9)}' $f/memory.stat) -lt 8 ] && [ $(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader) -le 80 ]; do sleep 30; done
[ -f results/phase_5_6/analysis/onpol_heldout.json ] || bash scripts/guard/launch.sh p56_onpoleval 9G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v56/onpoleval56.py
echo "$(date +%H:%M:%S) ONPOLQ56_DONE"
