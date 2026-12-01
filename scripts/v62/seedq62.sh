#!/usr/bin/env bash
# Phase 6.2 workstation queue: closed-loop seeds 1-2 of the H2a pair (matched OMO-WM vs per-step DiT) on TEST62 at H = 1 (same controller as E16h1 /
# E17h1; seed = training seed of the model). Order: O62m_s1, P62_l1dit_s1, O62m_s2, P62_l1dit_s2. Units from the first argument (default 5).
# Resumable (finished trials are skipped). bash scripts/guard/launch.sh p62_seedq 2G --env opman -- bash scripts/v62/seedq62.sh 5
set -u; cd "$(dirname "$0")/../.."; U=${1:-5}
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
for m in O62m_s1:E16h1 P62_l1dit_s1:E17h1 O62m_s2:E16h1 P62_l1dit_s2:E17h1; do
  t=${m%%:*}; tag=${m##*:}_$t; echo "$(date '+%m-%d %H:%M:%S') start $tag"
  "${E[@]}" python scripts/v61/wscheck61.py --method wm --tag "$tag" --model "results/phase_6_2/models/$t" --trials docs/cross_effector_wm_6_2/TEST62.json --decisions 48 --contact3 --collect 0 --restore 0 --units "$U"
done
echo SEEDQ62_DONE
