#!/usr/bin/env bash
# Phase 6.2 workstation queue of Table I MPC runs at H = 1 on TEST62 (user 12-01 16:00: oracle and per-step first; E41 fairness: same trials,
# same Phase 6.1 controller, 48 decisions, v3 generator, per-tick logs). Two lanes:
#   lane sim : E1.5 oracle (privileged simulator dynamics, --method sim) 6 units -> E1.8 PETS-style P62_l1mlp_s0 6 units
#   lane wm  : waits for E16h1_O62_s0 (ours, all data) -> E1.7 per-step DiT P62_l1dit_s0 12 units -> E1.6 matched OMO-WM O62m_s0 12 units
# Each run is resumable (finished trials skipped). Relaunch: bash scripts/guard/launch.sh p62_mpcq_<lane> 2G --env opman -- bash scripts/v62/mpcq62.sh <lane>
set -u; cd "$(dirname "$0")/../.."
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
W=(--trials docs/cross_effector_wm_6_2/TEST62.json --decisions 48 --contact3 --collect 0 --restore 0)
run() { echo "$(date '+%m-%d %H:%M:%S') start $1"; "${E[@]}" python scripts/v61/wscheck61.py --tag "$1" "${@:2}" "${W[@]}"; echo "$(date '+%m-%d %H:%M:%S') done $1"; }
case "$1" in
  sim) run E15h1_SIM --method sim --units 6
       run E18h1_P62_l1mlp_s0 --method wm --model results/phase_6_2/models/P62_l1mlp_s0 --units 6 ;;
  wm)  while systemctl --user is-active -q bdex-p62_E16h1_O62_s0; do sleep 60; done
       run E17h1_P62_l1dit_s0 --method wm --model results/phase_6_2/models/P62_l1dit_s0 --units 12
       run E16h1_O62m_s0 --method wm --model results/phase_6_2/models/O62m_s0 --units 12 ;;
esac
echo "MPCQ62_DONE $1"
