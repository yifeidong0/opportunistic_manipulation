#!/usr/bin/env bash
# Phase 2.7 stage 3: after object play half B, train the cross-object model (GPU), then run the cross-object evaluation cells
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p27_chain_play_b; do sleep 300; done
python scripts/guard/queue.py jobs/p27_wm.txt --parallel 1 --global-prefix p27_wm --min-free-gb 8
[ -f results/oplay27/wm/wobj/metrics.json ] || { echo "W-obj training did not finish"; exit 1; }
until ! systemctl --user is-active --quiet bdex-p27_chain_zs; do sleep 300; done
exec python scripts/guard/queue.py jobs/p27_xobj_eval.txt --parallel 4 --global-prefix p27_xo --min-free-gb 8
