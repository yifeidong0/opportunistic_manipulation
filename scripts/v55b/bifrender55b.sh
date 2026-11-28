#!/usr/bin/env bash
# Phase 5.5b: render the two physical-bifurcation grids (specs from scripts/v55b/bifvid55b.py) with the Phase 5.5 renderer (vid55b.py).
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
for n in A B; do
  [ -f results/phase_5_5b/videos/bifurcation_$n.mp4 ] || python scripts/v55b/vid55b.py grid --spec results/phase_5_5b/videos/bif/spec_bif$n.json --out results/phase_5_5b/videos/bifurcation_$n.mp4 || echo "FAILED render $n"
done
echo "$(date +%H:%M:%S) BIFRENDER_DONE"
