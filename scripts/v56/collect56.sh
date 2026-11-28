#!/usr/bin/env bash
# Phase 5.6 targeted data (PLAN_56 §10, D5 and its matched control). Every candidate at every visited state is simulated and recorded
# (--rank-all --record; same record format as the Phase 5.5 training data, read by scripts/v55/rank55.Groups). Roots: free training roots
# (1000-1999, not used by any earlier source for that task), on-policy = first NR free roots >= 1700 per task, teacher control = the next NR.
#   bash scripts/v56/collect56.sh <onpol|teach> <tag> <worker k> <workers K> -- <mpc56x controller args>
# Output results/phase_5_6/data/<onpol|teach>/<task>/<tag>; resumable (finished roots skipped). Stops at results/phase_5_6/data/<kind>/STOP.
set -u; cd "$(dirname "$0")/../.."
kind=$1; tag=$2; k=$3; K=$4; shift 4; [ "${1:-}" == "--" ] && shift; NR=${NR:-40}
for t in reorient reposition repose; do
  roots=$(python3 - "$t" "$kind" "$NR" <<'PY'
import glob, sys
from pathlib import Path
t, kind, NR = sys.argv[1], sys.argv[2], int(sys.argv[3]); used = set()
for src in ["results/phase_5_5/data/t0", "results/phase_5_5/data/t1", "results/phase_5_5/data/bagg", "results/phase_5_5/data/dagger1/labels", "results/phase_5_5b/data/flip"]:
    for f in glob.glob(f"{src}/{t}/*/root_*.json"):
        s = Path(f).stem.split("_")[-1]
        if s.isdigit(): used.add(int(s))
free = [r for r in range(1700, 2000) if r not in used]; sel = free[:NR] if kind == "onpol" else free[NR:2 * NR]
print(",".join(map(str, sel)))
PY
)
  mine=$(echo $roots | tr ',' '\n' | awk -v k=$k -v K=$K 'NR % K == k' | paste -sd, -)
  for r in ${mine//,/ }; do
    [ -f results/phase_5_6/data/$kind/STOP ] && { echo "STOP"; exit 0; }
    bash scripts/v56/q56.sh $t $r -- "$@" --rank-all --record --tag $tag --out results/phase_5_6/data/$kind
  done
done
echo "$(date +%H:%M:%S) COLLECT56_DONE $kind $tag $k/$K"
