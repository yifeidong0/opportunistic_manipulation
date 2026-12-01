#!/usr/bin/env bash
# Phase 6.2 workstation W4 -> W5 chain (user 12-01 11:40): after the per-step data parts (bdex-p62_l1d_*) finish, merge them and train the
# per-step models in order DiT s0, MLP s0, DiT s1, MLP s1, DiT s2, MLP s2 (EXECUTION_62 E1.2 / E1.3; step subset K = 2500). Resumable: a
# finished merge / model is skipped, so rerunning this script after a power loss continues where it stopped.
#   bash scripts/guard/launch.sh p62_perstep 1G --env opman -- bash scripts/v62/perstep62.sh
set -u; cd "$(dirname "$0")/../.."; K=2500; log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
free_gb() { df -BG --output=avail . | tail -1 | tr -dc 0-9; }
while systemctl --user list-units 'bdex-p62_l1d_*' --no-legend | grep -q running; do sleep 60; done
n=$(grep -l "DATA161_DONE" results/logs/p62_l1d_*.log | wc -l); [ "$n" -ge 18 ] || { log "only $n of 18 data parts finished: stop"; exit 1; }
if [ ! -f results/phase_6_2/l1data/L62000.npz ]; then
  until [ "$(free_gb)" -ge 12 ]; do log "merge waits: $(free_gb) GB free (< 12)"; sleep 600; done
  bash scripts/guard/launch.sh p62_l1merge 30G --env opman --wait -- "${E[@]}" python scripts/v62/l162.py merge --step-subset $K
  [ -f results/phase_6_2/l1data/L62000.npz ] || { log "merge failed"; exit 1; }
fi
log "merged: $(du -sh results/phase_6_2/l1data/L62000.npz | cut -f1)"
for s in 0 1 2; do for f in dit mlp; do
  t=P62_l1${f}_s$s; [ -f "results/phase_6_2/models/$t/model.pt" ] && continue
  log "train $t"; bash scripts/guard/launch.sh "p62_$t" 40G --env opman_gpu --wait -- "${E[@]}" OPLAY_DEVICE=cuda python scripts/v62/l162.py train --step-subset $K --family $f --tag "$t" --seed $s --steps 80000
  [ -f "results/phase_6_2/models/$t/model.pt" ] && log "done $t" || { log "FAILED $t"; exit 1; }
done; done
log "PERSTEP62_DONE"
