#!/usr/bin/env bash
# Phase 3.10 L1 corrected-geometry chain (RESULTS §14), resumable: after P310L play is complete, fine-tune l1_38b -> l1_310c on the GPU
# (opman_gpu; 1500 steps, lr 3e-4, fixed before training), then the offline gate on the 226 held-out P310 segments (parts A and B, as the
# WM videos) with scripts/v310/wmeval310.py. Every step skips work whose output exists.
set -euo pipefail; cd "$(dirname "$0")/../.."
M=results/phase_3_10/models/l1_310c
if [[ ! -f $M/train_state.json ]]; then
  mkdir -p $M; cp results/phase_3_8/models/l1_38b/ensemble.pt results/phase_3_8/models/l1_38b/config.json $M/; echo '{"it": -1, "steps": 0, "note": "fine-tune init from l1_38b"}' > $M/train_state.json
fi
if ! grep -q '"finished": true' $M/train_state.json; then
  scripts/guard/launch.sh p310_l1c 10G --env opman_gpu --wait -- env OPLAY_DEVICE=cuda OPLAY_GPU_FRACTION=0.8 PYTHONPATH=src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json python scripts/v38/train38_l1.py --roots results/phase_3_10/play/P310L --out $M --steps 1500 --lr 3e-4 --batch 256 --kmax 16
fi
E="env OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu OMP_NUM_THREADS=1"
# respect the global worker cap (all p* units <= 11): wait for a free slot before each CPU launch
slot() { while [ "$(systemctl --user list-units 'bdex-p*' --no-legend --state=active | wc -l)" -ge 11 ]; do sleep 20; done; }
slot; scripts/guard/launch.sh p310_wmevA 6G -- $E python scripts/v310/wmeval310.py --root results/phase_3_10/play/P310 --wm-a results/phase_3_8/models/l1_38b --wm-b $M --n 180 --seed 0 --out results/phase_3_10/analysis/wmeval310_A.json
sleep 25; slot; scripts/guard/launch.sh p310_wmevB 6G -- env OPLAY_WM_ROOTS=rest OPLAY_WM_UNIQUE=0 $E python scripts/v310/wmeval310.py --root results/phase_3_10/play/P310 --wm-a results/phase_3_8/models/l1_38b --wm-b $M --n 100 --seed 1 --out results/phase_3_10/analysis/wmeval310_B.json
while systemctl --user is-active --quiet bdex-p310_wmevA || systemctl --user is-active --quiet bdex-p310_wmevB; do sleep 30; done
echo "$(date +%H:%M) l1chain done"
