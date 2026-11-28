#!/usr/bin/env bash
# Phase 5.3 world-model chain for ONE collector's confirmation data (env opman_gpu, OPLAY_DEVICE=cuda): the Phase 5.2 recipe at the frozen capacity
# (w512 x 5, 6,000 steps, pose weight 2 = the models the 5.2 MPC panels used) and the repair-w1 recipe (pose weight 6, 10k steps), gated on the
# same sealed evaluation collection (tags <ARM>_53 / <ARM>_53r1 in results/phase_5_2/wm/gate so that the 5.2 rows stay comparable).
#   ARM=V10u bash scripts/v53/wm53.sh
set -u; cd "$(dirname "$0")/../.."
export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=${OPLAY_DEVICE:-cuda} P39_CTX=p53
ARM=${ARM:?}; W=results/phase_5_3/wm; D=$W/data/$ARM; MD=$W/models; mkdir -p $D $MD
for s in 0 1 2; do [ -e $D/${ARM}_s$s ] || ln -s ../../../runs/confirm/${ARM}_s$s $D/${ARM}_s$s; done
train() { local out=$1; shift; [ -f $out/metrics.json ] && { echo "[wm53] skip $out"; return; }; echo "[wm53] $(date '+%H:%M:%S') train $out"; python scripts/v52/train52.py --out $out --h 512 --depth 3 "$@"; }
train $MD/${ARM} --roots $D
train $MD/${ARM}_r1 --roots $D --pose-weight 6.0 --steps 10000 --lr 1e-4 --wd 0.03 --patience 8 --min-steps 2500
[ -e $MD/${ARM}_53 ] || ln -s $ARM $MD/${ARM}_53; [ -e $MD/${ARM}_53r1 ] || ln -s ${ARM}_r1 $MD/${ARM}_53r1
python scripts/v52/gate52.py --eval-roots results/phase_5_2/runs/eval --set eval --models ens52:$MD/${ARM}_53:best ens52:$MD/${ARM}_53r1:best
python scripts/v52/gate52.py --set eval --table
( source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && python scripts/v52/curves52.py --models $MD/${ARM} $MD/${ARM}_r1 results/phase_5_2/wm/models/Ours52 results/phase_5_2/wm/models/G3R52 --out $W/curves_${ARM}.png --title "Phase 5.3 $ARM vs 5.2 models (width 512)" )
echo "[wm53] $(date '+%H:%M:%S') done"
