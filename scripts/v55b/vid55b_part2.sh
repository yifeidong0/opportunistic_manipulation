#!/usr/bin/env bash
# Phase 5.5b part-2 videos (unchanged Phase 5.5 renderer via scripts/v55b/vid55b.py; 1.0x, synchronized freeze, white separators, sidebar):
#   pred : the fixed-rule held-out face-change candidates of wm_face_predictions.mp4, predicted by C_all (all collected data)
#   panel: placement-panel same trials, PL_Bcomb2_all / PL_pc_face_flip / PL_S20_f25 / PL_C_all, ordered by PL_C_all (2/3 successes, 1/3 failures)
#   reorient: Dev55 reorientation same trials, Bcomb2_all / PC_face_flip / S20_f25 / C_all, ordered by C_all
#   bash scripts/v55b/vid55b_part2.sh <pred|panel|reorient>      (skips a finished video)
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
V=results/phase_5_5b/videos
case $1 in
  pred) [ -f $V/wm_face_predictions_call.mp4 ] || { python scripts/v55b/predvid55b.py --model results/phase_5_5b/models/ctl/C_all --out $V/pred_call && python scripts/v55b/vid55b.py grid --spec $V/pred_call/spec_pred.json --out $V/wm_face_predictions_call.mp4; } ;;
  panel) [ -f $V/same_trials_panel.mp4 ] || { python scripts/v55b/vid55b.py spec --panel results/phase_5_5b/eval/panel/repose --arms PL_Bcomb2_all PL_pc_face_flip PL_S20_f25 PL_C_all --order-arm PL_C_all --max-roots 6 --out $V/spec_panel && python scripts/v55b/vid55b.py grid --spec $V/spec_panel_same.json --out $V/same_trials_panel.mp4; } ;;
  reorient) [ -f $V/same_trials_reorient_call.mp4 ] || { python scripts/v55b/vid55b.py spec --panel results/phase_5_5/eval/dev55/reorient --arms Bcomb2_all PC_face_flip S20_f25 C_all --order-arm C_all --max-roots 6 --out $V/spec_reorient_call && python scripts/v55b/vid55b.py grid --spec $V/spec_reorient_call_same.json --out $V/same_trials_reorient_call.mp4; } ;;
esac && echo "$(date +%H:%M:%S) VID_DONE $1" || echo "$(date +%H:%M:%S) FAILED $1"
