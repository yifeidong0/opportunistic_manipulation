#!/usr/bin/env bash
# Phase 5.5b: regenerate the bifurcation records (new B rule) and render the missing grid(s); waits for the prediction-ghost render.
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
python scripts/v55b/bifvid55b.py --out results/phase_5_5b/videos/bif || echo "FAILED bifvid"
while systemctl --user is-active --quiet bdex-p55b_predrender; do sleep 10; done
bash scripts/v55b/bifrender55b.sh
