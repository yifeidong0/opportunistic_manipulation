#!/usr/bin/env bash
cd "$(dirname "$0")/.."
scripts/guard/launch.sh p23_queue_obj 1G -- python scripts/guard/queue.py jobs/p23_object.txt --parallel 4 --global-prefix p23_obj_play --min-free-gb 6
sleep 60; while systemctl --user is-active --quiet bdex-p23_queue_obj; do sleep 60; done
LIBS=$(ls results/oplay23/play/prism_fixprop/s61/*/ds/effect_library.json | tr '\n' ' ')
: > jobs/p23_object_eval.txt
for e in 013_apple 040_large_marker 004_sugar_box 030_fork; do echo "p23_obje_lib_$e 3G -- python -m opportunistic_play.cli eval-mpc --config src/opportunistic_play/configs/phase22_step.yaml --policy skill_template --effector ycb:$e --fixture step --library $LIBS --eval-seeds 5 --max-actions 300 --object box:0.08,0.05,0.04 --out results/oplay23/eval_prism/lib_a300/$e --video-every 2 --label prism_lib" >> jobs/p23_object_eval.txt; done
scripts/guard/launch.sh p23_queue_obje 1G -- python scripts/guard/queue.py jobs/p23_object_eval.txt --parallel 4 --global-prefix p23_obje --min-free-gb 6
