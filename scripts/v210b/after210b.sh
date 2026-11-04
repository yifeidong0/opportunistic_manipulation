#!/usr/bin/env bash
# Launchers that wait on files (not on queue state) and then start queues, so no simulation slot idles while waiting.
#   scripts/guard/launch.sh x210b_after_h1 1G -- bash scripts/v210b/after210b.sh h1     (H1 downstream panel when all H1 checkpoints exist)
#   scripts/guard/launch.sh x210b_after_c10b 1G -- bash scripts/v210b/after210b.sh c10b (dev regression check of the 15-tool world model)
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
case "$1" in
  h1)
    for n in E25 A25 D25 F25 B25 C25 E5 A5; do until [ -f results/oplay210b/wm/h1_$n/ensemble.pt ]; do sleep 60; done; done
    grep -vE "_ours210_|_h1_r0_" jobs/p210b_h1m.txt | sed -E "s#bash -c 'until \[ -f [^]]* \]; do sleep 60; done; (.*)'#\1#" > jobs/p210b_h1m_b.txt; rm -f jobs/p210b_h1m_b.txt.done
    scripts/guard/launch.sh q210b_h1mb 1G -- python scripts/guard/queue.py jobs/p210b_h1m_b.txt --parallel 16 --global-prefix p210b --min-free-gb 6 ;;
  c10b)
    until [ -f results/oplay210b/wm/c10b/ensemble.pt ]; do sleep 60; done
    python scripts/v210b/jobs210b.py eval --ctrl c10b_m0 --manifest dev --max-actions 600 --name c10b --snap s8 --chunk 2
    scripts/guard/launch.sh q210b_c10b 1G -- python scripts/guard/queue.py jobs/p210b_c10b.txt --parallel 16 --global-prefix p210b --min-free-gb 6 ;;
esac
