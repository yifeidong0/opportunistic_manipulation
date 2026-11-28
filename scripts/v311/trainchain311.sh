#!/usr/bin/env bash
# Phase 3.11 training chain for one collection seed (run as ONE guarded unit on the GPU env; resumable: every step skips existing outputs):
#   1. seg311 per arm (U / P / G1 / G2) -> results/phase_3_11/segments/seg311_<arm>_s<S>.npz
#   2. L2-311 per arm: from scratch (M = 3, 60 epochs, Huber + balance 3) -> l2_<arm>_s<S>; historical init from l2_38b_all_s0 (20 epochs, lr 3e-4) -> l2_<arm>_s<S>h
#   3. L1 fine-tune from l1_38b per arm (1500 steps, lr 3e-4) -> results/phase_3_11/models/l1_<arm>_s<S>
#   4. offline physical evaluation of every L2 on the pooled held-out lineages (train311_l2.py eval) -> results/phase_3_11/analysis/l2eval_s<S>.json;
#      L1 free-running evaluation (wmeval311.py, CPU) -> results/phase_3_11/analysis/wmeval311_s<S>.json
#   scripts/guard/launch.sh g311_train_s0 10G --env opman_gpu -- bash scripts/v311/trainchain311.sh 0
set -euo pipefail
S="${1:-0}"; export PYTHONPATH=src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.6
P=results/phase_3_11/play/s$S; SEG=results/phase_3_11/segments; MD=results/phase_3_11/models
for A in U P G1 G2; do
  [ -f $SEG/seg311_${A}_s$S.npz ] || python scripts/v311/seg311.py --roots $P/$A --tag ${A}_s$S --out $SEG
done
for A in G2 P U G1; do
  # (a) from scratch with the historical recipe (Huber, support-change balance 3); (b) historical initialisation from l2_38b_all_s0, fine-tuned (GATES A7)
  [ -f $MD/l2_${A}_s$S/model.pt ] || python scripts/v311/train311_l2.py train --seg $SEG/seg311_${A}_s$S.npz --tag ${A}_s$S --epochs 60 --seed $S --M 3
  [ -f $MD/l2_${A}_s${S}h/model.pt ] || python scripts/v311/train311_l2.py train --seg $SEG/seg311_${A}_s$S.npz --tag ${A}_s${S}h --epochs 20 --lr 3e-4 --seed $S --M 3 --init38 results/phase_3_8/models/l2_38b_all_s0
done
for A in G2 P U G1; do
  O=$MD/l1_${A}_s$S
  if [ ! -f $O/train_state.json ] || ! grep -q finished $O/train_state.json; then
    if [ ! -f $O/ensemble.pt ]; then mkdir -p $O; cp results/phase_3_8/models/l1_38b/ensemble.pt results/phase_3_8/models/l1_38b/config.json $O/; echo '{"it": -1}' > $O/train_state.json; fi
    python scripts/v38/train38_l1.py --roots $P/$A --out $O --steps 1500 --lr 3e-4
  fi
done
python scripts/v311/train311_l2.py eval --seg $SEG/seg311_U_s$S.npz $SEG/seg311_P_s$S.npz $SEG/seg311_G1_s$S.npz $SEG/seg311_G2_s$S.npz --models U_s$S P_s$S G1_s$S G2_s$S U_s${S}h P_s${S}h G1_s${S}h G2_s${S}h --out results/phase_3_11/analysis/l2eval_s$S.json
python scripts/v311/wmeval311.py --seed $S --arms U P G1 G2 --models results/phase_3_8/models/l1_38b $MD/l1_U_s$S $MD/l1_P_s$S $MD/l1_G1_s$S $MD/l1_G2_s$S --n 300 --out results/phase_3_11/analysis/wmeval311_s$S.json || true
echo "trainchain311 s$S done $(date '+%H:%M')"
