#!/usr/bin/env bash
# Phase 5.2 world-model repair w1 (registered 22:30 after the offline gate failed against the historical ensemble): same data, split, capacity (w512 x 5),
# validation set and composite; objective re-weighted toward the evaluated quantity (object pose part x 6 instead of x 2), longer schedule
# (10,000 steps, lr 1e-4, weight decay 0.03, patience 8). One repair only; models -> wm/models_r1, gates tagged *_r1 on the same sealed set.
set -u; cd "$(dirname "$0")/../.."
export PYTHONPATH=src OMP_NUM_THREADS=2 OPLAY_DEVICE=${OPLAY_DEVICE:-cuda} P39_CTX=p52
W=results/phase_5_2/wm; D=$W/data; MD=$W/models_r1; mkdir -p $MD
train() { local out=$1; shift; [ -f $out/metrics.json ] && { echo "[wm52_r1] skip $out"; return; }; echo "[wm52_r1] $(date '+%H:%M:%S') train $out"; python scripts/v52/train52.py --out $out --h 512 --depth 3 --pose-weight 6.0 --steps 10000 --lr 1e-4 --wd 0.03 --patience 8 --min-steps 2500 "$@"; }
for arm in Ours52 U52 G3R52 Cov51R52; do train $MD/$arm --roots $D/$arm; done
N=$(python -c "
import json; from pathlib import Path
print(min(json.loads((Path('results/phase_5_2/wm/models')/a/'coverage.json').read_text())['train_episodes'] for a in ('U52','G3R52','Cov51R52','Ours52')))")
train $MD/Ours52_matchedN --roots $D/Ours52 --max-episodes $N
( source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && python scripts/v52/curves52.py --models $MD/U52 $MD/G3R52 $MD/Cov51R52 $MD/Ours52 $MD/Ours52_matchedN --out $W/curves_collectors_r1.png --title "repair w1: pose-weighted loss, 10k steps (width 512)" )
for arm in U52 G3R52 Cov51R52 Ours52 Ours52_matchedN; do [ -e $MD/${arm}_r1 ] || ln -s $arm $MD/${arm}_r1; done
python scripts/v52/gate52.py --eval-roots results/phase_5_2/runs/eval --set eval --models ens52:$MD/U52_r1:best ens52:$MD/G3R52_r1:best ens52:$MD/Cov51R52_r1:best ens52:$MD/Ours52_r1:best ens52:$MD/Ours52_matchedN_r1:best
python scripts/v52/gate52.py --set eval --table
echo "[wm52_r1] $(date '+%H:%M:%S') done"
