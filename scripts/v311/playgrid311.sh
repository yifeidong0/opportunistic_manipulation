#!/usr/bin/env bash
# Phase 3.11 play graph-growth comparison: the four collectors (U, P, G1, G2) on the SAME context, each replayed from its recorded shards
# (playvid311.py, 1.0x, nothing re-simulated) up to the same played-tick budget, then tiled 2 x 2 (shorter panels hold their last frame).
# Context rule (fixed before rendering): the context with the most support-cell changes summed over the four collectors (C26).
#   bash scripts/v311/playgrid311.sh <ctx-name> <max-ticks>
set -euo pipefail
CTX=${1:-C26-015_peach-071_nine_h-wall}; MT=${2:-1500}; OUT=results/phase_3_11/videos/play; mkdir -p $OUT
for A in U P G1 G2; do
  f=$OUT/play_${A}_${CTX%%-*}_${MT}.mp4
  [ -s $f ] || OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json python scripts/v311/playvid311.py --ctx results/phase_3_11/play/s0/$A/$CTX --out $f.part.mp4 --max-ticks $MT && mv -f $f.part.mp4 $f
done
U=$OUT/play_U_${CTX%%-*}_${MT}.mp4; P=$OUT/play_P_${CTX%%-*}_${MT}.mp4; G1=$OUT/play_G1_${CTX%%-*}_${MT}.mp4; G2=$OUT/play_G2_${CTX%%-*}_${MT}.mp4
D=$(for f in $U $P $G1 $G2; do ffprobe -v error -show_entries format=duration -of csv=p=0 $f; done | sort -g | tail -1)
G=$OUT/play_grid_${CTX%%-*}_${MT}.mp4
[ -s $G ] || { ffmpeg -loglevel error -y -i $U -i $P -i $G1 -i $G2 -filter_complex \
  "[0:v]tpad=stop_mode=clone:stop_duration=$D[a];[1:v]tpad=stop_mode=clone:stop_duration=$D[b];[2:v]tpad=stop_mode=clone:stop_duration=$D[c];[3:v]tpad=stop_mode=clone:stop_duration=$D[d];[a][b][c][d]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0,trim=duration=$D[v]" \
  -map "[v]" -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p $G.part.mp4 && mv -f $G.part.mp4 $G; }
echo "playgrid done $(date +%H:%M) $G"
