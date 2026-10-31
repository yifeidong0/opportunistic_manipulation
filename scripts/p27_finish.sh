#!/usr/bin/env bash
# after the cross-object cells: summary table, 2.7 object showcase grid, galleries (no publishing; the next session publishes)
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p27_chain_xobj2; do sleep 180; done
python scripts/p27_summary.py
OMP_NUM_THREADS=2 python scripts/p567_showcase.py 27 eval_xobj/hyb_wobj_a300
OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.aggregate27
echo "$(date +%H:%M) 2.7 summary, showcase and galleries done: docs/cross_effector_wm_2_7/AUTO_SUMMARY.md, results/oplay27/showcase, artifacts/cross-effector-wm-2-7/data/media.json"
