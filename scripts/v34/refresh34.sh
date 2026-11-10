#!/usr/bin/env bash
# Phase 3.4: every 10 min add the selections of newly scored test tasks (frozen variant) to the test queue; exits after all test tasks are scored.
set -uo pipefail
cd "$(dirname "$0")/../.."
VARIANT=${VARIANT:?}
while true; do
  n=$(ls results/phase_3_4/scores/r0/v34t_*.json results/phase_3_4/scores/r0/v34u_*.json 2>/dev/null | wc -l)
  python3 scripts/v34/select34.py --split test --variant "$VARIANT" --name main >/dev/null && python3 scripts/v34/jobs34.py --kind exec --name ex --set test --sel results/phase_3_4/selections_main.json
  echo "$(date +%H:%M) refresh: $n/192 test tasks scored"
  [ "$n" -ge 192 ] && break
  sleep 600
done
