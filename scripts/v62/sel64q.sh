#!/usr/bin/env bash
# Phase 6.2 Table IV E64 seed queue on the workstation (user E67, 12-02 19:40: Table IV seeds 1 and 2 have priority among the extra seeds).
# Per seed s (model F62m_s$s): (1) the workstation's selection share (SEL64_SEL_TRIALS_ws.json, forward + reverse controllers), (2) help with
# the laptop's share from its end (finished or running trials are skipped), (3) when all 10 050 selection records exist locally (the laptop
# rsyncs its share), select + evaluation trials (900, Table I planner: 48 decisions, K 8, 10 steps), (4) the evaluation run. Resumable:
# every stage skips finished trials; rerun this script after a power loss.
#   bash scripts/guard/launch.sh p62_sel64q 1G --env opman -- bash scripts/v62/sel64q.sh [U]
set -u; cd "$(dirname "$0")/../.."; U=${1:-20}; log() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
ENV=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
D=docs/cross_effector_wm_6_2
[ -f $D/SEL64_SEL_TRIALS_laptop_rev.json ] || python3 -c "import json; d=json.load(open('$D/SEL64_SEL_TRIALS_laptop.json')); d['trials']=d['trials'][::-1]; json.dump(d, open('$D/SEL64_SEL_TRIALS_laptop_rev.json', 'w'))"
ws() { "${ENV[@]}" python scripts/v62/wscheck_sel64.py --method wm --tag "$1" --model "results/phase_6_2/models/$2" --trials "$3" --decisions "$4" --contact3 --collect 0 --restore 0 --units "$5"; }
nrec() { find "results/phase_6_1/checks/$1" -name 'root_*.json' 2>/dev/null | wc -l; }
for s in 0 1 2; do
  m=F62m_s$s; ST=SEL64_SEL_$m; ET=SEL64_EVAL_$m; O=results/phase_6_2/sel64/$m
  log "seed $s: selection, workstation share"
  # 00:33: start the two controllers 10 s apart -- started together they race on results/phase_6_1/control.json (shared control.tmp) and one dies
  ws $ST $m $D/SEL64_SEL_TRIALS_ws.json 16 $U & sleep 10; ws $ST $m $D/SEL64_SEL_TRIALS_ws_rev.json 16 $((U / 2)) & wait
  log "seed $s: helping with the laptop share from its end"
  ws $ST $m $D/SEL64_SEL_TRIALS_laptop_rev.json 16 $U
  until [ "$(nrec $ST)" -ge 10050 ]; do log "seed $s waits for the laptop records: $(nrec $ST) / 10050"; sleep 600; ws $ST $m $D/SEL64_SEL_TRIALS_laptop_rev.json 16 $U; done
  [ -f $O/select.json ] || "${ENV[@]}" python scripts/v62/sel64.py select --sel-tag $ST --out $O/select.json
  [ -f $O/eval_trials.json ] || "${ENV[@]}" python scripts/v62/sel64.py eval-trials --select $O/select.json --out $O/eval_trials.json
  log "seed $s: evaluation (900 trials)"
  ws $ET $m $O/eval_trials.json 48 $U
  "${ENV[@]}" python scripts/v62/sel64.py table --select $O/select.json --eval-tag $ET | tee $O/table.txt
done
log "SEL64Q_DONE"
