#!/usr/bin/env bash
# Copy the laptop's v3 counterfactual records (rec only, 1.8 GB; list results/phase_6_1/ws_side/laptop_v3_rec_files.txt, built 12-01 10:28)
# to the workstation for the common training set (DECISIONS_62 E27; outcome models use v3 + v2 of both machines). Resumable; --ignore-existing
# never overwrites (laptop roots 10000-10669 do not exist on the workstation). Per-tick branch stores are NOT copied (disk).
#   bash scripts/guard/launch.sh p62_push_lpv3 1G --env opman -- nice -n 19 ionice -c 3 bash scripts/v62/push_lpv3_62.sh
set -u; cd "$(dirname "$0")/../.."
echo "$(date '+%F %T') push_lpv3: start"
rsync -a --ignore-existing --files-from=results/phase_6_1/ws_side/laptop_v3_rec_files.txt --info=stats1 results/phase_6_1/data/ yif-aloe:Documents/git/opportunistic_manipulation/results/phase_6_1/data/ || { echo "FAILED"; exit 1; }
echo "$(date '+%F %T') push_lpv3: PUSH_DONE"
