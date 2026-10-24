#!/bin/bash
# Trace every finished planning run that has no traces yet, aggregate, rebuild the page (cluster: source env_cluster.sh first).
cd "$(dirname "$0")/../.."
for d in results/contact_redistribution/plans/*/ results/contact_redistribution/plans_gpu_workstation/*/; do
  [ -f "$d/plans.json" ] || continue
  n_m=$(python3 -c "import json;print(len(json.load(open('$d/plans.json'))['methods']))")
  n_t=$(ls "$d"/traces/*_trace.json 2>/dev/null | wc -l)
  if [ "$n_t" -lt "$n_m" ]; then nice -n 10 python scripts/contact_redistribution/trace_plan.py "$d" 2>&1 | grep -v -i warn; fi
done
nice -n 10 python scripts/contact_redistribution/evaluate_baselines.py 2>&1 | grep -v -i warn | tail -20
nice -n 10 python scripts/contact_redistribution/build_page.py 2>&1 | tail -1
