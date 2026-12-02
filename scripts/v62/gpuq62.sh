#!/usr/bin/env bash
# Phase 6.2 workstation GPU queue for Table II seeds 3-4 (user 12-02 08:40: Table II over 5 seeds; GiC row removed). Same recipes as seeds 0-2
# (equal data and protocol within Table II): F62m (ours, fm62, 40k, K = 2500 --plain), per-step DiT / PETS-style (l162, 80k, K = 2500, memory
# gate as perstep62.sh), DDIM objective ablation O62m (train62, 40k, K = 2500 --plain); then evalood61 and rank62 for the new seeds.
# Resumable: finished models are skipped, trainings resume from train_ckpt.pt, evalood / rank skip finished outputs.
#   bash scripts/guard/launch.sh p62_gpuq 1G --env opman -- bash scripts/v62/gpuq62.sh
set -u; cd "$(dirname "$0")/../.."; K=2500; log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_DEVICE=cuda)
avail_gb() { awk '/MemAvailable/{print int($2/1e6)}' /proc/meminfo; }
done_m() { [ -f "results/phase_6_2/models/$1/model.pt" ]; }
g() { local t=$1; shift; done_m "$t" && { log "skip $t"; return 0; }
  if systemctl --user is-active -q "bdex-p62_$t"; then log "wait $t (already running)"; while systemctl --user is-active -q "bdex-p62_$t"; do sleep 60; done
  else log "train $t $*"; bash scripts/guard/launch.sh "p62_$t" 40G --env opman_gpu --wait -- "${E[@]}" "$@"; fi
  done_m "$t" && log "done $t" || { log "FAILED $t"; exit 1; }; }
# E56 (user 08:55): Table III seed 0 comes first. When the laptop's shards are complete it writes results/phase_6_2/tab3/READY.json
# {"models": [[tag, shard dir], ...] in training order, "args": "<extra fm62 flags, e.g. --versions>"}; t3() trains every listed model that is
# not done before the next Table II job (Table II seeds 3-4 only fill the GPU meanwhile).
t3() { [ -f results/phase_6_2/tab3/READY.json ] || return 0
  python3 -c 'import json; d=json.load(open("results/phase_6_2/tab3/READY.json")); [print(t, s, d.get("args", "")) for t, s in d["models"]]' |
  while read -r t sh args; do g "$t" python scripts/v62/fm62.py --tag "$t" --seed 0 --steps 40000 --plain --shards "$sh" $args </dev/null; done; }
while systemctl --user is-active -q bdex-p62_rank_s12; do sleep 60; t3; done
gate() { touch results/phase_6_2/cov/.pause; for i in $(seq 60); do [ "$(avail_gb)" -ge 30 ] && break; log "waits for memory: $(avail_gb) GB"; sleep 60; done; ( sleep 600; rm -f results/phase_6_2/cov/.pause ) & }
# user 09:44: per-step flow-matching baseline (new Table I / II row) after Table III / IV seed 0 (scripts/v62/l1fm62.py), then its offline metrics
# Table III seed 0 offline metrics (E3.4: evalood61 rows + rank62 columns) for the six F62t3 models, before the per-step FM baseline
t3; M3=$(python3 -c 'import json; print(",".join(t for t, s in json.load(open("results/phase_6_2/tab3/READY.json"))["models"]))' 2>/dev/null)
[ -n "$M3" ] && { [ -f results/phase_6_2/evalood_tab3/F62t3_ours_L100_s0.json ] || bash scripts/guard/launch.sh p62_evalood_tab3 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood_tab3 EVALOOD_MODELS=results/phase_6_2/models "${E[@]}" python scripts/v61/evalood61.py --models $M3
  [ -f results/phase_6_2/rank_tab3/F62t3_ours_L100_s0.json ] || bash scripts/guard/launch.sh p62_rank_tab3 16G --env opman_gpu --wait -- "${E[@]}" python scripts/v62/rank62.py --models $M3 --out results/phase_6_2/rank_tab3; }
# 14:56 CUDA OOM: the per-step model needs about 16 GB of GPU memory and other users' jobs held 8 GB -> l1fm() runs only when >= 17 GB are
# free (same recipe as P62_l1dit, batch unchanged); otherwise it is retried before every later job, which fill the GPU meanwhile.
gpu_free() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1; }
l1fm() { local s; for s in 0 1 2; do done_m P62_l1fm_s$s || { l1fm1 $s; return 0; }; done; }   # E67: per-step FM seeds 0-2 (Table II: 3 seeds)
l1fm1() { local s=$1 t=P62_l1fm_s$1; local host=0
  # 19:30 user: per-step FM before per-step diffusion -> if the GPU lacks 17 GB, run with the tables in host memory (L1FM_HOST=1, same recipe)
  if [ "$(gpu_free)" -lt 17000 ]; then { [ "$(gpu_free)" -ge 6000 ] && [ "$(avail_gb)" -ge 32 ]; } || { log "$t deferred: $(gpu_free) MiB GPU, $(avail_gb) GB host free"; return 0; }; host=1; fi
  [ $host = 1 ] || gate; bash scripts/guard/launch.sh p62_$t 40G --env opman_gpu --wait -- "${E[@]}" L1FM_HOST=$host python scripts/v62/l1fm62.py train --step-subset $K --family dit --tag $t --seed $s --steps 80000
  done_m $t && log "done $t" || log "$t not finished (retried later)"; }
t3; l1fm
done_m P62_l1fm_s0 && [ ! -f results/phase_6_2/evalood/P62_l1fm_s0.json ] && bash scripts/guard/launch.sh p62_evalood_l1fm 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood EVALOOD_MODELS=results/phase_6_2/models "${E[@]}" python scripts/v61/evalood61.py --models P62_l1fm_s0
done_m P62_l1fm_s0 && [ ! -f results/phase_6_2/rank_l1fm/P62_l1fm_s0.json ] && bash scripts/guard/launch.sh p62_rank_l1fm 16G --env opman_gpu --wait -- "${E[@]}" python scripts/v62/rank62.py --models P62_l1fm_s0 --out results/phase_6_2/rank_l1fm
for s in 3 4; do t3; l1fm; g F62m_s$s python scripts/v62/fm62.py --tag F62m_s$s --seed $s --steps 40000 --step-subset $K --plain; done
# E62 (user 12-02 17:08): Table III L100 pair over three training seeds -> seeds 1-2 of F62t3_{cov,ours}_L100 (same recipe and shards as seed 0)
for s in 1 2; do for sc in cov ours; do g F62t3_${sc}_L100_s$s python scripts/v62/fm62.py --tag F62t3_${sc}_L100_s$s --seed $s --steps 40000 --plain --shards results/phase_6_2/tab3/shards/${sc}_L100 --versions all; done; done
# E68 (user 20:08): Table III = L100 only, three seeds, offline metrics + closed loop -> offline metrics of the L100 seeds 1-2 right away
M100=F62t3_cov_L100_s1,F62t3_ours_L100_s1,F62t3_cov_L100_s2,F62t3_ours_L100_s2
[ -f results/phase_6_2/evalood_tab3/F62t3_ours_L100_s2.json ] || bash scripts/guard/launch.sh p62_evalood_t3l100 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood_tab3 EVALOOD_MODELS=results/phase_6_2/models "${E[@]}" python scripts/v61/evalood61.py --models $M100
[ -f results/phase_6_2/rank_tab3_l100/F62t3_ours_L100_s2.json ] || bash scripts/guard/launch.sh p62_rank_t3l100 16G --env opman_gpu --wait -- "${E[@]}" python scripts/v62/rank62.py --models $M100 --out results/phase_6_2/rank_tab3_l100
# 16:38: the small DDIM-ablation models first (fit next to other projects' GPU jobs), then the ~16 GB per-step ones
for s in 3 4; do t3; l1fm; g O62m_s$s python scripts/v62/train62.py --tag O62m_s$s --seed $s --steps 40000 --step-subset $K --plain; done
# 20:12: Table II offline metrics of ours / DDIM seeds 3-4 as soon as those models exist (not after the per-step models)
M34=F62m_s3,F62m_s4,O62m_s3,O62m_s4
[ -f results/phase_6_2/evalood/O62m_s4.json ] || bash scripts/guard/launch.sh p62_evalood_s34a 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood EVALOOD_MODELS=results/phase_6_2/models "${E[@]}" python scripts/v61/evalood61.py --models $M34
[ -f results/phase_6_2/rank_s34/O62m_s4.json ] || bash scripts/guard/launch.sh p62_rank_s34a 16G --env opman_gpu --wait -- "${E[@]}" python scripts/v62/rank62.py --models $M34 --out results/phase_6_2/rank_s34
for s in 3 4; do for f in dit mlp; do t3; l1fm; t=P62_l1${f}_s$s; done_m "$t" && continue
  { done_m P62_l1fm_s0 && done_m P62_l1fm_s1 && done_m P62_l1fm_s2; } || { log "$t waits: per-step FM seeds 0-2 go first (E66/E67)"; while ! { done_m P62_l1fm_s0 && done_m P62_l1fm_s1 && done_m P62_l1fm_s2; }; do sleep 300; l1fm; done; }
  until [ "$(gpu_free)" -ge 17000 ]; do log "$t waits for GPU memory: $(gpu_free) MiB free"; sleep 300; done   # 16:37: per-step models need ~16 GB
  touch results/phase_6_2/cov/.pause; for i in $(seq 60); do [ "$(avail_gb)" -ge 30 ] && break; log "waits for memory: $(avail_gb) GB"; sleep 60; done
  ( sleep 600; rm -f results/phase_6_2/cov/.pause ) &
  g "$t" python scripts/v62/l162.py train --step-subset $K --family $f --tag "$t" --seed $s --steps 80000; done; done
t3
M=P62_l1dit_s3,P62_l1dit_s4,P62_l1mlp_s3,P62_l1mlp_s4
[ -f results/phase_6_2/evalood/P62_l1mlp_s4.json ] || bash scripts/guard/launch.sh p62_evalood_s34 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood EVALOOD_MODELS=results/phase_6_2/models "${E[@]}" python scripts/v61/evalood61.py --models $M
[ -f results/phase_6_2/rank_s34/P62_l1mlp_s4.json ] || bash scripts/guard/launch.sh p62_rank_s34 16G --env opman_gpu --wait -- "${E[@]}" python scripts/v62/rank62.py --models $M --out results/phase_6_2/rank_s34
L=P62_l1fm_s1,P62_l1fm_s2   # E67: offline metrics of per-step FM seeds 1-2
[ -f results/phase_6_2/evalood/P62_l1fm_s2.json ] || bash scripts/guard/launch.sh p62_evalood_l1fm12 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood EVALOOD_MODELS=results/phase_6_2/models "${E[@]}" python scripts/v61/evalood61.py --models $L
[ -f results/phase_6_2/rank_l1fm/P62_l1fm_s2.json ] || bash scripts/guard/launch.sh p62_rank_l1fm12 16G --env opman_gpu --wait -- "${E[@]}" python scripts/v62/rank62.py --models $L --out results/phase_6_2/rank_l1fm12
log "GPUQ62_DONE"
