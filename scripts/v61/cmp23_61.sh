#!/usr/bin/env bash
# Phase 6.1 data-version comparison (user request 2026-11-29 15:00): once collection v3 has >= 300 000 transitions, train the default model
# (outcome DiT + PointNet, train61, 80 000 steps max, best validation checkpoint) on 300 000 v2 transitions and on 300 000 v3 transitions with
# identical per-cell quotas (scripts/v61/subset61.py), and test model-v2 with the v2 controller (no --contact3) and model-v3 with the v3 controller
# (--contact3) on the frozen test set (TEST4_61.json, 48 decisions); compare with the v3 privileged ceiling W4v3_SIM (and W4_SIM). Resumable.
#   bash scripts/guard/launch.sh p61_cmp23 1G --env opman -- bash scripts/v61/cmp23_61.sh
set -u; cd "$(dirname "$0")/../.."; MD=results/phase_6_1/models; log() { echo "$(date +%H:%M:%S) $*"; }
E=(env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1)
ok300() { python3 -c "import json,sys;sys.exit(0 if all(json.load(open(f'results/phase_6_1/subsets/{v}_300k.json'))['info']['total'] >= 299000 for v in ('v2','v3')) else 1)" 2>/dev/null; }
until ok300; do                                                                                    # matched subsets need more raw v3 than 300 000 (shard samples, joint per-cell availability)
  until [ "$(python scripts/v61/subset61.py count | python3 -c 'import json,sys;print(int(json.load(sys.stdin).get("v3",0)>=340000))')" = 1 ]; do sleep 1800; done
  bash scripts/guard/launch.sh p61_shard_cmp2 10G --env opman --wait -- "${E[@]}" python scripts/v61/shard61.py
  python scripts/v61/subset61.py build --total 300000; log "subsets built"; ok300 || { log "matched subsets below 300 000; retry in 30 min"; sleep 1800; }
done
for v in v2 v3; do
  [ -f "$MD/CMP_$v/model.pt" ] || systemctl --user is-active --quiet "bdex-p61_train_CMP_$v" || bash scripts/guard/launch.sh "p61_train_CMP_$v" 14G --env opman_gpu -- env OPLAY_DEVICE=cuda PYTHONPATH=src \
    python scripts/v61/train61.py --tag "CMP_$v" --subset "results/phase_6_1/subsets/${v}_300k.json" --family o_dit --steps 80000 --val-every 2000
  sleep 120                                                                                       # stagger the two data loads (host memory)
done
until [ -f "$MD/CMP_v2/model.pt" ] && [ -f "$MD/CMP_v3/model.pt" ]; do sleep 120; done; log "both models trained"
route() {  # <tag> <model> [--contact3]
  bash scripts/guard/launch.sh "p61_wsc_$1" 1G --env opman --wait -- env PYTHONPATH=src python scripts/v61/wscheck61.py --method wm --tag "$1" --model "$2" ${3:-} \
    --trials docs/cross_effector_wm_6_1/TEST4_61.json --decisions 48 --units 2 --collect 27 --restore 29; log "route done $1"; }
route CMP_v2data_v2ctl "$MD/CMP_v2"
route CMP_v3data_v3ctl "$MD/CMP_v3" --contact3
python scripts/v61/score4_61.py W4v3_SIM CMP_v3data_v3ctl CMP_v2data_v2ctl W4_SIM --ref W4v3_SIM | tee results/phase_6_1/checks/cmp23_score.txt
log "CMP23_DONE"
