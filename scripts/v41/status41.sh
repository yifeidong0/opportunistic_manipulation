#!/usr/bin/env bash
# Compact night-run status for Phase 4.1 / 4.2 (units, chain, gate, collection, disk, memory, GPU).
cd "$(dirname "$0")/../.."
echo "== $(date '+%F %T') units: $(systemctl --user list-units 'bdex-*' --no-legend --state=active | wc -l) active ($(systemctl --user list-units 'bdex-p41m*' --no-legend --state=active | wc -l) play, chain $(systemctl --user is-active bdex-g41_chain), gate $(systemctl --user is-active bdex-q41_gate), play-q $(systemctl --user is-active bdex-q41_play), chain42 $(systemctl --user is-active bdex-g42_chain 2>/dev/null))"
echo "== chain: $(grep '\[chain41\]' results/logs/g41_chain.log | tail -1)"; grep -v '^\s*$' results/logs/g41_chain.log | grep -v '"val"' | tail -1 | cut -c1-140
echo "== models done: $(ls results/phase_4_1/models/*/metrics.json 2>/dev/null | xargs -n1 dirname 2>/dev/null | xargs -n1 basename 2>/dev/null | tr '\n' ' ')"
echo "== gate: $(grep '\[gate41\]' results/logs/q41_gate.log | tail -2 | tr '\n' ' | ')"; [ -f results/phase_4_1/analysis/promote41.txt ] && echo "== promoted: $(grep -v '^#' results/phase_4_1/analysis/promote41.txt | tr '\n' ' ')"
echo "== play: $(grep -c '' jobs/q41_play.txt.done 2>/dev/null) / $(grep -vc '^#' jobs/q41_play.txt) jobs done, $(du -sh results/phase_4_1/play/M 2>/dev/null | cut -f1)"
echo "== disk free $(df -h / | tail -1 | awk '{print $4}'), mem avail $(free -g | awk 'NR==2{print $7}') GB, gpu $(nvidia-smi --query-gpu=memory.used,utilization.gpu,temperature.gpu --format=csv,noheader)"
grep -l "Traceback" results/logs/p41*.log results/logs/g41*.log results/logs/q41*.log 2>/dev/null | head -5 | sed 's/^/== TRACEBACK in /'
