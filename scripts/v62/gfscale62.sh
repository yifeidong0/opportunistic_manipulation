#!/usr/bin/env bash
# Phase 6.2 goal-free play worker scaling on the workstation (E71): goal-free play has the lowest priority, so every minute its worker target
# = CPU cap - running MPC trial units (bdex-*_t_*), kept in [2, cap]; cap = 22 threads 09-18 (user day rule: our CPU <= 75 %), else 30.
# Only results/phase_6_2/gf/control.json is rewritten (atomically); running goal-free jobs always finish their roots.
#   bash scripts/guard/launch.sh p62g_scale 1G --env opman -- bash scripts/v62/gfscale62.sh
set -u; cd "$(dirname "$0")/../.."; C=results/phase_6_2/gf/control.json; last=-1
while systemctl --user is-active -q bdex-p62g_orch; do
  h=$((10#$(date +%H))); cap=30; [ "$h" -ge 9 ] && [ "$h" -lt 18 ] && cap=22
  t=$(systemctl --user list-units --plain --no-legend 'bdex-*_t_*' | grep -c running)
  w=$((cap - t)); [ "$w" -lt 2 ] && w=2
  if [ "$w" != "$last" ]; then
    python3 -c "import json,os,sys; c=json.load(open('$C')); c['workers']=$w; json.dump(c,open('$C.tmp','w')); os.replace('$C.tmp','$C')" && echo "$(date '+%m-%d %H:%M:%S') trials $t -> goal-free workers $w" && last=$w
  fi
  sleep 60
done
