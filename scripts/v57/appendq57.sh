#!/usr/bin/env bash
# Phase 5.7: append each trained minimal-recipe model to the Dev55 manifest (final controller, original budget + stop) once its metrics.json exists.
set -u; cd "$(dirname "$0")/../.."
M=results/phase_5_7/manifests/dev57.txt; C="--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
for tag in F05 F10 F25 F50 S_teacher S_old S_seek M1 Hs Hl; do
  until [ -f results/phase_5_7/models/$tag/metrics.json ] || grep -q "FAILED $tag" results/logs/p57_trainq.log 2>/dev/null; do sleep 30; done
  [ -f results/phase_5_7/models/$tag/metrics.json ] && { grep -q "^D_$tag|" $M || echo "D_$tag|$C --model pc57:results/phase_5_7/models/$tag" >> $M; echo "$(date +%H:%M:%S) appended D_$tag"; }
done
echo "$(date +%H:%M:%S) APPENDQ57_DONE"
