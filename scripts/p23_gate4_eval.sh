#!/usr/bin/env bash
# gate 4 downstream: library-only @300 (3 goals, 5 starts) on the new effectors after 0 / 3000 / 16000 own ticks, arms random vs active, seed 51
cd "$(dirname "$0")/.."
EFFS="004_sugar_box 013_apple 005_tomato_soup_can 031_spoon 061_foam_brick 017_orange 044_flat_screwdriver 065-a_cups 008_pudding_box 056_tennis_ball 040_large_marker 042_adjustable_wrench 010_potted_meat_can 015_peach 030_fork"
L1234=$(for e in $EFFS; do for g in g1 g2 g3 g4; do printf "results/oplay22/play/%s/%s/ds/effect_library.json " $g $e; done; done)
CFG=src/opportunistic_play/configs/phase22_step.yaml; : > jobs/p23_gate4_eval.txt
for e in 011_banana 032_knife 014_lemon 006_mustard_bottle; do
  echo "p23_g4e_zero_$e 3G -- python -m opportunistic_play.cli eval-mpc --config $CFG --policy skill_template --effector ycb:$e --fixture step --library $L1234 --eval-seeds 5 --max-actions 300 --out results/oplay23/eval_new/lib_own0_a300/$e --video-every 2 --label g4_zero" >> jobs/p23_gate4_eval.txt
  for arm in random active; do for N in 3000 16000; do
    src=results/oplay23/play/gate4_$arm/s51/$e/ds/effect_library.json; trunc=results/oplay23/play/gate4_$arm/s51/$e/ds/lib_own_le$N.json
    python scripts/p23_truncate_lib.py $src $e $trunc $N
    echo "p23_g4e_${arm}_${N}_$e 3G -- python -m opportunistic_play.cli eval-mpc --config $CFG --policy skill_template --effector ycb:$e --fixture step --library $L1234 $trunc --eval-seeds 5 --max-actions 300 --out results/oplay23/eval_new/lib_${arm}_own${N}_a300/$e --video-every 2 --label g4_${arm}_$N" >> jobs/p23_gate4_eval.txt
  done; done
done
scripts/guard/launch.sh p23_queue_gate4e 1G -- python scripts/guard/queue.py jobs/p23_gate4_eval.txt --parallel 4 --global-prefix p23_g4e_ --min-free-gb 6
