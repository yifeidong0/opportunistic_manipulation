#!/usr/bin/env bash
# Phase 4.2 reduced Stage A / B on the GPU after the Phase 4.1 chain (resumable; finished models skipped):
#   D = the top promoted Phase 4.1 variant's configuration (results/phase_4_1/analysis/promote41.txt, first line), trained from scratch for
#   $STEPS steps on the nested volume levels X0.03 / X0.1 / X0.3 / X1 (scene-hash subsets, scripts/v42/manifests42.py), then on the
#   volume-controlled diversity levels C1 / C3 / C5 / C10 (fixed 1,500 training episodes). One seed (0) tonight; three seeds and the
#   matched-input ensemble E are pending (RUN_LOG_42).
#   scripts/guard/launch.sh g42_chain 14G --env opman_gpu -- bash scripts/v42/chain42.sh
set -u; cd "$(dirname "$0")/../.."
STEPS=${STEPS:-2000}; WAIT=${WAIT:-1}
if [ "$WAIT" = "1" ]; then while [ ! -f results/phase_4_1/models/.chain_done ]; do sleep 60; done; fi
V=$(grep -v '^#' results/phase_4_1/analysis/promote41.txt | head -1); CFG=results/phase_4_1/models/${V}_p; [ -f "$CFG/dit.pt" ] || CFG=results/phase_4_1/models/$V
echo "[chain42] $(date '+%H:%M:%S') D configuration from $V ($CFG)"; echo "$V $CFG" > results/phase_4_2/manifests/D_source.txt
train() { local out=$1 sub=$2; if [ -f "$out/metrics.json" ]; then echo "[chain42] skip $out"; return; fi; echo "[chain42] $(date '+%H:%M:%S') train $out ($sub)"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v41/train41.py --variant "$V" --cfg-from "$CFG" --subset "$sub" --out "$out" --steps "$STEPS" --val-every 1000 && rm -f "$out/ckpt.pt"; }   # optimizer checkpoint removed after completion (disk); dit.pt kept
for f in 0.03 0.1 0.3 1.0; do train results/phase_4_2/models/D_x${f}_s0 results/phase_4_2/manifests/subset_x${f}.json; done
for c in 1 3 5 10; do train results/phase_4_2/models/D_c${c}_s0 results/phase_4_2/manifests/subset_c${c}.json; done
touch results/phase_4_2/models/.chain_done; echo "[chain42] $(date '+%H:%M:%S') done"
