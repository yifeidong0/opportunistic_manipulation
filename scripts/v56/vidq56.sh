#!/usr/bin/env bash
# Phase 5.6 same-start comparison videos (Dev55): C_all | Ours 5.6 (L_all_stop) / T0 (old privileged) | O_Lall (privileged, Ours settings);
# roots by the fixed rule of vid55b / mpcvid55.build_specs (order arm L_all_stop: first two thirds successes, then one third failures, root order).
#   bash scripts/v56/vidq56.sh <task>      -> results/phase_5_6/videos/same_<task>.mp4 (skips a finished video)
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
t=$1; V=results/phase_5_6/videos
[ -f $V/same_$t.mp4 ] || { python scripts/v56/vid56.py spec --panel $V/panels/$t --arms C_all L_all_stop T0 O_Lall --order-arm L_all_stop --max-roots 6 --out $V/spec_$t && python scripts/v56/vid56.py grid --spec $V/spec_${t}_same.json --out $V/same_$t.mp4; } && echo "$(date +%H:%M:%S) VID56_DONE $t" || echo "$(date +%H:%M:%S) FAILED $t"
