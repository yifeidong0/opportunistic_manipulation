#!/usr/bin/env bash
# E3.1 on two machines (DECISIONS_62 E34, user 12-01 12:45): every 10 min the laptop syncs the coverage visit counts both ways (per-root
# files r<root>.json, laptop roots 70000+, workstation 90000+, disjoint) and the two state.json files (peer per-cell counts for collect62
# P62_PEER_STATE). rsync writes a temporary file and renames it, so a reader never sees a partial file. Timer bdex-p62_covsync (transient:
# re-create after a reboot): systemd-run --user --unit=bdex-p62_covsync --on-calendar='*:0/10' --working-directory="$PWD" nice -n 19 bash scripts/v62/covsync62.sh
set -u; cd "$(dirname "$0")/../.."
R=yif-aloe:/home/kei/Documents/git/opportunistic_manipulation/results/phase_6_2; L=results/logs/p62_covsync.log; mkdir -p results/phase_6_2/cov_peer/ws
ssh yif-aloe 'mkdir -p ~/Documents/git/opportunistic_manipulation/results/phase_6_2/cov_peer/laptop ~/Documents/git/opportunistic_manipulation/results/phase_6_2/cov/counts' || { echo "$(date '+%F %T') ssh FAILED" >> $L; exit 1; }
rsync -a results/phase_6_2/cov/counts/ $R/cov/counts/ && rsync -a $R/cov/counts/ results/phase_6_2/cov/counts/ && \
rsync -a results/phase_6_2/cov/state.json $R/cov_peer/laptop/state.json && ok=1 || ok=0
rsync -a $R/cov/state.json results/phase_6_2/cov_peer/ws/state.json 2>/dev/null && ws=1 || ws=0
echo "$(date '+%F %T') counts+laptop state $([ $ok = 1 ] && echo ok || echo FAILED), workstation state $([ $ws = 1 ] && echo ok || echo 'not yet')" >> $L
