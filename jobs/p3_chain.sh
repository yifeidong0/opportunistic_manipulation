#!/usr/bin/env bash
cd "$(dirname "$0")/.."
python scripts/dexcanvas/import_traj.py --shard 650 --row 63 --no-video && mkdir -p results/contact_redistribution/teacher/dexcanvas_82402 && python - <<'PY'
import json; d=json.load(open('results/dexcanvas/traj_00082402/teacher_record.json')); d['source']='dexcanvas'; json.dump(d, open('results/contact_redistribution/teacher/dexcanvas_82402/teacher_record.json','w'))
PY
while systemctl --user is-active --quiet bdex-queue-p2-yaw || systemctl --user is-active --quiet bdex-p2-rerun-s0; do sleep 60; done
exec python scripts/guard/queue.py jobs/p3_cylinder.txt --parallel 1 --min-free-gb 6
