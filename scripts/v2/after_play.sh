#!/usr/bin/env bash
# After the first play pass: world-model ladder on the GPU (two at a time) and labelled proposals on the CPU, both resumable through their queue files.
until ! systemctl --user is-active -q bdex-p2b_q1; do sleep 30; done
scripts/guard/launch.sh p2b_ladder 1G -- python scripts/guard/queue.py jobs/p2b_wm_a.txt --parallel 2 --global-prefix p2b_rung --min-free-gb 6
exec python scripts/guard/queue.py jobs/p2b_practice_r1.txt --parallel 5 --global-prefix p2b_pr --min-free-gb 6
