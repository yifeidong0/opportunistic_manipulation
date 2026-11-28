#!/usr/bin/env bash
# Phase 5.2 MPC panel for ONE controller (Gate 5.2.5), resumable (per-root files are skipped when present):
#   TAG=WM-Ours52 ENS=results/phase_5_2/wm/models/Ours52 ROOTS=100-123 OUT=results/phase_5_2/mpc/dev24 EXTRA="--rank-all --log" bash scripts/v52/mpc_chain52.sh
#   TAG=sim ROOTS=... (arm sim)   TAG=random ROOTS=... (arm random)
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1
case "$TAG" in
  sim)    python scripts/v52/mpc52.py --arm sim --tag sim --roots "$ROOTS" --out "$OUT" ${EXTRA:-};;
  random) python scripts/v52/mpc52.py --arm random --tag random --roots "$ROOTS" --out "$OUT" ${EXTRA:-};;
  *)      python scripts/v52/mpc52.py --arm wm --ens "$ENS" --tag "$TAG" --roots "$ROOTS" --out "$OUT" ${EXTRA:-};;
esac
echo "[mpc_chain52] $(date '+%H:%M:%S') $TAG done"
