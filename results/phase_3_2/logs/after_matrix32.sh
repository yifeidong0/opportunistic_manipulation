#!/usr/bin/env bash
# Phase 3.2: when the W32 matrix queue has finished -> results rebuild, control jobs (random proposals, constant-relative tool),
# mosaic / affordance selection from the complete records, and render queues. Resumable: job lists skip finished records / parts.
cd "$(dirname "$0")/../../.."
while systemctl --user list-units 'bdex-q32_eval*' 'bdex-p32e_w32*' --no-legend --plain | grep -q "running\|activating"; do sleep 30; done
date '+%H:%M matrix units finished'
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
python3 scripts/v32/page32.py
python3 scripts/v32/jobs32.py --ctrl w32 | tail -1
python3 scripts/v32/jobs32.py --ctrl w32_random --subset aux --attachments physical
python3 scripts/v32/jobs32.py --ctrl w32_frozenrel --subset aux --attachments physical
cat jobs/p32_eval_w32_random_aux.txt jobs/p32_eval_w32_frozenrel_aux.txt > jobs/p32_eval_ctrl.txt
bash scripts/guard/launch.sh q32_ctrl 1G -- python scripts/guard/queue.py jobs/p32_eval_ctrl.txt --parallel 12 --global-prefix p32e --min-free-gb 6
date '+%H:%M control queue launched'
python3 scripts/v32/mosaic32.py --ctrl w32
python3 scripts/v32/affordance32.py --ctrl w32
cat jobs/p32_affordance.txt jobs/p32_mosaics.txt > jobs/p32_videos.txt
bash scripts/guard/launch.sh q32_vid 1G -- python scripts/guard/queue.py jobs/p32_videos.txt --parallel 10 --global-prefix p32v --min-free-gb 6
date '+%H:%M video queue launched'
