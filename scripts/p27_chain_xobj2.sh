#!/usr/bin/env bash
cd "$(dirname "$0")/.."
python scripts/guard/queue.py jobs/p27_wm.txt --parallel 1 --global-prefix p27_wm --min-free-gb 8
[ -f results/oplay27/wm/wobj/metrics.json ] || { echo "W-obj training did not finish"; exit 1; }
exec python scripts/guard/queue.py jobs/p27_xobj_eval.txt --parallel 3 --global-prefix p27_xo --min-free-gb 8
