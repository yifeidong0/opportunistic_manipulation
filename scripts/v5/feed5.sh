#!/usr/bin/env bash
# Phase 5 MPC slot feeder: launch the pending units of jobs/mpc5_pending.txt (name|args) one at a time whenever fewer than the worker cap of
# bdex-mpc5* units are running (cap 6 while Chrome is open, 10 otherwise). A unit is skipped if it is already active or its log says "done".
# Resumable: rerun it after a power loss (finished roots are skipped by mpc5.py itself).   bash scripts/v5/feed5.sh
cd "$(dirname "$0")/../.."
COMMON="env P39_CTX=mpc5 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json python scripts/v5/mpc5.py --track B --seed 5290 --ens results/phase_5/5.21/B/ens_s0_6k --dit results/phase_5/5.21/B/dit_x0_s0_6k --rank-all --k 8 --decisions 6"
while true; do
  next=""; nargs=""
  while IFS='|' read -r name args; do
    [ -z "$name" ] && continue
    systemctl --user is-active "bdex-$name" >/dev/null 2>&1 && continue
    grep -q "^done" "results/logs/$name.log" 2>/dev/null && continue
    next="$name"; nargs="$args"; break
  done < jobs/mpc5_pending.txt
  [ -z "$next" ] && { echo "$(date '+%H:%M') feeder: nothing pending"; break; }
  n=$(systemctl --user list-units 'bdex-mpc5*' --no-legend | grep -c running); cap=10; pgrep -c chrome >/dev/null 2>&1 && cap=6
  n=$((n + $(pgrep -fc "scripts/v5/play5.py" || true)))                                   # simulator collections (e.g. chain5_26) occupy CPU slots too
  if [ "$n" -lt "$cap" ]; then
    bash scripts/guard/launch.sh "$next" 6G -- $COMMON $nargs; echo "$(date '+%H:%M') feeder: launched $next (running $n, cap $cap)"; sleep 120
  else
    sleep 60
  fi
done
