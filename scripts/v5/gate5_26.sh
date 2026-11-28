#!/usr/bin/env bash
# 5.26 gates with DISTINCT record tags (the chain's first gate run reused the cached 5.20 records because the model basenames collided): models
# results/phase_5/5.26/H/{ens_s0_26,dit_x0_s0_26} on the frozen dev / confirm sets -> gate records H_<set>__{dit5_dit_x0_s0_26,ens5_ens_s0_26}.
set -u; cd "$(dirname "$0")/../.."; roots="results/phase_5/5.12/H results/phase_5/5.01/H results/phase_5/5.26/H"
for set in dev confirm; do
  extra=""; [ "$set" = confirm ] && extra="--confirm-roots results/phase_5/5.20/H/confirm_r0"
  echo "[gate26] $(date '+%H:%M:%S') gate5 H $set"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v5/gate5.py --track H --roots $roots --set $set $extra --models dit:results/phase_5/5.26/H/dit_x0_s0_26 ens:results/phase_5/5.26/H/ens_s0_26
  PYTHONPATH=src python scripts/v5/gate5.py --track H --set $set --roots $roots --table >/dev/null
done
echo "[gate26] $(date '+%H:%M:%S') done"
