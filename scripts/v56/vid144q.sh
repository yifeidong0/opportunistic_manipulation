#!/usr/bin/env bash
# All 144 fresh-suite trials of Ours 5.6 as a 3x3 synchronized mosaic (spec results/phase_5_6/videos/spec_fresh144.json: trials ordered by length,
# 9 per round, synchronized freeze + white separators, 1.0x master), then a 2x copy with an on-screen speed label (user request 04:25: "slightly
# accelerated"; the 1.0x master is kept). Worker k of K renders rounds si % K == k; `final` assembles.   bash scripts/v56/vid144q.sh <k> <K> | final
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
V=results/phase_5_6/videos; S=$V/spec_fresh144.json
if [ "$1" != final ]; then
  for si in $(seq 0 15); do [ $((si % $2)) -eq $1 ] || continue; [ -f $V/fresh144_1x.parts/slot_$(printf %03d $si).mp4 ] || python scripts/v56/vid56.py grid --spec $S --out $V/fresh144_1x.mp4 --only $si; done
  echo "$(date +%H:%M:%S) VID144_WORKER_DONE $1"; exit 0
fi
until [ $(ls $V/fresh144_1x.parts/slot_*.mp4 2>/dev/null | grep -vc tmp) -ge 16 ]; do sleep 30; done
[ -f $V/fresh144_1x.mp4 ] || python scripts/v56/vid56.py grid --spec $S --out $V/fresh144_1x.mp4
FONT=$(python3 -c "import sys; sys.path.insert(0,'scripts/v5'); import vid5; print(vid5.v.FONT)" 2>/dev/null || echo /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf)
[ -f $V/fresh144_2x.mp4 ] || ffmpeg -loglevel error -y -i $V/fresh144_1x.mp4 -filter:v "setpts=0.5*PTS,drawtext=fontfile=$FONT:text='2x playback speed':x=w-tw-20:y=h-th-16:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=8" -r 30 -c:v libx264 -crf 20 -preset medium -an $V/fresh144_2x.tmp.mp4 && mv $V/fresh144_2x.tmp.mp4 $V/fresh144_2x.mp4
echo "$(date +%H:%M:%S) VID144_DONE"
