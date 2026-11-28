#!/usr/bin/env bash
# Launch the DEV311 arm queues as soon as the L1 models they need are fine-tuned (train_state.json 'finished'):
#   armsA (ours311, flat311) needs l1_G2_s0; armsB (h311_P, h311_U) needs l1_P_s0 and l1_U_s0.
set -uo pipefail; cd "$(dirname "$0")/../.."
fin() { grep -q finished results/phase_3_11/models/l1_$1_s0/train_state.json 2>/dev/null; }
a=0; b=0; systemctl --user is-active --quiet bdex-q311_dev_armsA && a=1
while [ $a -eq 0 ] || [ $b -eq 0 ]; do
  if [ $a -eq 0 ] && fin G2; then scripts/guard/launch.sh q311_dev_armsA 1G -- python scripts/guard/queue.py jobs/q311_dev_armsA.txt --parallel 8 --global-prefix p --min-free-gb 10; a=1; echo "$(date +%H:%M) armsA launched"; fi
  if [ $b -eq 0 ] && fin P && fin U; then scripts/guard/launch.sh q311_dev_armsB 1G -- python scripts/guard/queue.py jobs/q311_dev_armsB.txt --parallel 8 --global-prefix p --min-free-gb 10; b=1; echo "$(date +%H:%M) armsB launched"; fi
  sleep 30
done
