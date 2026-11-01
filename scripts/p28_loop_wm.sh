#!/usr/bin/env bash
# World model without the excluded objects, after the outcome model has finished, then the dev suite with both new models.
until [ -f results/oplay28/pom/f3/pom.pt ] || ! systemctl --user is-active -q bdex-p28_pom_f3; do sleep 30; done
bash scripts/p28_train_gpu.sh --roots results/oplay28/play/w1 results/oplay28/play/w2 --out results/oplay28/wm/s3 --steps 6000 --objects 006_mustard_bottle,008_pudding_box,010_potted_meat_can,035_power_drill,036_wood_block,044_flat_screwdriver,061_foam_brick,065-b_cups,065-e_cups,065-j_cups,071_nine_hole_peg_test,072-c_toy_airplane,073-a_lego_duplo,073-e_lego_duplo || exit 1
exec python scripts/guard/queue.py jobs/p28_dev2_k4_s3f3.txt --parallel 4 --global-prefix p28_fi --min-free-gb 7
