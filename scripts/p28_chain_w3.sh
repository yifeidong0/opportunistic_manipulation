#!/usr/bin/env bash
# Third play pass with the IK fix, rotation-following and rising pushes, then W28-S retrained on all three passes. Training objects only; sealed objects are not in the job list.
cd "$(dirname "$0")/.."
python scripts/guard/queue.py jobs/p28_play_w3.txt --parallel 6 --global-prefix p28_pl --min-free-gb 7
exec bash scripts/p28_train_gpu.sh --roots results/oplay28/play/w1 results/oplay28/play/w2 results/oplay28/play/w3 --out results/oplay28/wm/s2 --steps 6000
