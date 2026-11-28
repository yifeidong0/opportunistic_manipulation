#!/usr/bin/env bash
# Phase 5.6 placement panel (copy of scripts/v55b/panelq55b.sh on scripts/v56/mpc56x.py; same starts and protocol): held-out refinement-family starts (results/phase_5_5b/data/panel_starts/refine, ids 5000200-5000247;
# block on any face, goal = same face, yaw +-5-45 deg, COM 2-12 cm), 24-decision protocol, full pool + multi-scale refinement candidates.
# Worker k of K takes every K-th start.  bash scripts/v55b/panelq55b.sh <tag> <k> <K> -- <runner args (--arm ... --model ...)>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
tag=$1; k=$2; K=$3; shift 3; [ "${1:-}" == "--" ] && shift
i=0
for f in $(ls results/phase_5_5b/data/panel_starts/refine/start_repose_*.pt | sort); do
  if [ $((i % K)) -eq $k ]; then
    id=$(basename $f .pt | sed 's/.*_//'); [ -f results/phase_5_6/eval/panel/repose/$tag/root_$id.json ] || python scripts/v56/mpc56x.py --task repose --start "$f" --pool full --refine-multi --max-decisions 24 --tag $tag --log --out results/phase_5_6/eval/panel "$@" || echo "$(date +%H:%M:%S) FAILED $f"
  fi
  i=$((i+1))
done
echo "$(date +%H:%M:%S) PANELQ56_DONE $tag $k/$K"
