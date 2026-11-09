#!/usr/bin/env bash
# Phase 3.4 progress: records per set, scores per rep, active units, memory.
cd "$(dirname "$0")/../.."
echo "$(date +%H:%M) records: $(for d in results/phase_3_4/eval/*/; do echo -n "$(basename $d)=$(ls $d/physical 2>/dev/null | wc -l) "; done)"
echo "scores: $(for d in results/phase_3_4/scores/r*/; do echo -n "$(basename $d)=$(ls $d | wc -l) "; done)"
echo "units: $(systemctl --user list-units 'bdex-p34*' --no-legend --state=active | wc -l) p34 active; queues: $(systemctl --user list-units 'bdex-q34*' --no-legend --state=active | awk '{print $1}' | tr '\n' ' ')"
free -g | awk 'NR==2{print "mem used " $3 " GB, available " $7 " GB"}'; df -h . | awk 'NR==2{print "disk free " $4}'
