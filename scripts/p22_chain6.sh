#!/usr/bin/env bash
cd "$(dirname "$0")/.."
scripts/guard/launch.sh p22_queue_g4 1G -- python scripts/guard/queue.py jobs/p22_play_g4.txt --parallel 6 --global-prefix p22_g4_ --min-free-gb 6
sleep 60
while systemctl --user is-active --quiet bdex-p22_queue_g4 || [ "$(ls results/oplay22/play/g4/*/ds/index.json 2>/dev/null | wc -l)" -lt 15 ]; do sleep 30; done
echo "$(date +%H:%M) G4 done -> library-growth cells"
scripts/guard/launch.sh p22_queue_g4e 1G -- python scripts/guard/queue.py jobs/p22_eval_g4.txt --parallel 6 --global-prefix p22_g4e --min-free-gb 5
