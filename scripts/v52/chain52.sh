#!/usr/bin/env bash
# Phase 5.1 sequential run chain inside ONE guarded unit: JOBS="arm:seed:ticks:outdir ..." bash scripts/v51/chain52.sh ; each run is resumable
# (play51 resumes from its registry), so re-running the chain after a power loss repeats at most the in-progress run.
set -u; cd "$(dirname "$0")/../.."
for job in $JOBS; do
  IFS=: read -r arm seed ticks out <<< "$job"
  if [ -f "$out/index.json" ] && grep -q '"status": "COMPLETE"' "$out/index.json"; then echo "[chain52] skip $out"; continue; fi
  echo "[chain52] $(date '+%H:%M:%S') $arm seed $seed ticks $ticks -> $out"
  env P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v52/play52.py --arm "$arm" --seed "$seed" --ticks "$ticks" --out "$out"
done
echo "[chain52] $(date '+%H:%M:%S') done"
