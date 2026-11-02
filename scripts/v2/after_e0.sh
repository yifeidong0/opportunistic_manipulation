#!/usr/bin/env bash
until [ -f results/oplay28b/wm/eval/e0_exposed.json ] || ! systemctl --user is-active -q bdex-p2b_e0; do sleep 20; done
exec python scripts/guard/queue.py jobs/p2b_dev_h5all.txt --parallel 8 --global-prefix p2b_dv --min-free-gb 6
