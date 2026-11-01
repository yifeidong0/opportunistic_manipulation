#!/usr/bin/env bash
# Locked evaluation of the frozen method on training and test objects, then the Phase 2.7 baseline, all from FROZEN_V2.json. Resumable through the queue files.
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json PYTHONPATH=src
# The evaluation runs from its own worktree at the frozen commit, so later edits cannot reach cells that have not started yet.
REPO=$PWD; W=$REPO/../om_locked_v2
git add docs/cross_object_2_8b/FROZEN_V2.json docs/cross_object_2_8b/CANDIDATES.json; git commit -qm "v2: method frozen from development data

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
if [ ! -d "$W" ]; then git worktree add --detach "$W" HEAD; rm -rf "$W/results" "$W/assets"; ln -s "$REPO/results" "$W/results"; ln -s "$REPO/assets" "$W/assets"; fi
cd "$W"
P=$(python -c "import json;print(json.load(open('docs/cross_object_2_8b/FROZEN_V2.json'))['policy'])")
python scripts/v2/final.py ours $P --split test; python scripts/v2/final.py ours $P --split train
python scripts/guard/queue.py jobs/p2b_final_ours_test.txt --parallel 8 --global-prefix p2b_fi --min-free-gb 5
python scripts/guard/queue.py jobs/p2b_final_ours_train.txt --parallel 8 --global-prefix p2b_fi --min-free-gb 5
python scripts/v2/final.py b0 legacy --split test --planner '{}' --checkpoint results/oplay25/wm/w40 --library results/oplay28/lib/l40_paths.txt --video-every 0; python scripts/v2/final.py b0 legacy --split train --planner '{}' --checkpoint results/oplay25/wm/w40 --library results/oplay28/lib/l40_paths.txt --video-every 0
python scripts/guard/queue.py jobs/p2b_final_b0_test.txt --parallel 6 --global-prefix p2b_fi --min-free-gb 5
exec python scripts/guard/queue.py jobs/p2b_final_b0_train.txt --parallel 6 --global-prefix p2b_fi --min-free-gb 5
