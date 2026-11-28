#!/usr/bin/env bash
# Copy (never move) the Phase 5.2 artifact videos and figures to interesting_results/52/ and write its README (user standard 2026-11-04).
set -u; cd "$(dirname "$0")/../.."; D=interesting_results/52; mkdir -p $D/videos $D/figures
for f in results/phase_5_2/videos/*.mp4 results/phase_5_2/videos/*.json; do [ -f "$f" ] && cp -u "$f" $D/videos/; done
for f in results/phase_5_2/analysis/confirm/figs/*.png results/phase_5_2/wm/curves_*.png results/phase_5_2/registry/layout52_*.png; do [ -f "$f" ] && cp -u "$f" $D/figures/; done
URL=${1:-"(artifact URL pending)"}
{
echo "# Phase 5.2 artifact copies — staged rare-transition play, world models and MPC"
echo; echo "Page: $URL (built $(date '+%Y-%m-%d %H:%M') from results/phase_5_2 by scripts/v52/site52.py). Every file here is a copy; the sources stay under results/phase_5_2."
echo; echo "| file | page section | source | content |"; echo "|---|---|---|---|"
for f in $D/videos/*.mp4; do b=$(basename $f); case $b in
  play_*) sec="3. Complete play videos"; c="every accepted transition of one confirmation run (16x)";;
  compare_*) sec="4. Matched comparison"; c="four collectors synchronized by executed ticks (16x)";;
  routes_*) sec="4. Route reel"; c="table / fixture / edge chains at 1.0x";;
  coverage_*) sec="4. Coverage animation"; c="orientation-centric embedding filling per collector";;
  wm_*) sec="6. World models"; c="simulator vs every ensemble on sealed chunks (1.0x)";;
  mpc_*) sec="7. MPC"; c="same-trial grids / per-controller concatenations (1.0x)";;
  *) sec="-"; c="";; esac
  echo "| videos/$b | $sec | results/phase_5_2/videos/$b | $c ($(du -h $f | cut -f1)) |"; done
for f in $D/figures/*.png; do b=$(basename $f); echo "| figures/$b | figures | $(ls results/phase_5_2/analysis/confirm/figs/$b results/phase_5_2/wm/$b results/phase_5_2/registry/$b 2>/dev/null | head -1) | |"; done
} > $D/README.md; echo "copied to $D"; du -sh $D
