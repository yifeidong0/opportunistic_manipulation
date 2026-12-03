#!/usr/bin/env bash
# Phase 6.2 Table III goal-free row (E71, user 12-03): workstation queue from the end of the goal-free collection to the closed loops.
#   1 wait until every combination holds its L100 budget on disk: workstation share results/phase_6_2/gf/data + laptop share rsynced to
#     results/phase_6_2/gf_lap/data (tab3_62.py gf-ready; or the marker results/phase_6_2/gf_lap/COMPLETE), and the laptop copy has stopped growing
#   2 stop the goal-free orchestrator (it restarts itself otherwise) and let its workers finish
#   3 tab3_62.py gf-subsets -> gf-links -> shards --scheme gf -> gf-filter   (results/phase_6_2/tab3/shards/gf_L100, summary_gf.json)
#   4 per seed 0-2: train F62t3_gf_L100_s<k> (same recipe as F62t3_{cov,ours}_L100: fm62 40k --plain --versions all), then start its closed loop
#     E31h1_F62t3_gf_L100_s<k> on TEST62 (same controller command as the cov / ours runs) as its own unit bdex-p62_t3cl_gf100_s<k>
#   5 offline metrics of the three models (evalood61, rank62 -> evalood_tab3 as the cov / ours seeds, rank_tab3_gf: rank62 resumes by batch files per model list)
# Resumable: every step skips finished work (subset / shard files, model.pt, finished trials); rerun the same command after a power loss.
#   bash scripts/guard/launch.sh p62_gfq 12G --env opman -- bash scripts/v62/gfq62.sh [units per closed loop, default 10; 7 if started 09-18]
set -u; cd "$(dirname "$0")/../.."; log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
h=$((10#$(date +%H))); U=${1:-10}; [ $# -eq 0 ] && [ "$h" -ge 9 ] && [ "$h" -lt 18 ] && U=7; P=8
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
T3=results/phase_6_2/tab3; LAP=results/phase_6_2/gf_lap
if [ ! -f $T3/summary_gf.json ]; then
  n0=-1
  while true; do
    if [ -f $LAP/COMPLETE ] || { "${E[@]}" python scripts/v62/tab3_62.py gf-ready | tail -1; [ "${PIPESTATUS[0]}" = 0 ]; }; then
      n=$(find $LAP/data -type f 2>/dev/null | wc -l); [ "$n" = "$n0" ] && [ "$n" -gt 0 ] && break; n0=$n; log "budgets on disk; laptop copy $n files, checking that it is stable"
    else n0=-1; fi
    sleep 180
  done
  log "collection complete -> stopping the goal-free orchestrator"; systemctl --user stop bdex-p62g_orch.service 2>/dev/null
  while [ "$(systemctl --user list-units --plain --no-legend 'bdex-p62g_w_*' | grep -c running)" -gt 0 ]; do sleep 30; done
  log "gf-subsets"; for k in $(seq 0 $((P - 1))); do "${E[@]}" python scripts/v62/tab3_62.py gf-subsets --part "$k" --parts "$P" & done; wait
  n=$(ls $T3/subsets_gf/*.json 2>/dev/null | wc -l); [ "$n" -ge 1206 ] || { log "FAILED subsets_gf incomplete $n"; exit 1; }
  log "gf-links"; "${E[@]}" python scripts/v62/tab3_62.py gf-links || { log "FAILED links"; exit 1; }
  log "shards gf"; for k in $(seq 0 $((P - 1))); do "${E[@]}" python scripts/v62/tab3_62.py shards --scheme gf --part "$k" --parts "$P" > results/logs/p62_gfq_shard$k.log 2>&1 & done; wait
  log "gf-filter"; "${E[@]}" python scripts/v62/tab3_62.py gf-filter || { log "FAILED filter"; exit 1; }
fi
log "summary_gf: $(cat $T3/summary_gf.json)"
G=("${E[@]}" OPLAY_DEVICE=cuda); M=""
for s in 0 1 2; do t=F62t3_gf_L100_s$s; M="$M${M:+,}$t"
  if [ ! -f results/phase_6_2/models/$t/model.pt ]; then
    log "train $t"; bash scripts/guard/launch.sh "p62_$t" 40G --env opman_gpu --wait -- "${G[@]}" python scripts/v62/fm62.py --tag $t --seed $s --steps 40000 --plain --shards $T3/shards/gf_L100 --versions all
    [ -f results/phase_6_2/models/$t/model.pt ] || { log "FAILED $t"; exit 1; }
  fi
  if ! systemctl --user is-active -q bdex-p62_t3cl_gf100_s$s && [ ! -f results/phase_6_1/checks/E31h1_$t/summary.json ]; then
    log "closed loop E31h1_$t ($U units)"
    bash scripts/guard/launch.sh p62_t3cl_gf100_s$s 1G --env opman -- "${E[@]}" python scripts/v62/wscheck_fm62.py --method wm --tag E31h1_$t --model results/phase_6_2/models/$t --trials docs/cross_effector_wm_6_2/TEST62.json --decisions 48 --contact3 --collect 0 --restore 0 --units $U
    sleep 30                                                                                       # never two controllers in the same second (control.json race)
  fi
done
[ -f results/phase_6_2/evalood_tab3/F62t3_gf_L100_s2.json ] || bash scripts/guard/launch.sh p62_evalood_t3gf 16G --env opman_gpu --wait -- env EVALOOD_OUT=results/phase_6_2/evalood_tab3 EVALOOD_MODELS=results/phase_6_2/models "${G[@]}" python scripts/v61/evalood61.py --models $M
[ -f results/phase_6_2/rank_tab3_gf/F62t3_gf_L100_s2.json ] || bash scripts/guard/launch.sh p62_rank_t3gf 16G --env opman_gpu --wait -- "${G[@]}" python scripts/v62/rank62.py --models $M --out results/phase_6_2/rank_tab3_gf
log "waiting for the closed loops"; while systemctl --user list-units --plain --no-legend 'bdex-p62_t3cl_gf100_s*' | grep -q running; do sleep 120; done
"${E[@]}" python scripts/v62/score_test62.py E31h1_F62t3_ours_L100_s0 E31h1_F62t3_gf_L100_s0 E31h1_F62t3_cov_L100_s0; for s in 1 2; do "${E[@]}" python scripts/v62/score_test62.py E31h1_F62t3_ours_L100_s$s E31h1_F62t3_gf_L100_s$s E31h1_F62t3_cov_L100_s$s; done
log "GFQ62_DONE"
