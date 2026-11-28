#!/usr/bin/env bash
# Phase 5.2 post-confirmation analysis chain (Gate 5.2.3): metrics -> statistics / bars -> figures -> route replay (every Ours52 seed) -> bars with replay.
# Idempotent: every step writes its outputs atomically and is skipped when they exist; re-run after a power loss.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1
A=results/phase_5_2/analysis/confirm
[ -f $A/metrics.json ] || python scripts/v52/metrics52.py --runs results/phase_5_2/runs/confirm --budget 40000 --out $A
[ -f results/phase_5_2/analysis/extra/metrics.json ] || python scripts/v52/metrics52.py --runs results/phase_5_2/runs/extra --budget 10000 --out results/phase_5_2/analysis/extra
[ -f $A/figs/viz.json ] || python scripts/v52/viz52.py --metrics $A/metrics.json --out $A/figs --name confirm
for s in 0 1 2; do
  [ -f results/phase_5_2/analysis/replay/Ours52_s$s/replay.json ] || python scripts/v52/replay52.py --run results/phase_5_2/runs/confirm/Ours52_s$s --n 4 --out results/phase_5_2/analysis/replay/Ours52_s$s
done
python scripts/v52/stats52.py --metrics $A/metrics.json --out $A --replay results/phase_5_2/analysis/replay
echo "[post_confirm52] $(date '+%H:%M:%S') done"
