#!/usr/bin/env bash
# Phase 5.8 Gate A offline evaluation chain (one writer of gateA_offline.json at a time; stateless: eval58 skips evaluated keys, gate58 rewrites
# its key). Waits for the models. CPU only (the laptop GPU is reserved for training; DECISIONS_58 I5). Deployable L1 settings (DECISIONS_58 I9-I11): cumulative end rule, clamp, planning-time start state.
#   bash scripts/guard/launch.sh p58_evalq 1G --env opman -- bash scripts/v58/evalq58.sh
set -u; cd "$(dirname "$0")/../.."
GPY=~/miniconda3/envs/opman_gpu/bin/python; D=results/phase_5_8/data/ga58.pt; O=results/phase_5_8/analysis/gateA_offline.json; M=results/phase_5_8/models
while systemctl --user is-active --quiet bdex-p58_evdit.service; do sleep 20; done
ev() { bash scripts/guard/launch.sh p58_ev_$1 10G --env opman --wait -- env OPLAY_DEVICE=cpu OMP_NUM_THREADS=8 PYTHONPATH=src python scripts/v58/eval58.py --data $D --models $1 --out $O "${@:2}"; echo "$(date +%H:%M:%S) evaluated $1 $*"; }
ev GA_O_DIT
for t in GA_L1_MLP_PS GA_L1_DIT_PS; do while [ ! -f $M/$t/model.pt ]; do sleep 30; done; ev $t --end-rule cum --clamp --s0 plan; done
ev GA_L1_MLP_PS --end-rule cum --clamp
gt() { bash scripts/guard/launch.sh p58_gt_$1 10G --env opman --wait -- env OMP_NUM_THREADS=4 OPLAY_DEVICE=cpu PYTHONPATH=src python scripts/v58/gate58.py --data $D --l1 $1 --o $2 "${@:3}"; echo "$(date +%H:%M:%S) gate $1 $2"; }
gt GA_L1_MLP_PS GA_O_MLP
gt GA_L1_DIT_PS GA_O_DIT --samples 2 --steps 2
echo "$(date +%H:%M:%S) EVALQ58_DONE"
