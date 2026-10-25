#!/usr/bin/env bash
python scripts/dexcanvas/import_traj.py --shard 75 --row 103 --no-video && mkdir -p results/contact_redistribution/teacher/dexcanvas_9625 && python - <<'PY'
import json; d=json.load(open('results/dexcanvas/traj_00009625/teacher_record.json')); d['source']='dexcanvas'; json.dump(d, open('results/contact_redistribution/teacher/dexcanvas_9625/teacher_record.json','w'))
PY
echo IMPORT_DONE
