#!/usr/bin/env bash
# Start the H1 downstream panel (equal-budget models) once their checkpoints exist; and the remaining zero-budget control (h1_r0) jobs.
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
for n in E40 A40 D40 F40 B40 C40 G40 H40; do until [ -f results/oplay210b/wm/h1b_$n/ensemble.pt ]; do sleep 60; done; done
python scripts/v210b/jobs210b.py eval --ctrl h1_r0 --manifest bpanel --max-actions 600 --name h1r0 --snap s9 --chunk 3 && cat jobs/p210b_h1r0.txt >> jobs/p210b_h1n.txt
rm -f jobs/p210b_h1n.txt.done; scripts/guard/launch.sh q210b_h1n 1G -- python scripts/guard/queue.py jobs/p210b_h1n.txt --parallel 16 --global-prefix p210b --min-free-gb 6
