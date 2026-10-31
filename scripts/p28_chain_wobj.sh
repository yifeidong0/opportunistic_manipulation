#!/usr/bin/env bash
# Baseline B1: the Phase 2.7 cross-object model architecture retrained on the Phase 2.8 play (same training objects). Starts after W28-S has released the GPU.
cd "$(dirname "$0")/.."
until ! systemctl --user is-active --quiet bdex-p28_wm_s1; do sleep 30; done
D=$(ls -d results/oplay28/play/w1/*/*/ds results/oplay28/play/w2/*/*/ds | tr '\n' ' ')
exec bash scripts/p22_train_gpu.sh --config src/opportunistic_play/configs/phase24_wm_w768.yaml --dataset $D --out results/oplay28/wm/wobj28 --seed 0 --cond-mode both --cond-object --effectors ycb:013_apple,ycb:004_sugar_box,ycb:040_large_marker,ycb:030_fork,ycb:007_tuna_fish_can,ycb:031_spoon,ycb:050_medium_clamp,ycb:043_phillips_screwdriver
