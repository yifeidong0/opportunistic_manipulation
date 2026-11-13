#!/usr/bin/env bash
# After the instance-coverage play round Ep (contexts = the dev prefix's tool-object-fixture triples, goal-free play from ordinary/diverse roots):
# segments (A-E+E2+Ep), L1 retrained on everything (GPU), L2 retrained (GPU), then flat38_r4 / ours38_r4 on the 72 prefix (CPU queue).
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman; export PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
[ -f results/phase_3_8/segments/seg38_fullEp.npz ] || python scripts/v38/seg38.py --roots results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E results/phase_3_8/play/E2 results/phase_3_8/play/Ep --tag fullEp
conda activate opman_gpu; export OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda
[ -f results/phase_3_8/models/l1_fullEp/metrics.json ] || python scripts/v38/train38_l1.py --roots results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E results/phase_3_8/play/E2 results/phase_3_8/play/Ep --out results/phase_3_8/models/l1_fullEp --steps 4000 --members 5 --width 512 --seed 0
SEG=results/phase_3_8/segments/seg38_fullEp.npz
[ -f results/phase_3_8/models/l2_fullEp_all_s0/model.pt ] || python scripts/v38/gateB38.py train --seg $SEG --tag fullEp_all_s0 --seed 0 --epochs 150 --loss huber --balance 3
python scripts/v38/gateB38.py eval --seg $SEG --models fullEp_all_s0 fullE2_all_s0 --out results/phase_3_8/analysis/gateB_fullEp.json
echo MODELS_EP_DONE
conda activate opman; export OPLAY_DEVICE=cpu OMP_NUM_THREADS=1
python scripts/v38/jobs38.py --set dev --ctrls flat38_r4 ours38_r4 --chunk 3 --prefix 72
cat jobs/p38_dev_flat38_r4.txt jobs/p38_dev_ours38_r4.txt > jobs/p38_dev_r4_prefix.txt
scripts/guard/launch.sh q38_dev_r4 1G -- python scripts/guard/queue.py jobs/p38_dev_r4_prefix.txt --parallel 6 --min-free-gb 14
echo R4_LAUNCHED
