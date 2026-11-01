#!/usr/bin/env bash
until [ -f results/oplay28b/pom/p1/pom.pt ] || ! systemctl --user is-active -q bdex-p2b_pom1; do sleep 20; done
[ -f results/oplay28b/pom/p1/pom.pt ] || exit 1
exec python scripts/guard/queue.py jobs/p2b_dev_h.txt --parallel 4 --global-prefix p2b_dv --min-free-gb 6
