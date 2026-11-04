#!/usr/bin/env bash
# After both official runs are complete on disk: official fixture-removed twin for the frozen controller, then H1 collection seed 2 (A, E, D)
# and its fine-tunes + WM error (GPU). Rebuilt from files; safe to re-run.
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
n() { ls results/oplay210b/eval/$1/official_t600 2>/dev/null | wc -l; }
until [ $(n c10b_m0) -ge 1080 ] && [ $(n ours210) -ge 1080 ]; do sleep 120; done
python scripts/v210b/jobs210b.py eval --ctrl c10b_m0 --manifest officialnofix --max-actions 600 --name offnf --snap frozen --chunk 3
scripts/guard/launch.sh q210b_offnf 1G -- python scripts/guard/queue.py jobs/p210b_offnf.txt --parallel 17 --global-prefix p210b --min-free-gb 6
python scripts/v210b/jobs_play210b.py --seed 2 --snap s10 --arms AED --budget 4000
scripts/guard/launch.sh q210b_play2 1G -- python scripts/guard/queue.py jobs/p210b_play_s2.txt --parallel 17 --global-prefix p210b --min-free-gb 6
