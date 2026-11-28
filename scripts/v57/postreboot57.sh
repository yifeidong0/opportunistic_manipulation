#!/usr/bin/env bash
# Phase 5.7 after the GPU-fault reboot (user request 11:30): 1. verify CUDA; 2. train the joint cross-category DiT DIT_J5 on GPU (traindit57g.py,
# same equal-per-combination data as J5: n_per_combo from models/geo/J5/metrics.json); 3. closed loop of DIT_J5 on combinations a-e and f with the
# Ours 5.6 controller (geoevalq57d.sh / q57sd.sh; DiT inference on CPU as in Conf57), same roots as J5.  Stateless (skips finished steps).
#   bash scripts/guard/launch.sh p57_postreboot 1G --env opman -- bash scripts/v57/postreboot57.sh
set -u; cd "$(dirname "$0")/../.."
MD=results/phase_5_7/models/geo; M=results/phase_5_7/manifests/geoeval57d.txt; ALL=a_B2_flat,b_B2_knife,c_FB_phillips,d_OD_marker,e_CP_wrench
E="P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src"
C="--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
~/miniconda3/envs/opman_gpu/bin/python -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" || { echo "FAILED CUDA unavailable"; exit 1; }
N=$(python3 -c "import json; print(json.load(open('$MD/J5/metrics.json'))['n_per_combo'])")
[ -f $MD/DIT_J5/model.pt ] || bash scripts/guard/launch.sh p57_gtrain_DIT_J5 8G --env opman_gpu --wait -- env $E OPLAY_DEVICE=cuda python scripts/v57/traindit57g.py --tag DIT_J5 --combos $ALL --n-per-combo $N
[ -f $MD/DIT_J5/model.pt ] || { echo "FAILED DIT_J5 training"; exit 1; }; echo "$(date +%H:%M:%S) DIT_J5 trained"
[ -f $M ] || echo "# Phase 5.7 DiT cross-category closed loop (postreboot57.sh): Ours 5.6 controller, 24 decisions + stop, roots 200-207 x 3 tasks; same trials as J5." > $M
grep -q '^DIT_J5|' $M || echo "DIT_J5|$C --model dit57:$MD/DIT_J5|$ALL,f_B2_phillips" >> $M
[ -f results/phase_5_7/manifests/geoeval57d.closed ] || echo "closed (single model)" > results/phase_5_7/manifests/geoeval57d.closed
systemctl --user is-active --quiet bdex-p57_geoevalqd.service || bash scripts/guard/launch.sh p57_geoevalqd 1G --env opman -- env MAXU=16 bash scripts/v57/geoevalq57d.sh
echo "$(date +%H:%M:%S) POSTREBOOT57_LAUNCHED"
