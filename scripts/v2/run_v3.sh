#!/usr/bin/env bash
# Waits for the retrained models, then runs every evaluation of split v3 from the frozen worktree.
cd "$(dirname "$0")/../.."; export PYTHONPATH=src
until [ -f results/oplay28c/wm/a/train_state.json ] && grep -q '"finished": true' results/oplay28c/wm/a/train_state.json && [ -f results/oplay28c/pom/p/pom.pt ]; do sleep 20; done
mkdir -p results/oplay28c/wm; python3 scripts/v2/jobs_v3.py
exec python scripts/guard/queue.py jobs/p3_all.txt --parallel 17 --global-prefix p3_fi --min-free-gb 5
