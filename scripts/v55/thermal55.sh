#!/usr/bin/env bash
# Phase 5.5 thermal supervisor (PLAN_55 §12): every 15 s read the GPU temperature; at >= HOT create results/phase_5_5/.pause (Phase 5.5
# trainers sleep in place, GPU idle), at <= COOL remove it. It never launches or restarts any job (unlike scripts/v41/thermal41.sh).
cd "$(dirname "$0")/../.."; HOT=${HOT:-88}; COOL=${COOL:-81}; P=results/phase_5_5/.pause; L=results/phase_5_5/logs/thermal55.log
while true; do
  t=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | tr -d ' '); thr=$(nvidia-smi --query-gpu=clocks_throttle_reasons.active --format=csv,noheader 2>/dev/null | tr -d ' ')
  if [ ! -f "$P" ] && [ "$t" -ge "$HOT" ]; then touch "$P"; echo "$(date '+%F %T') PAUSE at $t C throttle $thr" >> $L
  elif [ -f "$P" ] && [ "$t" -le "$COOL" ]; then rm -f "$P"; echo "$(date '+%F %T') RESUME at $t C" >> $L; fi
  sleep 15
done
