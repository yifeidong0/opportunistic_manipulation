set -euo pipefail; cd /home/yif/Documents/KTH/git/opportunistic_manipulation; export PYTHONPATH=src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.6
python scripts/v311/train311_l2.py train --seg results/phase_3_11/segments_pilot/seg311_G2_pilot.npz --tag G2_pilot_h --epochs 5 --lr 3e-4 --seed 0 --M 3 --init38 results/phase_3_8/models/l2_38b_all_s0
python scripts/v311/train311_l2.py eval --seg results/phase_3_11/segments_pilot/seg311_G2_pilot.npz --models G2_pilot G2_pilot_h --out results/phase_3_11/analysis/l2eval_pilot2.json
