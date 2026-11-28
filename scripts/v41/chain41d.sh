#!/usr/bin/env bash
# chain41c = chain41b without A2 and A8 (dropped 01:45 to recover the time lost to two divergent A1 runs; recipe v3 = QK-norm attention).
# chain41d = chain41c reduced at 04:12 to A0 A1 A3 A4 A7 A10 (A5 A6 A9 A11 dropped: two-pass mode-first variants train at 1 step/s) and PROMOTE_N 1.
# Phase 4.1 GPU chain (one guarded unit, resumable: finished models are skipped, interrupted ones resume from ckpt.pt):
#   1. screening A0..A9 at $STEPS steps (default 3000) on the admitted development data;
#   2. wait for the matched-sibling collection (queue unit bdex-q41_play inactive) or the deadline $DEADLINE (default 02:45), freeze the
#      collected set (results/phase_4_1/play/M/.frozen), train A10 and A11 on it;
#   3. wait for the offline screening verdict results/phase_4_1/analysis/promote41.txt (written by scripts/v41/gate41.py --watch once all
#      to $PSTEPS steps (default 9000; PROMOTE_N = 2 of the promote41.txt list; optimizer checkpoints of non-promoted variants are removed) in results/phase_4_1/models/<v>_p
#      by resuming the screening checkpoint (the cosine schedule is re-spanned to PSTEPS; documented in RUN_LOG_41).
#   scripts/guard/launch.sh g41_chain 14G --env opman_gpu -- bash scripts/v41/chain41.sh
set -u; cd "$(dirname "$0")/../.."
STEPS=${STEPS:-3000}; PSTEPS=${PSTEPS:-9000}; PROMOTE_N=${PROMOTE_N:-1}; DEADLINE=${DEADLINE:-"02:45"}; PDEADLINE=${PDEADLINE:-"06:30"}
train() { local v=$1 out=$2 steps=$3; if [ -f "$out/metrics.json" ]; then echo "[chain41] skip $out (done)"; return; fi; echo "[chain41] $(date '+%H:%M:%S') train $v -> $out ($steps steps)"; env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v41/train41.py --variant "$v" --out "$out" --steps "$steps"; }
for v in A0 A1 A3 A4 A7; do train $v results/phase_4_1/models/$v $STEPS; done
dl=$(date -d "$DEADLINE" +%s); [ "$dl" -lt "$(date +%s)" ] && dl=$((dl + 86400))
while systemctl --user is-active bdex-q41_play >/dev/null 2>&1 && [ "$(date +%s)" -lt "$dl" ]; do sleep 60; done
if [ ! -f results/phase_4_1/play/M/.frozen ]; then date '+%Y-%m-%d %H:%M:%S' > results/phase_4_1/play/M/.frozen; ls results/phase_4_1/play/M | grep -v '^\.' | wc -l >> results/phase_4_1/play/M/.frozen; fi
echo "[chain41] $(date '+%H:%M:%S') matched data frozen: $(head -2 results/phase_4_1/play/M/.frozen | tr '\n' ' ') contexts"
train A10 results/phase_4_1/models/A10 $STEPS
touch results/phase_4_1/models/.screen_done; echo "[chain41] $(date '+%H:%M:%S') screening trainings done"
pdl=$(date -d "$PDEADLINE" +%s); [ "$pdl" -lt "$(date +%s)" ] && pdl=$((pdl + 86400))
while [ ! -f results/phase_4_1/analysis/promote41.txt ] && [ "$(date +%s)" -lt "$pdl" ]; do sleep 60; done
if [ -f results/phase_4_1/analysis/promote41.txt ]; then
  PROM=$(grep -v "^#" results/phase_4_1/analysis/promote41.txt | head -n $PROMOTE_N | tr "\n" " ")
  for v in A0 A1 A3 A4 A7 A10; do case " $PROM " in *" $v "*) ;; *) [ -f results/phase_4_1/models/$v/ckpt.pt ] && { rm -f results/phase_4_1/models/$v/ckpt.pt; echo "[chain41] removed optimizer checkpoint of non-promoted $v (dit.pt kept)"; } ;; esac; done
  for v in $PROM; do
    out=results/phase_4_1/models/${v}_p; mkdir -p "$out"; [ -f "$out/ckpt.pt" ] || cp results/phase_4_1/models/$v/ckpt.pt "$out/ckpt.pt"; train $v "$out" $PSTEPS
  done
else
  echo "[chain41] no promotion verdict by $PDEADLINE"
fi
touch results/phase_4_1/models/.chain_done; echo "[chain41] $(date '+%H:%M:%S') chain done"
