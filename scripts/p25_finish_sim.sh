#!/usr/bin/env bash
# after the sim-MPC cells: summary table + metrics refresh (no publishing)
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p25_queue_sim; do sleep 120; done
python scripts/p25_sim_summary.py
OMP_NUM_THREADS=2 python -m opportunistic_play.reporting.aggregate25 --no-video
echo "$(date +%H:%M) sim summary written: docs/cross_effector_wm_2_5/AUTO_SIM_SUMMARY.md"
