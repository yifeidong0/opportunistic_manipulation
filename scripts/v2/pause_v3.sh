#!/usr/bin/env bash
# Stops all evaluation of split v3 before a shutdown. Safe to skip: a plain power-off loses only the cells in progress, and resume_v3.sh finds them by their missing eval.json.
systemctl --user stop bdex-p3_resume bdex-p3_run bdex-p3_simq bdex-p3_b0 2>/dev/null
U=$(systemctl --user list-units 'bdex-p3_*' --no-legend --plain | awk '{print $1}'); [ -n "$U" ] && systemctl --user stop $U
cd "$(dirname "$0")/../../../om_locked_v2" && /home/yif/miniconda3/envs/opman/bin/python scripts/v2/pending_v3.py
