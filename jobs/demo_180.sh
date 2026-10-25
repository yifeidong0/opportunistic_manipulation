#!/usr/bin/env bash
# render the 180-degree demo as soon as the first clean-pass 180 seed has an arm with held-out successes
RUN=${1:-results/contact_redistribution/plans/cuboid_01_jaw_wall_180_p2c_s0}; UNIT=${2:-bdex-p2c_yaw180_s0}
until [ -f $RUN/plans.json ] && ! systemctl --user is-active --quiet $UNIT; do sleep 60; done
export RUN; M=$(python - <<'PY'
import json; d=json.load(open(__import__("os").environ["RUN"]+"/plans.json"))
best=max(d["methods"].items(), key=lambda kv: kv[1]["heldout"]["success_rate"]); print(best[0] if best[1]["heldout"]["success_rate"]>0 else "")
PY
)
echo "best arm: '$M'"
if [ -n "$M" ]; then
  python scripts/contact_redistribution/demo_video.py --shard 75 --row 74 --teacher results/contact_redistribution/teacher/dexcanvas_9596 --teacher-spec results/wvm/wvm_dexcanvas_9596_yaw.json \
    --run $RUN --method $M --backend physx_cpu --task "turn 180 deg about z, 12 cm cuboid with a wall" --pre 0.3 --post 0.3 --out results/wvm/demo_yaw180_cuboid_wall.mp4
fi
echo DEMO180_DONE
