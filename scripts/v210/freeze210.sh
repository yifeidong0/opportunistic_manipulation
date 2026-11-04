#!/usr/bin/env bash
# Freeze the Phase 2.10 controller and start the locked evaluation. Usage: scripts/v210/freeze210.sh <controller name in CONTROLLERS.json> "<selection reason>"
# 1. FROZEN_210.json with the controller config, checkpoint hashes, manifest hashes and protocol; committed.
# 2. Snapshot 'frozen' of src (jobs never import the working tree) and the official / legacy job lists for ours and base29 (base29 legacy = Phase 2.9 records).
# 3. Queues. Resume after a crash: re-run the jobs.py / jobs_legacy.py lines below (they list only trials missing on disk) and the queue lines.
set -euo pipefail
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
C=$1; WHY=$2; F=docs/cross_effector_wm_2_10/FROZEN_210.json
[ -f $F ] && grep -q '"frozen": true' $F && { echo "already frozen"; exit 1; }
python - "$C" "$WHY" <<'EOF'
import hashlib, json, sys, time, subprocess
from pathlib import Path
c, why = sys.argv[1], sys.argv[2]; C = json.loads(Path("docs/cross_effector_wm_2_10/CONTROLLERS.json").read_text())[c]
h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16] if Path(p).exists() else None
ck = {k: {f: h(Path(C[k]) / f) for f in ("ensemble.pt", "pom.pt", "om.pt", "config.json") if (Path(C[k]) / f).exists()} for k in ("checkpoint", "om") if C.get(k)}
M = {m: json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{m}.json").read_text())["sha256"] for m in ("official", "dev")}
F = dict(frozen=True, frozen_at=time.strftime("%Y-%m-%d %H:%M %Z"), name="ours", source_controller=c, controller=C, checkpoint_hashes=ck, manifests=M, splits_sha=json.loads(Path("docs/cross_effector_wm_2_10/SPLITS_210.json").read_text())["sha256"],
         commit=subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(), selection=why,
         protocol="Official matrix MANIFEST_official.json (36 cells x 40 trials) for ours and base29 from snapshot 'frozen'; legacy Panel A (Phase 2.8 cells, 720 test + 1008 train trials) for ours; base29 legacy = the Phase 2.9 frozen records (identical controller on rotation goals, unit test). No change after this file; any later run is labelled post hoc.")
Path("docs/cross_effector_wm_2_10/FROZEN_210.json").write_text(json.dumps(F, indent=1))
P = Path("docs/cross_effector_wm_2_10/CONTROLLERS.json"); A = json.loads(P.read_text()); assert "ours" not in A; A["ours"] = dict(C, desc="FROZEN Phase 2.10 controller = " + c + ": " + C.get("desc", "")); P.write_text(json.dumps(A, indent=1))
EOF
git add $F docs/cross_effector_wm_2_10/CONTROLLERS.json && git commit -qm "Phase 2.10: controller frozen ($C)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
for q in q210_devall9 q210_oracle q210_oracle2 q210_legdev3; do systemctl --user stop bdex-$q 2>/dev/null || true; done     # development queues stop; their running jobs finish
scripts/v210/snap.sh frozen >/dev/null
python scripts/v210/jobs.py --ctrl ours base29 --manifest official --name official --snap frozen --interleave
python scripts/v210/jobs_legacy.py --ctrl ours --snap frozen
scripts/guard/launch.sh q210_official 1G -- python scripts/guard/queue.py jobs/p210_official.txt --parallel 16 --global-prefix p210 --min-free-gb 6
scripts/guard/launch.sh q210_legacy 1G -- python scripts/guard/queue.py jobs/p210_legacy_ours.txt --parallel 16 --global-prefix p210 --min-free-gb 6
echo "frozen $C; official and legacy queues started"
