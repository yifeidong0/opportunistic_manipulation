#!/usr/bin/env bash
# After the PC_face / PC_term Dev55 runs: Dev55 for the prior-corrected face model (PC_face_cal, ratio 0.103) and two more flip-data workers.
set -u; cd "$(dirname "$0")/../.."
for m in face term; do for t in reorient reposition repose; do while systemctl --user is-active --quiet bdex-p55b_dev_${m}_$t; do sleep 15; done; done; done
for t in reorient reposition repose; do bash scripts/guard/launch.sh p55b_dev_facecal_$t 5G -- bash scripts/v55b/q55b.sh $t 200 223 12 -- --arm wm --pool full --max-decisions 24 --model pc55b:results/phase_5_5b/models/pc_face:0.103 --tag PC_face_cal --log --out results/phase_5_5/eval/dev55; done
bash scripts/guard/launch.sh p55b_flip_reorient_1601 4G -- bash scripts/v55b/flipdata55b.sh reorient 1601 1649
bash scripts/guard/launch.sh p55b_flip_repose_1601 4G -- bash scripts/v55b/flipdata55b.sh repose 1601 1649
