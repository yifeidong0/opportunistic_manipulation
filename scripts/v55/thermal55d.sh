#!/usr/bin/env bash
# Phase 5.5 thermal supervisor v2 (replaces thermal55c.sh at 01:01 (trainer resume 86 C); thresholds raised because the GPU idles at 86 C under simulator load): two levels, never launches jobs.
#   GPU trainers: results/phase_5_5/.pause_gpu at GPU >= 89 C, removed at <= 85 C (traindp55 / train55 sleep in place)
#   everything (simulator queues too): results/phase_5_5/.pause at GPU >= 91 C, removed at <= 86 C
cd "$(dirname "$0")/../.."; L=results/phase_5_5/logs/thermal55.log; PG=results/phase_5_5/.pause_gpu; PA=results/phase_5_5/.pause
while true; do
  t=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | tr -d ' ')
  if [ ! -f "$PG" ] && [ "$t" -ge 89 ]; then touch "$PG"; echo "$(date '+%F %T') GPU-PAUSE at $t C" >> $L; elif [ -f "$PG" ] && [ "$t" -le 86 ]; then rm -f "$PG"; echo "$(date '+%F %T') GPU-RESUME at $t C" >> $L; fi
  if [ ! -f "$PA" ] && [ "$t" -ge 91 ]; then touch "$PA"; echo "$(date '+%F %T') ALL-PAUSE at $t C" >> $L; elif [ -f "$PA" ] && [ "$t" -le 87 ]; then rm -f "$PA"; echo "$(date '+%F %T') ALL-RESUME at $t C" >> $L; fi
  sleep 10
done
