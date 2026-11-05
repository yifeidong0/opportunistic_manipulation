#!/usr/bin/env bash
# Concatenate rendered slots, compress page videos (H.264 faststart + poster), run the video QA gate, copy to interesting_results/210b.
#   bash scripts/v210b/assets210b.sh
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
V=results/oplay210b/videos; A=artifacts/cross-effector-wm-2-10b/assets; mkdir -p $A interesting_results/210b
for spec in $V/*.json; do n=$(basename $spec .json); want=$(python -c "import json;print(len(json.load(open('$spec'))['slots']))"); have=$(ls $V/$n.parts/slot_*.mp4 2>/dev/null | grep -v tmp | wc -l)
  if [ "$have" = "$want" ]; then [ -f $V/$n.mp4 ] || PYTHONPATH=results/oplay210b/snap/s16/src python scripts/v210b/video210b.py concat --spec $spec --out $V/$n.mp4; else echo "QA FAIL $n: $have of $want slots rendered"; continue; fi
  ffmpeg -y -loglevel error -i $V/$n.mp4 -vf "scale='min(1920,iw)':-2" -c:v libx264 -preset veryfast -crf 28 -pix_fmt yuv420p -movflags +faststart -an $A/$n.tmp.mp4 && mv $A/$n.tmp.mp4 $A/$n.mp4
  ffmpeg -y -loglevel error -ss 3 -i $A/$n.mp4 -frames:v 1 $A/$n.jpg; cp $V/$n.mp4 interesting_results/210b/$n.mp4
  fps=$(ffprobe -v error -select_streams v -show_entries stream=r_frame_rate -of csv=p=0 $V/$n.mp4); dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $V/$n.mp4)
  echo "QA $n: slots $have/$want, fps $fps (30/1 = 0.6x with 5 frames per tick), duration ${dur}s, $(du -h $A/$n.mp4 | cut -f1)"
done
