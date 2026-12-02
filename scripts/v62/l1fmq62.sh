#!/usr/bin/env bash
# Phase 6.2 per-step flow-matching seeds 0-2 (E57 / E66 / E67), polling queue: every minute it checks the GPU and host memory and starts the
# next seed as soon as either >= 17 GB GPU memory is free (tables on the GPU, as P62_l1dit) or >= 6 GB GPU and >= 32 GB host memory are free
# (L1FM_HOST=1: tables in host memory, same batches and arithmetic). Runs in parallel with gpuq2_62.sh. Then offline metrics (evalood61,
# rank62) of the three seeds. Resumable (finished models skipped, training resumes from train_ckpt.pt).
#   bash scripts/guard/launch.sh p62_l1fmq 1G --env opman -- bash scripts/v62/l1fmq62.sh
set -u; cd "$(dirname "$0")/../.."; log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_DEVICE=cuda)
done_m() { [ -f "results/phase_6_2/models/$1/model.pt" ]; }
gpu_free() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1; }
avail_gb() { awk '/MemAvailable/{print int($2/1e6)}' /proc/meminfo; }
for s in 0 1 2; do t=P62_l1fm_s$s; n=0
  # E70 (user 21:12): Table IV is more important -> seeds 1-2 only after Table IV seed 1 is evaluated (sel64q writes its table.txt)
  # 23:45 user "use all GPU": seeds 1-2 may start before Table IV seed 1 in GPU mode only (tables on the GPU, no long host-RAM use)
  if [ $s -ge 1 ] && ! done_m $t; then until [ -s results/phase_6_2/sel64/F62m_s1/table.txt ] || { [ "$(gpu_free)" -ge 17000 ] && [ "$(avail_gb)" -ge 30 ]; }; do [ $((n % 6)) -eq 0 ] && log "$t waits (Table IV seed 1, or GPU >= 17 GB + host >= 30 GB)"; n=$((n + 1)); sleep 120; done; fi
  until done_m $t; do
    if systemctl --user is-active -q "bdex-p62_$t"; then sleep 60; continue; fi
    g=$(gpu_free); a=$(avail_gb); host=
    if [ "$g" -ge 17000 ] && [ "$a" -ge 30 ]; then host=0; elif [ "$g" -ge 6000 ] && [ "$a" -ge 28 ]; then host=1; fi   # 20:24: 28 GB (no pin_memory copy any more)
    if [ -z "$host" ]; then [ $((n % 15)) -eq 0 ] && log "$t waits: GPU $g MiB, host $a GB free"; n=$((n + 1)); sleep 60; continue; fi
    log "start $t (L1FM_HOST=$host; GPU $g MiB, host $a GB free)"
    bash scripts/guard/launch.sh "p62_$t" 40G --env opman_gpu --wait -- "${E[@]}" L1FM_HOST=$host python scripts/v62/l1fm62.py train --step-subset 2500 --family dit --tag $t --seed $s --steps 80000
    done_m $t && log "done $t" || { log "$t stopped before finishing (retried; resumes from its checkpoint)"; sleep 120; }
  done
done
L=P62_l1fm_s0,P62_l1fm_s1,P62_l1fm_s2
[ -f results/phase_6_2/evalood/P62_l1fm_s2.json ] || bash scripts/guard/launch.sh p62_evalood_l1fm 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood EVALOOD_MODELS=results/phase_6_2/models "${E[@]}" python scripts/v61/evalood61.py --models $L
[ -f results/phase_6_2/rank_l1fm/P62_l1fm_s2.json ] || bash scripts/guard/launch.sh p62_rank_l1fm 16G --env opman_gpu --wait -- "${E[@]}" python scripts/v62/rank62.py --models $L --out results/phase_6_2/rank_l1fm
log "L1FMQ62_DONE"
