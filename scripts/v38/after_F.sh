#!/usr/bin/env bash
# After the fixture-leaning play round F (user amendment 2026-11-13): segments, wm38b (F only) and wm38b-all (all previous + F): L1 (GPU) + L2 (GPU), Gate B tables, then ours38b / ours38b_all on the 72 prefix.
set -euo pipefail; cd "$(dirname "$0")/../.."; source "$HOME/miniconda3/etc/profile.d/conda.sh"; conda activate opman; export PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
PREV="results/phase_3_8/play/A results/phase_3_8/play/B results/phase_3_8/play/C results/phase_3_8/play/D results/phase_3_8/play/E results/phase_3_8/play/E2 results/phase_3_8/play/Ep results/phase_3_8/play/Ep2"; FR="results/phase_3_8/play/F results/phase_3_8/play/Fd"
[ -f results/phase_3_8/segments/seg38_F.npz ] || python scripts/v38/seg38.py --roots $FR --tag F
[ -f results/phase_3_8/segments/seg38_allF.npz ] || python scripts/v38/seg38.py --roots $PREV $FR --tag allF
python scripts/v38/gr38.py --root results/phase_3_8/play --arms E F --out results/phase_3_8/analysis/gr38_F.json || true
conda activate opman_gpu; export OMP_NUM_THREADS=2 OPLAY_DEVICE=cuda
[ -f results/phase_3_8/models/l1_38b/metrics.json ] || python scripts/v38/train38_l1.py --roots $FR --out results/phase_3_8/models/l1_38b --steps 4000 --members 5 --width 512 --seed 0
[ -f results/phase_3_8/models/l2_38b_all_s0/model.pt ] || python scripts/v38/gateB38.py train --seg results/phase_3_8/segments/seg38_F.npz --tag 38b_all_s0 --seed 0 --epochs 150 --loss huber --balance 3
[ -f results/phase_3_8/models/l1_38b_all/metrics.json ] || python scripts/v38/train38_l1.py --roots $PREV $FR --out results/phase_3_8/models/l1_38b_all --steps 4000 --members 5 --width 512 --seed 0
[ -f results/phase_3_8/models/l2_38b_allprev_s0/model.pt ] || python scripts/v38/gateB38.py train --seg results/phase_3_8/segments/seg38_allF.npz --tag 38b_allprev_s0 --seed 0 --epochs 120 --loss huber --balance 3
python scripts/v38/gateB38.py eval --seg results/phase_3_8/segments/seg38_allF.npz --models 38b_all_s0 38b_allprev_s0 fullEp2_all_s0 --out results/phase_3_8/analysis/gateB_38b.json
echo MODELS_38B_DONE
conda activate opman; export OPLAY_DEVICE=cpu OMP_NUM_THREADS=1
python scripts/v38/jobs38.py --set dev --ctrls ours38b ours38b_all --chunk 3 --prefix 72
cat jobs/p38_dev_ours38b.txt jobs/p38_dev_ours38b_all.txt > jobs/p38_dev_38b_prefix.txt
scripts/guard/launch.sh q38_dev_38b 1G -- python scripts/guard/queue.py jobs/p38_dev_38b_prefix.txt --parallel 9 --min-free-gb 14
echo B_PREFIX_LAUNCHED
