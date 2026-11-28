#!/usr/bin/env bash
# Phase 5.4 sealed confirmation (PLAN_54 §7): roots 200-295 per task, opened only after the configuration is frozen on development evidence.
#   CTRL="tag|arm|model|pool|extra ..." (model '-' = none; extra = further mpc54 flags with ',' for spaces); one unit per (task, worker share).
#   Each controller x task is split into SPLITS root ranges so that <= 6 simulator workers run in total; resumable per root.
#   CTRL='Base54|wm|ens52:results/phase_5_4/wm/models/Base54|fixed|' TASKS="reorient reposition repose" SPLITS=2 bash scripts/v54/conf54.sh
set -u; cd "$(dirname "$0")/../.."
J=""; OUT=results/phase_5_4/mpc/confirm96; SPLITS=${SPLITS:-1}; TASKS=${TASKS:-"reorient reposition repose"}
for c in $CTRL; do
  IFS='|' read -r tag arm model pool extra <<< "$c"
  for t in $TASKS; do
    n=$((96 / SPLITS)); for s in $(seq 0 $((SPLITS - 1))); do lo=$((200 + s * n)); hi=$((lo + n - 1)); [ $s -eq $((SPLITS - 1)) ] && hi=295
      J="$J $t|$arm|$tag|$model|$pool|$lo-$hi|$OUT|--log,${extra}"; done
  done
done
echo "$J"
