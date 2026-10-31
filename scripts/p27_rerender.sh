#!/usr/bin/env bash
# re-render the 2.7 showcase and galleries with object-aware panels
cd "$(dirname "$0")/.."
OMP_NUM_THREADS=2 python scripts/p567_showcase.py 27 eval_xobj/hyb_wobj_a300
OMP_NUM_THREADS=2 python scripts/p567_showcase.py 27 eval_zs/hyb_w40_cube_a300
OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.aggregate27
echo "$(date +%H:%M) 2.7 re-render done"
