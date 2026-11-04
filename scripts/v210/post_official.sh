#!/usr/bin/env bash
# After the locked evaluation: wait until every official and legacy trial of the frozen controller is on disk (read from disk, not from queue state),
# then (1) queue the post-hoc runs (paired no-fixture official trials of ours; second planner seed on the dev panel for ours and base29), and
# (2) render the overall videos from counted official trials: 3x3 mosaics of ours and base29, same-trial pair reels per family, the 2x3 clean/force panel.
# Re-running is safe: finished outputs are skipped.   scripts/guard/launch.sh x210_post 2G -- bash scripts/v210/post_official.sh
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json
missing() { python - <<'EOF'
import json, glob
from pathlib import Path
M = json.loads(Path("docs/cross_effector_wm_2_10/MANIFEST_official.json").read_text()); ids = [t["id"] for c in M["cells"].values() for t in c["trials"]]
n = sum(1 for c in ("ours", "base29") for i in ids if not Path(f"results/oplay210/eval/{c}/official/{i}.json").exists())
S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); n += sum(1 for sp in ("test", "train") for t in S["tools"] for o in S[sp] if not Path(f"results/oplay210/legacyA/ours/{sp}/{o}/{t.split(':')[1]}/eval.json").exists())
print(n)
EOF
}
until [ "$(missing)" = "0" ]; do echo "$(date +%T) $(missing) official/legacy items missing"; sleep 120; done
echo "$(date +%T) official complete"
python scripts/v210/jobs.py --ctrl ours --manifest official_nofix --name offnf --snap frozen --interleave
python scripts/v210/jobs.py --ctrl ours base29 --manifest dev --name devseed1 --snap frozen --interleave --seed 1
scripts/guard/launch.sh q210_offnf 1G -- python scripts/guard/queue.py jobs/p210_offnf.txt --parallel 12 --global-prefix p210 --min-free-gb 6
scripts/guard/launch.sh q210_devseed1 1G -- python scripts/guard/queue.py jobs/p210_devseed1.txt --parallel 12 --global-prefix p210 --min-free-gb 6
E="env PYTHONPATH=results/oplay210/snap/frozen/src OPLAY_SPLIT=$OPLAY_SPLIT"
J=jobs/p210_render.txt; : > $J                                                   # every render through one queue, at most 6 at a time (memory)
for c in ours base29; do
  O=results/oplay210/clips/mosaic_$c; python scripts/v210/reel210.py select --ctrl $c --manifest official --layout official --out $O
  M=$([ $c = ours ] && echo "Ours (frozen Phase 2.10)" || echo "Baseline: Phase 2.9 controller + goal interface")
  for i in 0 1 2 3 4 5 6 7 8; do [ -f $O/panel_$i.mp4 ] || echo "x210r_mos_${c}_$i 3G -- $E python scripts/v210/reel210.py panel --out $O --i $i --method '$M'" >> $J; done
done
for f in reorientation reposition repose; do
  O=results/oplay210/clips/pairs_$f; [ -f $O/pairs.mp4 ] || echo "x210r_pairs_$f 3G -- $E python scripts/v210/reel210.py pairs --ctrl ours --ref base29 --manifest official --family $f --out $O --method 'Ours (frozen Phase 2.10)' --ref-name 'Baseline (Phase 2.9 + goal interface)'" >> $J
done
python scripts/v210/videos210.py select --ctrl ours
echo "x210r_2x3 4G -- bash -c '$E python scripts/v210/videos210.py render && python scripts/v210/videos210.py assemble'" >> $J
rm -f $J.done; scripts/guard/launch.sh q210_render 1G -- python scripts/guard/queue.py $J --parallel 6 --global-prefix x210r --min-free-gb 6
# mosaics when their panels exist
for c in ours base29; do
  O=results/oplay210/clips/mosaic_$c
  until [ $(ls $O/panel_[0-8].mp4 2>/dev/null | wc -l) -ge 9 ]; do sleep 60; done
  python scripts/v210/reel210.py mosaic --out $O
done
echo "$(date +%T) post-official work launched / videos done"
