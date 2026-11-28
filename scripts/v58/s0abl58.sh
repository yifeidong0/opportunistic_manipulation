#!/usr/bin/env bash
# Phase 5.8 Gate A diagnostic: which part of the planning-time start state (TCP pose / twist vs initial contact modes) costs the L1 rollout accuracy.
set -u; cd "$(dirname "$0")/../.."
export OMP_NUM_THREADS=4 PYTHONPATH=src OPLAY_DEVICE=cpu; M=${1:-GA_L1_MLP}
for s in plan_m0teacher teacher_m0prior; do python scripts/v58/eval58.py --data results/phase_5_8/data/ga58.pt --models $M --out results/phase_5_8/analysis/gateA_offline.json --end-rule cum --clamp --s0 $s; done
echo "$(date +%H:%M:%S) S0ABL58_DONE $M"
