#!/usr/bin/env bash
# User review 2026-11-04 (DECISIONS 42-43): re-render every page video of Phase 2.10 with the goal position as a ring in the simulated scene and the
# orientation sidebar on the same-trial reels (same counted records, same selection files), assemble the mosaics, compress the page assets; then start
# the approved benchmark v2 re-run (ours_hold + base29 on official_v2, 500 control ticks, frozen controller code). Safe to re-run after a crash:
# finished videos are skipped (atomic writes), and the evaluation job list is rebuilt from the trial files on disk.
#   scripts/guard/launch.sh x210_redo 4G -- bash scripts/v210/redo_videos.sh   (4G: the 9-panel ffmpeg mosaic was OOM-killed under 1G)
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json; S=results/oplay210/snap/v2/src; E="env PYTHONPATH=$S OPLAY_SPLIT=$OPLAY_SPLIT"; C=results/oplay210/clips
[ -d $S ] || { echo "missing snapshot $S"; exit 1; }
J=jobs/p210_render5.txt; : > $J
for c in ours base29; do
  M=$([ $c = ours ] && echo "Ours (frozen Phase 2.10)" || echo "Baseline: Phase 2.9 controller + goal interface")
  for i in 0 1 2 3 4 5 6 7 8; do [ -f $C/mosaic_$c/panel_$i.mp4 ] || echo "x210v_mos_${c}_$i 3G -- $E python scripts/v210/reel210.py panel --out $C/mosaic_$c --i $i --method '$M'" >> $J; done
done
for f in reorientation reposition repose; do
  [ -f $C/pairs_$f/pairs.mp4 ] || echo "x210v_pairs_$f 3G -- $E python scripts/v210/reel210.py pairs --ctrl ours --ref base29 --manifest official --family $f --out $C/pairs_$f --method 'Ours (frozen Phase 2.10)' --ref-name 'Baseline (Phase 2.9 + goal interface)'" >> $J
done
[ -f $C/abl_planner/pairs.mp4 ] || echo "x210v_abl_planner 3G -- $E python scripts/v210/reel210.py pairs --ctrl c5wtw --ref c5w --manifest dev --out $C/abl_planner --method 'Ours (c5wtw, development)' --ref-name 'Ablation: without the planner change (c5w)'" >> $J
[ -f $C/abl_wm/pairs.mp4 ] || echo "x210v_abl_wm 3G -- $E python scripts/v210/reel210.py pairs --ctrl c5wtw --ref c3tw --manifest dev --out $C/abl_wm --method 'Ours (c5wtw, development)' --ref-name 'Ablation: earlier world model c3 (c3tw)'" >> $J
[ -f $C/fixpairs/fixpairs.mp4 ] || echo "x210v_fixpairs 3G -- $E python scripts/v210/reel210.py fixpairs --ctrl ours --manifest official --out $C/fixpairs" >> $J
[ -f $C/2x3/panel_2x3.mp4 ] || echo "x210v_2x3 4G -- bash -c '$E python scripts/v210/videos210.py render && python scripts/v210/videos210.py assemble'" >> $J
{ [ -f $C/mpc/ours_rec.mp4 ] && [ -f $C/mpc/base29_rec.mp4 ]; } || echo "x210v_mpc 4G -- env RENDER_SRC=$S OPLAY_SPLIT=$OPLAY_SPLIT python scripts/v210/mpcviz_run.py" >> $J
echo "$(date +%T) $(wc -l < $J) render jobs"
rm -f $J.done; [ -s $J ] && python scripts/guard/queue.py $J --parallel 6 --global-prefix x210v --min-free-gb 6
for c in ours base29; do
  [ $(ls $C/mosaic_$c/panel_[0-8].mp4 2>/dev/null | wc -l) -ge 9 ] && { [ -s $C/mosaic_$c/mosaic.mp4 ] && [ $(stat -c %s $C/mosaic_$c/mosaic.mp4) -gt 100000 ] || python scripts/v210/reel210.py mosaic --out $C/mosaic_$c; }
done
bash scripts/v210/assets210.sh
echo "$(date +%T) videos done"
# benchmark v2 re-run (user approval 2026-11-04 ~10:50)
python scripts/v210/jobs.py --ctrl ours_hold base29 --manifest official_v2 --max-actions 500 --name v2 --snap frozen --interleave
rm -f jobs/p210_v2.txt.done; scripts/guard/launch.sh q210_v2 1G -- python scripts/guard/queue.py jobs/p210_v2.txt --parallel 12 --global-prefix p210 --min-free-gb 8
echo "$(date +%T) v2 evaluation queued"
