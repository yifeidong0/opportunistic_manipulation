#!/bin/bash
# §13: after W36-GR training — pin the checkpoint hash, run held-out model diagnostics (GPU), build and launch the paired ours36_gr evaluation.
set -e; cd /home/yif/Documents/KTH/git/opportunistic_manipulation
M=results/phase_3_6/models/w36_GR; [ -f $M/ensemble.pt ] || { echo "no checkpoint"; exit 1; }
SHA=$(python3 -c "import hashlib;print(hashlib.sha256(open('$M/ensemble.pt','rb').read()).hexdigest()[:16])"); echo "W36-GR sha $SHA"
python3 - "$SHA" <<'PY'
import json, os, sys
sha = sys.argv[1]; D = "docs/cross_effector_wm_3_6/"
p = D + "CONTROLLERS_36.json"; C = json.load(open(p)); C["ours36_gr"]["wm_sha_expected"] = sha; json.dump(C, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)
p = D + "SELECTIONS_FREEZE_36.json"; F = json.load(open(p)); F["checkpoints"]["W36-GR"] = dict(path="results/phase_3_6/models/w36_GR", sha=sha, note="§13 extension arm; ours36_gr = ours36 with this checkpoint only"); json.dump(F, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)
PY
git add docs/cross_effector_wm_3_6/CONTROLLERS_36.json docs/cross_effector_wm_3_6/SELECTIONS_FREEZE_36.json && git commit -q -m "Phase 3.6 §13: W36-GR checkpoint sha $SHA pinned (ours36_gr)

Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0167ejQM2gCZaATpoTJQbF2B" || true
export OMP_NUM_THREADS=1
python3 scripts/v36/jobs36.py --set smoke --ctrl ours36_gr --chunk 3 --out jobs/p36_smoke_ours36_gr.txt
python3 scripts/v36/jobs36.py --set core --ctrl ours36_gr --chunk 3 --ids $(cat jobs/p36_core_gr_ids.txt) --out jobs/p36_core_ours36_gr.txt
cat jobs/p36_smoke_ours36_gr.txt jobs/p36_core_ours36_gr.txt > jobs/p36_eval_gr.txt
scripts/guard/launch.sh q36_gr_eval 1G -- python scripts/guard/queue.py jobs/p36_eval_gr.txt --parallel 8 --min-free-gb 14
WMEVAL_ONLY=W32,W36u,W36g,W36gr WMEVAL_OUT=wmeval36_gr.json scripts/guard/launch.sh p36_wmeval_gr 6G --env opman_gpu -- env OPLAY_DEVICE=cuda python scripts/v36/wmeval36.py
echo "AFTER_TRAIN_DONE"
