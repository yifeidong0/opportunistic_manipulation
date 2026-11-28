#!/usr/bin/env bash
# Phase 5.5b part 2 (data composition) resume after a restart or power loss. Relaunches every guard unit the plan needs at the current time;
# units already running are left alone, and every worker skips finished trials / starts / grid cells from disk (not from queue state).
#   1. python scripts/v55b/crashcheck55b.py --since "<YYYY-MM-DD HH:MM of ~30 min before the crash>" <tag dirs> [--apply]   (in the guard)
#   2. bash scripts/v55b/resume55b.sh
# Schedule (DECISIONS E15-E20): flip-seek collection until scripts/v55b/sweep55b.sh records results/phase_5_5b/analysis/collect_stop.json
# (training pool >= 10 500 distinct face changes or the deadline); refine-seek until 16:00, then two flip-seek workers on ids 1000-1249;
# sweep55b.sh then trains the N = 20 000 face-share sweep and runs its closed loop. Evaluation units (held-out sets, placement panel, Dev55
# closed loop of pc_face_flip) run regardless and skip finished trials.
set -u; cd "$(dirname "$0")/../.."
SD=results/phase_5_5b/data/starts; E=results/phase_5_5b/data/edge; RF=results/phase_5_5b/data/refine
now=$((10#$(date +%H%M))); STOP=results/phase_5_5b/analysis/collect_stop.json
L() { local n=$1; shift; if systemctl --user is-active --quiet bdex-$n.service; then echo "running  $n"; else bash scripts/guard/launch.sh $n "$@" && echo "launched $n"; fi; }

# evaluation and held-out sets
for fam in tedge junc redge; do L p55b_val_$fam 4G --env opman -- bash scripts/v55b/genteach55b.sh $fam 5000100 5000139 1 flipseek $SD results/phase_5_5b/data/edge_val; done
L p55b_panel_bcomb 4G --env opman -- bash scripts/v55b/panelq55b.sh PL_Bcomb2_all 0 1 -- --arm wm --model ens52:results/phase_5_5/wm/models/Bcomb2_all
L p55b_panel_pcface 4G --env opman -- bash scripts/v55b/panelq55b.sh PL_pc_face 0 1 -- --arm wm --model pc55b:results/phase_5_5b/models/pc_face
for t in reorient reposition repose; do
  L p55b_dev_faceflip_$t 5G --env opman -- bash scripts/v55b/q55b.sh $t 200 223 12 -- --arm wm --pool full --max-decisions 24 --model pc55b:results/phase_5_5b/models/pc_face_flip --tag PC_face_flip --log --out results/phase_5_5/eval/dev55
done

if [ ! -f $STOP ]; then
  for r in "tedge 1500 1624" "tedge 1625 1749" "tedge 1750 1874" "tedge 1875 1999" "junc 1500 1666" "junc 1667 1833" "junc 1834 1999" "redge 1500 1749" "redge 1750 1999"; do
    set -- $r; L p55b_fs_$1_$2 4G --env opman -- bash scripts/v55b/genteach55b.sh $1 $2 $3 2 flipseek $SD $E
  done
  for r in "tedge 1250 1332" "tedge 1333 1415" "tedge 1416 1499" "junc 1250 1374" "junc 1375 1499"; do   # E20: extra workers from 15:57
    set -- $r; L p55b_fs2_$1_$2 4G --env opman -- bash scripts/v55b/genteach55b.sh $1 $2 $3 2 flipseek $SD $E
  done
  if [ $now -lt 1600 ]; then
    L p55b_rs_refine_1500 4G --env opman -- bash scripts/v55b/genteach55b.sh refine 1500 1749 3 refineseek $SD $RF
    L p55b_rs_refine_1750 4G --env opman -- bash scripts/v55b/genteach55b.sh refine 1750 1999 3 refineseek $SD $RF
    L p55b_switch1600 1G --env opman -- bash scripts/v55b/switch1600_55b.sh
  else
    for fam in tedge junc; do L p55b_fs3_${fam}_1000 4G --env opman -- bash scripts/v55b/genteach55b.sh $fam 1000 1249 2 flipseek $SD $E; done
  fi
fi
if [ ! -f $STOP ]; then L p55b_sweep 3G --env opman -- bash scripts/v55b/sweep55b.sh 10500 "2026-11-27 00:30"
else L p55b_sweepcl 2G --env opman -- bash scripts/v55b/sweepcl55b.sh; fi   # E22: closed loop first, GPU grid lanes after it
# E23 attribution controls (after the grid; skipped once finished)
if [ -f $STOP ] && ! grep -q CTLQ55B_DONE results/logs/p55b_ctlq.log 2>/dev/null; then L p55b_ctlq 2G --env opman -- bash scripts/v55b/ctlwait55b.sh; fi
echo "$(date +%H:%M:%S) RESUME55B_DONE"
