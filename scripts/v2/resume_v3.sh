#!/usr/bin/env bash
# Starts or restarts evaluation of split v3 from what is on disk, in the frozen worktree. Run it from anywhere, after any stop, crash or reboot.
cd "$(dirname "$0")/../../../om_locked_v2" || exit 1; export PYTHONPATH=src
systemctl --user stop bdex-p3_resume 2>/dev/null
/home/yif/miniconda3/envs/opman/bin/python scripts/v2/pending_v3.py --write
exec scripts/guard/launch.sh p3_resume 2G -- python scripts/guard/queue.py jobs/p3_resume.txt --parallel ${1:-17} --global-prefix p3_fi --min-free-gb 5
