#!/usr/bin/env bash
# Phase 5.8 Gate A offline evaluation chain 2 (DECISIONS_58 I17): one evaluation at a time (each loads the 1.8 GB outcome pool; parallel evaluations
# triggered systemd-oomd at 21:22 and 21:45). L1-DiT variants at the closed-loop sampling setting (2 samples x 2 DDIM steps), one output file per run.
# Stateless (eval58 skips keys present in its output file).   bash scripts/guard/launch.sh p58_evalq2 1G --env opman -- bash scripts/v58/evalq58b.sh
set -u; cd "$(dirname "$0")/../.."
D=results/phase_5_8/data/ga58.pt; A=results/phase_5_8/analysis
for u in p58_ev_mlpps p58_gt_mlp; do while systemctl --user is-active --quiet bdex-$u.service; do sleep 20; done; done
ev() { local n=$1; shift; bash scripts/guard/launch.sh p58_ev2_$n 8G --env opman --wait -- env OPLAY_DEVICE=cpu OMP_NUM_THREADS=8 PYTHONPATH=src python scripts/v58/eval58.py --data $D "$@"; echo "$(date +%H:%M:%S) evaluated $n"; }
ev ditps --models GA_L1_DIT_PS --out $A/gateA_offline_dit22.json --end-rule cum --clamp --s0 plan --samples 2 --steps 2
ev dit --models GA_L1_DIT --out $A/gateA_offline_dit22.json --end-rule cum --clamp --s0 plan --samples 2 --steps 2
ev odit --models GA_O_DIT --out $A/gateA_offline_odit.json
echo "$(date +%H:%M:%S) EVALQ58B_DONE"
