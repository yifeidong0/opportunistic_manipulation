#!/usr/bin/env bash
# Copy (never move) the Phase 5.4 videos, figures and layout renders to interesting_results/54/ and write its README (user standard 2026-11-04).
#   bash scripts/v54/copy_interesting54.sh [artifact url]
set -u; cd "$(dirname "$0")/../.."; D=interesting_results/54; mkdir -p $D/videos $D/figures $D/registry
for f in results/phase_5_4/videos/*.mp4 results/phase_5_4/videos/*.json; do [ -f "$f" ] && cp -u "$f" $D/videos/; done
for f in results/phase_5_4/figures/*.png results/phase_5_4/figures/captions.json; do [ -f "$f" ] && cp -u "$f" $D/figures/; done
for f in results/phase_5_4/registry/layout54_*.png results/phase_5_4/registry/layout54.json results/phase_5_4/registry/physics54.json; do [ -f "$f" ] && cp -u "$f" $D/registry/; done
{
echo "# Phase 5.4 — curated evidence (copies; originals under results/phase_5_4)"
echo
echo "Artifact: ${1:-not published yet}. Updated $(date '+%Y-%m-%d %H:%M %Z')."
echo
echo "| file | content | source |"
echo "|---|---|---|"
for f in $D/videos/*.mp4; do b=$(basename $f); echo "| videos/$b | $(case $b in play_*) echo 'play documentary (every transition in order, 16x, timeline in the .json)';; wm_*) echo 'world-model predictions vs simulator (1.0x window + labelled cut to the settled end)';; mpc_*) echo 'same-trial MPC mosaic (1.0x, synchronized)';; *) echo 'video';; esac) | results/phase_5_4/videos/$b |"; done
for f in $D/figures/*.png; do b=$(basename $f); echo "| figures/$b | figure (caption in figures/captions.json) | results/phase_5_4/figures/$b |"; done
for f in $D/registry/*; do b=$(basename $f); echo "| registry/$b | rail layout / physics registry | results/phase_5_4/registry/$b |"; done
} > $D/README.md
du -sh $D; echo "copied to $D"
