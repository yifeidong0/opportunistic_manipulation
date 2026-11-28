#!/usr/bin/env bash
# Phase 3.11: wait until every context of collection seed S is COMPLETE on disk (index.json), then (1) resume the paused CPU queues
# (G1 confirmation q311_covB, anchor dev q311_dev_anchor) with the global cap of 11, and (2) run the GPU training chain (trainchain311.sh S).
# Run as a guarded unit in the GPU env:  scripts/guard/launch.sh g311_after_s0 10G --env opman_gpu -- bash scripts/v311/after_play311.sh 0
set -uo pipefail
S="${1:-0}"; cd "$(dirname "$0")/../.."
N=$(python3 -c "import json; print(len(json.load(open('docs/cross_effector_wm_3_11/PLAY311_CONTEXTS_s$S.json'))['contexts']))")
while true; do
  done_n=$(python3 - "$S" <<'PY'
import json, sys
from pathlib import Path
S = sys.argv[1]; C = json.load(open(f"docs/cross_effector_wm_3_11/PLAY311_CONTEXTS_s{S}.json"))["contexts"]; n = 0
for c in C:
    for arm in ("U", "P", "G1", "G2"):
        f = Path(f"results/phase_3_11/play/s{S}/{arm}/{c['name']}/index.json")
        if f.exists() and json.loads(f.read_text()).get("status") == "COMPLETE":
            n += 1
print(n)
PY
)
  echo "$(date +%H:%M:%S) complete $done_n / $((4 * N))"
  [ "$done_n" -ge $((4 * N)) ] && break
  sleep 60
done
for Q in q311_covB q311_dev_anchor; do
  systemctl --user is-active --quiet bdex-$Q || scripts/guard/launch.sh $Q 1G -- python scripts/guard/queue.py jobs/$Q.txt --parallel 11 --global-prefix p --min-free-gb 10
done
echo "$(date +%H:%M:%S) queues resumed; training chain s$S"
bash scripts/v311/trainchain311.sh "$S"
