#!/usr/bin/env bash
# Sequential, resumable Phase 5.4 play runs: JOBS="arm:seed:ticks:outdir ..." (a run whose index.json says COMPLETE is skipped; an
# interrupted run resumes from its registry). Env is set here because systemd units do not forward it.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p54 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
for j in $JOBS; do
  IFS=: read -r arm seed ticks out <<< "$j"
  if [ -f "$out/index.json" ] && grep -q '"status": "COMPLETE"' "$out/index.json"; then echo "skip $out (COMPLETE)"; continue; fi
  echo "$(date +%H:%M:%S) start $arm s$seed $ticks -> $out"; python scripts/v54/play54.py --arm "$arm" --seed "$seed" --ticks "$ticks" --out "$out"; echo "$(date +%H:%M:%S) end $arm s$seed rc=$?"
done
