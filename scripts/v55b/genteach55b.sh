#!/usr/bin/env bash
# Phase 5.5b data-composition collection worker: sample start files for ids lo..hi of one family (scripts/v55b/mkstarts55b.py), then run the
# T1 teacher (privileged simulator ranking, --refine-multi, hinge selection) with --record from each start, with the data-composition pool mode
# of scripts/v55b/mpc55f.py (flipseek / refineseek / default). Tag E_<family>. Resumable: existing starts and finished trials are skipped.
#   bash scripts/v55b/genteach55b.sh <family> <lo> <hi> <max decisions> <pool mode> <starts dir> <out dir>
set -u; cd "$(dirname "$0")/../.."
export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
fam=$1; lo=$2; hi=$3; md=$4; pm=$5; sd=$6; out=$7
python scripts/v55b/mkstarts55b.py --family $fam --ids $lo-$hi --out $sd || echo "$(date +%H:%M:%S) FAILED mkstarts $fam $lo-$hi"
for id in $(seq $lo $hi); do
  for task in reorient repose; do
    f=$sd/$fam/start_${task}_$id.pt; [ -f $f ] || continue
    [ -f $out/$task/E_$fam/root_$id.json ] && continue
    while [ -f results/phase_5_5/.pause ]; do sleep 30; done
    python scripts/v55b/mpc55f.py --task $task --start "$f" --arm sim --pool full --pool-mode $pm --k-seek 16 --max-decisions $md --refine-multi --sel-cost hinge --tag E_$fam --record --out $out || echo "$(date +%H:%M:%S) FAILED $f"
  done
done
echo "$(date +%H:%M:%S) GENTEACH_DONE $fam $lo-$hi"
