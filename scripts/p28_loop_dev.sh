#!/usr/bin/env bash
# After retraining: run the dev suite with the new model. scripts/p28_loop_dev.sh <model unit> <model dir> <job file>
until [ -f $2/pom.pt ] || ! systemctl --user is-active -q bdex-$1; do sleep 30; done
[ -f $2/pom.pt ] || { echo "model missing"; exit 1; }
exec python scripts/guard/queue.py $3 --parallel 4 --global-prefix p28_fi --min-free-gb 7
