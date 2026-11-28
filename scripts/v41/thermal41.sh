#!/usr/bin/env bash
# Thermal supervisor for the Phase 4.1 / 4.2 GPU chains (RUN_LOG 08:05 / 08:14): the laptop GPU enters a hardware slowdown (210 MHz,
# ≈ 0.5 step/s) at ≈ 90 °C and recovers (≈ 1,300 MHz, ≈ 3 steps/s) after cooling to the low 80s. Every 15 s: at ≥ $HOT °C create the pause
# file results/phase_4_1/models/.pause (train41 sleeps in place with its data in RAM, GPU idle); at ≤ $COOL °C remove it. If the chain unit
# is not active it is (re)launched (resumes from its checkpoint). Supervises g41_chain until results/phase_4_1/models/.chain_done exists,
# then g42_chain until results/phase_4_2/models/.chain_done. Log: results/logs/thermal41.log.
cd "$(dirname "$0")/../.."; HOT=${HOT:-89}; COOL=${COOL:-82}; L=results/logs/thermal41.log; P=results/phase_4_1/models/.pause
temp() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | tr -d ' '; }
while true; do
  if [ -f results/phase_4_2/models/.paused ]; then unit=""                                          # Phase 4.2 sweep paused by the user (RUN_LOG_42 09:50): pause-file toggling only, no chain launches
  elif [ ! -f results/phase_4_1/models/.chain_done ]; then unit=g41_chain; cmd="bash scripts/v41/chain41d.sh"
  elif [ ! -f results/phase_4_2/models/.chain_done ]; then unit=g42_chain; cmd="bash scripts/v42/chain42.sh"
  else rm -f "$P"; echo "$(date '+%F %T') both chains done, supervisor exits" >> $L; exit 0; fi
  t=$(temp)
  if [ -n "$unit" ] && [ "$(systemctl --user is-active bdex-$unit)" != "active" ]; then scripts/guard/launch.sh $unit 14G --env opman_gpu -- $cmd; echo "$(date '+%F %T') LAUNCH $unit at $t C" >> $L; fi
  if [ ! -f "$P" ] && [ "$t" -ge "$HOT" ]; then touch "$P"; echo "$(date '+%F %T') PAUSE at $t C" >> $L
  elif [ -f "$P" ] && [ "$t" -le "$COOL" ]; then rm -f "$P"; echo "$(date '+%F %T') RESUME at $t C" >> $L; fi
  sleep 15
done
