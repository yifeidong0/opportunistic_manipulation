#!/usr/bin/env bash
# Unattended improvement round, so the work continues if the supervising session stops: wait for ladder and labelled practice, score every rung on the same labelled states, take the lowest regret, run the development suite with the world model alone.
# Then practice with that planner driving, retrain on play plus practice trajectories, and run the development suite again. Test objects and final starts are never touched.
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json PYTHONPATH=src
until ! systemctl --user is-active -q bdex-p2b_after && ! systemctl --user is-active -q bdex-p2b_ladder && [ -z "$(systemctl --user list-units 'bdex-p2b_rung*' --no-legend)" ] && [ -z "$(systemctl --user list-units 'bdex-p2b_pr_*' --no-legend)" ]; do sleep 60; done
mkdir -p results/oplay28b/wm/shadow
for r in a0 a1 a2 a3; do [ -f results/oplay28b/wm/$r/ensemble.pt ] && [ ! -f results/oplay28b/wm/shadow/$r.json ] && bash scripts/v2/gpu.sh scripts/v2/wm_shadow.py --ckpt results/oplay28b/wm/$r --roots results/oplay28b/practice/r1 --states 400 --out results/oplay28b/wm/shadow/$r.json; done
best=$(python - <<'P'
import json,glob,os
R={os.path.basename(f)[:-5]:json.load(open(f))["regret"] for f in glob.glob("results/oplay28b/wm/shadow/a?.json")}; print(min(R,key=R.get))
P
)
echo best rung $best
B='"candidates": 24, "frac_arc": 0.7, "frac_chain": 0.0, "frac_direct": 0.0, "w_library": 0.0, "w_chain": 0.0, "mem": true, "rising": true, "fly_turn": true, "min_turn": true, "w_time": 0.3, "kin": true'
python scripts/v2/dev.py w1_$best wm "{$B}" --checkpoint results/oplay28b/wm/$best
python scripts/guard/queue.py jobs/p2b_dev_w1_$best.txt --parallel 4 --global-prefix p2b_dv --min-free-gb 6
python scripts/v2/make_practice.py r2 150 72 --policy wm --checkpoint results/oplay28b/wm/$best --planner "{$B, \"shadow\": 1}"
python scripts/guard/queue.py jobs/p2b_practice_r2.txt --parallel 5 --global-prefix p2b_pr --min-free-gb 6
flags=$(python - "$best" <<'P'
import json,sys
print({"a0":"","a1":"--local","a2":"--local --events","a3":"--local --events --kmax 30"}[sys.argv[1]])
P
)
V2_ROOTS="results/oplay28b/play/a results/oplay28b/practice/r1 results/oplay28b/practice/r2" bash scripts/v2/wm_rung.sh b1 --steps 10000 $flags
python scripts/v2/dev.py w2_b1 wm "{$B}" --checkpoint results/oplay28b/wm/b1
exec python scripts/guard/queue.py jobs/p2b_dev_w2_b1.txt --parallel 4 --global-prefix p2b_dv --min-free-gb 6
