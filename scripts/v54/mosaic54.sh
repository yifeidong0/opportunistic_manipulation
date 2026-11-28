#!/usr/bin/env bash
# Same-trial MPC mosaics per task (fixed pool): TASKS="reposition ..." ARMS="random Base54 Full54 sim" ROOTS=6 bash scripts/v54/mosaic54.sh
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p54 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
V=results/phase_5_4/videos; C=results/phase_5_4/mpc/confirm96
for t in $TASKS; do
  [ -f $V/mpc_$t.mp4 ] && { echo "skip $t"; continue; }
  python scripts/v54/mpcvid54.py spec --panel $C/$t --arms $ARMS --order-arm Full54 --max-roots ${ROOTS:-6} --out $V/spec_$t && python scripts/v54/mpcvid54.py grid --spec $V/spec_${t}_same.json --out $V/mpc_$t.mp4
  echo "$(date +%H:%M:%S) mosaic $t rc=$?"
done
