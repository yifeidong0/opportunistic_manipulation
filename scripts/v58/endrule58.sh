#!/usr/bin/env bash
# Phase 5.8 Gate A: L1 end-rule / clamp variants on the validation split (DECISIONS_58 I9). Stateless: eval58 skips keys already in the json.
set -u; cd "$(dirname "$0")/../.."
D=results/phase_5_8/data/ga58.pt; O=results/phase_5_8/analysis/gateA_offline.json; M=${1:-GA_L1_MLP}
export OMP_NUM_THREADS=4 PYTHONPATH=src OPLAY_DEVICE=cpu
python scripts/v58/eval58.py --data $D --models $M --out $O --end-rule cum
python scripts/v58/eval58.py --data $D --models $M --out $O --end-rule cum --clamp
python scripts/v58/diag58.py --data $D --model $M --out results/phase_5_8/analysis/diag_${M}_cum_clamp.json --end-rule cum --clamp
echo "$(date +%H:%M:%S) ENDRULE58_DONE $M"
