#!/usr/bin/env bash
# Wait until the Base54 development records are complete (24 roots x 3 tasks), then evaluate every listed model on the frozen on-policy sets and the
# sealed set as soon as its metrics.json exists (models already evaluated are skipped). MODELS="tag ..." (dirs under results/phase_5_4/wm/models).
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
export P39_CTX=p54 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=2 PYTHONPATH=src
until [ "$(ls results/phase_5_4/mpc/dev24/{reorient,reposition,repose}/Base54/root_*.json 2>/dev/null | wc -l)" -ge 72 ]; do sleep 60; done
for m in $MODELS; do
  d=results/phase_5_4/wm/models/$m; until [ -f $d/metrics.json ]; do sleep 60; done
  python scripts/v54/onpol54.py --set onpol_base54 --models ens52:$d --out results/phase_5_4/eval
  python scripts/v54/onpol54.py --set sealed --models ens52:$d --out results/phase_5_4/eval
done
echo "$(date +%H:%M:%S) onpolq done"
