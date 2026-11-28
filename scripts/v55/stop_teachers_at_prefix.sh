#!/usr/bin/env bash
# Stop the T1 / T0ext Test55 workers once each arm has completed the 48-root prefix (DECISIONS D20); learner arms continue to 96 roots.
set -u; cd "$(dirname "$0")/../.."
cnt() { n=0; for r in $(seq 500 547); do for t in reorient reposition repose; do [ -f results/phase_5_5/eval/test55/$t/$1/root_$r.json ] && n=$((n+1)); done; done; echo $n; }
for tag in T1 T0ext; do
  until [ $(cnt $tag) -ge 144 ]; do sleep 20; done
  for f in 500 506 512 518; do systemctl --user stop bdex-p55_test_${tag}_$f; done
  echo "$(date +%H:%M) stopped $tag workers at prefix completion" >> results/phase_5_5/logs/ops.log
done
