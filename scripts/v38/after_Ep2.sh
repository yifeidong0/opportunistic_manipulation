#!/usr/bin/env bash
# After Ep2 (instance-coverage play for the remaining development triples): segments, L1 and L2 retrained on everything, then flat38_r5 / ours38_r5 on the whole development third.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman; export PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
ROOTS="results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E results/phase_3_8/play/E2 results/phase_3_8/play/Ep results/phase_3_8/play/Ep2"
[ -f results/phase_3_8/segments/seg38_fullEp2.npz ] || python scripts/v38/seg38.py --roots $ROOTS --tag fullEp2
conda activate opman_gpu; export OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda
[ -f results/phase_3_8/models/l1_fullEp2/metrics.json ] || python scripts/v38/train38_l1.py --roots $ROOTS --out results/phase_3_8/models/l1_fullEp2 --steps 4000 --members 5 --width 512 --seed 0
SEG=results/phase_3_8/segments/seg38_fullEp2.npz
[ -f results/phase_3_8/models/l2_fullEp2_all_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag fullEp2_all_s0 --seed 0 --epochs 120 --loss huber --balance 3
python scripts/v38/gateB38.py eval --seg $SEG --models fullEp2_all_s0 fullEp_all_s0 --out results/phase_3_8/analysis/gateB_fullEp2.json
echo MODELS_EP2_DONE
conda activate opman; export OPLAY_DEVICE=cpu OMP_NUM_THREADS=1
python scripts/v38/jobs38.py --set dev --ctrls flat38_r5 ours38_r5 --chunk 3
cat jobs/p38_dev_flat38_r5.txt jobs/p38_dev_ours38_r5.txt > jobs/p38_dev_r5_full.txt
scripts/guard/launch.sh q38_dev_r5 1G -- python scripts/guard/queue.py jobs/p38_dev_r5_full.txt --parallel 9 --min-free-gb 14
echo R5_LAUNCHED
